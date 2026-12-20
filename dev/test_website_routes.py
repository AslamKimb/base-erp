#!/usr/bin/env python3
"""Website route contract test for this deployment.

Run inside the bench (the deployment container mounts this repo):

    cd .local/bench/frappe-bench
    env/bin/python /workspace/base-erp/dev/test_website_routes.py

Checks:
  T1 root contract       every contested root path resolves exactly as recorded
  T2 claim audit         every duplicate route claim is documented in the manifest
  T3 shared segments     every top-level segment claimed by several apps is documented
  T4 namespace contract  every renderable app page is reachable at root or /apps/<app>/...
  T5 app order           installed app order matches the manifest

T2/T3 audit *claims* (including controller-only .py files); T4 checks *renderable*
pages (.html/.md only). Exit code 0 only when every check passes.

Reads the manifest from dev/base_routes/base_routes/routes.json.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
APP_SRC = REPO_ROOT / "dev" / "base_routes"
MANIFEST_PATH = APP_SRC / "base_routes" / "routes.json"

PAGE_EXTENSIONS = (".html", ".md")
CLAIM_EXTENSIONS = (".html", ".md", ".py")


def load_manifest() -> dict:
	with open(MANIFEST_PATH, encoding="utf-8") as f:
		return json.load(f)


def normalise_route(route: str) -> str:
	return (route or "").strip().strip("/")


def www_routes(app_path: Path, extensions: tuple[str, ...]) -> set[str]:
	"""URL routes for files under an app's www/ directory."""
	routes: set[str] = set()
	www = app_path / "www"
	if not www.is_dir():
		return routes
	for dirpath, dirnames, filenames in os.walk(www):
		dirnames[:] = [d for d in dirnames if d != "__pycache__"]
		for filename in filenames:
			if filename.startswith("__") or not filename.endswith(extensions):
				continue
			rel = Path(dirpath, filename).relative_to(www)
			parts = list(rel.parts)
			stem = Path(parts[-1]).stem
			if stem == "index":
				parts = parts[:-1]
			else:
				parts[-1] = stem
			routes.add(normalise_route("/".join(parts)))
	return routes


def hooks_claims(app_path: Path) -> tuple[list[str], list[str]]:
	"""Route-rule `from_route` and redirect `source` patterns from hooks.py."""
	hooks = app_path / "hooks.py"
	text = hooks.read_text(encoding="utf-8", errors="ignore") if hooks.is_file() else ""
	rules = re.findall(r'"from_route"\s*:\s*"([^"]+)"', text)
	redirects = re.findall(r'"source"\s*:\s*r?"([^"]+)"', text)
	return rules, redirects


def first_segment(route: str, is_regex: bool = False) -> str | None:
	if is_regex:
		route = re.sub(r"[\\^$*+?()\[\]{}|]", "", route)
	parts = [p for p in route.strip().split("/") if p]
	if not parts:
		return None
	segment = parts[0]
	if segment.startswith("<"):
		return None
	return segment


class Runner:
	def __init__(self, args):
		sys.path.insert(0, str(APP_SRC))
		import frappe

		self.args = args
		self.frappe = frappe
		frappe.init(site=args.site, sites_path=args.sites_path)
		frappe.connect()

		from base_routes import renderer

		self.renderer = renderer
		self.manifest = load_manifest()
		self.failures: list[str] = []
		self.personas = self.manifest.get("personas") or ["Guest", "Administrator"]
		self.duplicate_routes: set[str] = set()
		self.shared_segments: set[str] = set()

	def fail(self, check: str, message: str):
		self.failures.append(f"[{check}] {message}")

	def outcome(self, path: str) -> dict:
		frappe = self.frappe
		from frappe.website.path_resolver import PathResolver

		try:
			_endpoint, renderer = PathResolver(path).resolve()
		except Exception as exc:  # noqa: BLE001 - a failure is a contract failure
			return {"kind": "error", "detail": f"{type(exc).__name__}: {exc}"}
		name = type(renderer).__name__
		if name == "RedirectPage":
			return {"kind": "redirect", "to": frappe.flags.redirect_location}
		if name == "TemplatePage":
			return {
				"kind": "template",
				"app": getattr(renderer, "app", None),
				"template": getattr(renderer, "template_path", None),
			}
		if name == "NotFoundPage":
			return {"kind": "not-found"}
		return {"kind": name, "module": type(renderer).__module__}

	def check_root_contract(self):
		"""T1"""
		frappe = self.frappe
		checked = 0
		for persona in self.personas:
			frappe.set_user(persona)
			frappe.clear_cache()
			for path, entry in self.manifest["root_routes"].items():
				expected = entry.get("expect", {}).get(persona)
				if expected is None:
					continue
				observed = self.outcome(path)
				checked += 1
				if observed != expected:
					self.fail("T1", f"{path} as {persona}: expected {expected}, got {observed}")
		frappe.set_user("Administrator")
		return f"{checked} path/persona checks"

	def installed_apps(self) -> list[str]:
		return list(self.frappe.get_installed_apps())

	def check_claim_audit(self):
		"""T2: a route claimed by two different apps must be documented."""
		frappe = self.frappe
		owners: dict[str, set[str]] = defaultdict(set)
		for app in self.installed_apps():
			app_path = Path(frappe.get_app_path(app))
			for route in www_routes(app_path, CLAIM_EXTENSIONS):
				owners[route].add(app)
			rules, redirects = hooks_claims(app_path)
			for route in rules:
				owners[normalise_route(route)].add(app)
			for route in redirects:
				owners[normalise_route(route)].add(app)

		for doctype, name, route, owner in self.db_claims():
			owners[normalise_route(route)].add(owner)

		documented = {normalise_route(r) for r in self.manifest["root_routes"]}
		documented |= {normalise_route(r) for r in (self.manifest.get("allowed_duplicates") or {})}

		duplicates = 0
		for route, claim_owners in sorted(owners.items()):
			if len(claim_owners) < 2:
				continue
			duplicates += 1
			self.duplicate_routes.add(route)
			if route in documented:
				continue
			self.fail("T2", f"/{route} claimed by {sorted(claim_owners)} - add it to routes.json")
		return f"{duplicates} duplicate claims"

	def db_claims(self):
		"""(doctype, name, route, owner) for records that register a route.

		A DocType web view belongs to its module's app; Web Pages and Web Forms
		have no app owner, so they count as data.
		"""
		frappe = self.frappe
		claims = []
		for row in frappe.get_all("Web Page", fields=["name", "route"]):
			claims.append(("Web Page", row.name, row.route, "data:Web Page"))
		for row in frappe.get_all("Web Form", fields=["name", "route"]):
			claims.append(("Web Form", row.name, row.route, "data:Web Form"))
		for row in frappe.get_all(
			"DocType", fields=["name", "route", "module"], filters={"has_web_view": 1}
		):
			if not row.route:
				continue
			app = frappe.db.get_value("Module Def", row.module, "app_name") or f"data:{row.name}"
			claims.append(("DocType", row.name, row.route, app))
		return claims

	def check_shared_segments(self):
		"""T3"""
		frappe = self.frappe
		segments: dict[str, set[str]] = defaultdict(set)
		for app in self.installed_apps():
			app_path = Path(frappe.get_app_path(app))
			for route in www_routes(app_path, CLAIM_EXTENSIONS):
				segment = first_segment(route)
				if segment:
					segments[segment].add(app)
			rules, redirects = hooks_claims(app_path)
			for route in rules:
				segment = first_segment(route)
				if segment:
					segments[segment].add(app)
			for route in redirects:
				segment = first_segment(route, is_regex=True)
				if segment:
					segments[segment].add(app)

		observed = {segment for segment, apps in segments.items() if len(apps) > 1}
		self.shared_segments = observed
		expected = set(self.manifest.get("shared_segments") or [])
		for segment in sorted(observed - expected):
			self.fail("T3", f"/{segment} is shared by {sorted(segments[segment])} - add it to shared_segments")
		for segment in sorted(expected - observed):
			self.fail("T3", f"/{segment} is no longer shared - remove it from shared_segments")
		return f"{len(observed)} shared segments"

	def check_namespace_contract(self):
		"""T4: every renderable app page reachable at root or via its namespace.

		By default only contested routes (duplicate claim or shared segment) are
		resolved through Frappe, because a full resolution is slow. Pass --full
		to check every page.
		"""
		frappe = self.frappe
		frappe.set_user("Administrator")
		prefix = self.renderer.get_prefix()
		checked = 0
		preserved = 0
		skipped = 0
		for app in self.installed_apps():
			app_path = Path(frappe.get_app_path(app))
			for route in sorted(www_routes(app_path, PAGE_EXTENSIONS)):
				if not self.args.full:
					contested = route in self.duplicate_routes or first_segment(route) in self.shared_segments
					if not contested:
						skipped += 1
						continue
				checked += 1
				if self.outcome("/" + route).get("app") == app:
					continue
				alias = "/" + prefix + "/" + self.renderer.namespace_for(app)
				if route:
					alias += "/" + route
				renderer = self.renderer.AppNamespaceRenderer(alias)
				if not renderer.can_render():
					self.fail("T4", f"/{route} from {app} is unreachable at root and at {alias}")
					continue
				if getattr(renderer, "delegate", None) is not None:
					# The app's own renderer handles it (may be a login/404 by design).
					preserved += 1
					continue
				if getattr(renderer.page, "app", None) == app:
					preserved += 1
					continue
				self.fail("T4", f"/{route} from {app} resolves to another app at {alias}")
		return f"{checked} pages, {preserved} preserved via namespace, {skipped} skipped (use --full)"

	def check_app_order(self):
		"""T5"""
		installed = self.installed_apps()
		expected = self.manifest.get("app_order") or []
		if installed != expected:
			self.fail("T5", f"installed app order changed:\n  expected {expected}\n  observed {installed}")
		return f"{len(installed)} apps in recorded order"

	def check_render_identity(self):
		"""T6: a namespace page renders its own app's source and sees its own path."""
		frappe = self.frappe
		frappe.set_user("Administrator")

		page = self.renderer.ForcedAppTemplatePage("about", "frappe")
		page.context = frappe._dict(safe_render=True)
		page.source = "SOURCE-FROM-FRAPPE"
		captured: dict[str, str] = {}
		original_render = frappe.render_template
		frappe.render_template = lambda source, context, **kwargs: captured.setdefault("source", source)
		try:
			page.render_template()
		finally:
			frappe.render_template = original_render
		if captured.get("source") != "SOURCE-FROM-FRAPPE":
			self.fail("T6", f"render used {captured.get('source')!r}, not the forced app's source")

		# The source must come from the forced app's file, not the shared loader.
		raw = self.renderer.ForcedAppTemplatePage("about", "frappe").get_raw_template()
		expected_file = Path(frappe.get_app_path("frappe")) / "www" / "about.html"
		if raw.strip() != expected_file.read_text(encoding="utf-8").strip():
			self.fail("T6", f"source for /apps/frappe/about did not come from {expected_file}")

		# The app's own renderer must decide on the namespace-stripped path.
		from werkzeug.test import EnvironBuilder
		from werkzeug.wrappers import Request

		frappe.local.request = Request(EnvironBuilder(path="/apps/commera/products/list").get_environ())
		seen: dict[str, str] = {}

		class ProbeRenderer:
			def __init__(self, path):
				self.path = path

			def can_render(self):
				seen["path"] = frappe.local.request.path
				return False

		original_get_attr = frappe.get_attr
		frappe.get_attr = lambda dotted_path: ProbeRenderer
		try:
			self.renderer.AppNamespaceRenderer("/apps/commera/products/list").can_render()
		finally:
			frappe.get_attr = original_get_attr
			del frappe.local.request
		if seen.get("path") != "/products/list":
			self.fail("T6", f"app renderer saw {seen.get('path')!r}, not the stripped path /products/list")
		return "source identity + stripped delegate path"

	def run(self) -> int:
		checks = [
			("T1 root contract", self.check_root_contract),
			("T2 claim audit", self.check_claim_audit),
			("T3 shared segments", self.check_shared_segments),
			("T4 namespace contract", self.check_namespace_contract),
			("T5 app order", self.check_app_order),
			("T6 render identity", self.check_render_identity),
		]
		before = 0
		for label, check in checks:
			detail = check()
			new_failures = self.failures[before:]
			before = len(self.failures)
			status = "PASS" if not new_failures else f"FAIL ({len(new_failures)})"
			print(f"{label:24} {status:10} {detail}")
			for failure in new_failures:
				print("    " + failure)
		print()
		print("RESULT:", "PASS" if not self.failures else f"FAIL ({len(self.failures)} contract breaks)")
		return 0 if not self.failures else 1


def main() -> int:
	parser = argparse.ArgumentParser(description=__doc__)
	parser.add_argument("--site", default="base-erp.localhost")
	parser.add_argument("--sites-path", default="sites")
	parser.add_argument("--full", action="store_true", help="resolve every page, not just contested routes")
	args = parser.parse_args()
	return Runner(args).run()


if __name__ == "__main__":
	sys.exit(main())
