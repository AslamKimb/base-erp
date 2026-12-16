#!/usr/bin/env python3
"""Resolve INSTALL_APPS into the ordered app list a site may install.

Only apps named here are installed; everything else baked into the image stays
uninstalled. Frappe installs an app's declared `required_apps` automatically, so
a list that leaves one out is rejected before a site is touched.

Usage (inside the bench, from /home/frappe/frappe-bench):
    INSTALL_APPS=erpnext,qms select-apps
"""

from __future__ import annotations

import argparse
import ast
import os
from pathlib import Path
import re
import sys

DEFAULT_APPS = "erpnext"

# Apps whose shipped modules import ERPNext at module level while their own
# hooks declare no required_apps (evidence: top-level imports in the pinned
# sources). Keep this list short and justified; declared requirements are read
# from hooks.py.
EXTRA_REQUIRES = {
	"auto_service_management": ["erpnext"],
	"expense_claudion": ["erpnext"],
	"vsd_fleet_ms": ["erpnext"],
}


def parse_list(raw: str | None) -> list[str]:
	apps: list[str] = []
	for app in re.split(r"[,\s]+", raw or ""):
		app = app.strip()
		if app and app not in apps and app != "frappe":
			apps.append(app)
	return apps


def bench_apps(apps_txt: Path) -> set[str]:
	if not apps_txt.is_file():
		raise ValueError(f"{apps_txt} is missing; the bench app inventory is required")
	return {line.strip() for line in apps_txt.read_text(encoding="utf-8").splitlines() if line.strip()}


def declared_requires(apps_dir: Path, app: str) -> list[str]:
	"""Read required_apps from an app's hooks module, without importing it."""
	hooks = apps_dir / app / app / "hooks.py"
	if not hooks.is_file():
		return []
	tree = ast.parse(hooks.read_text(encoding="utf-8"), filename=str(hooks))
	requires: list[str] = []
	for node in tree.body:
		if not isinstance(node, ast.Assign):
			continue
		if not any(isinstance(t, ast.Name) and t.id == "required_apps" for t in node.targets):
			continue
		if not isinstance(node.value, (ast.List, ast.Tuple)):
			continue
		for element in node.value.elts:
			if isinstance(element, ast.Constant) and isinstance(element.value, str):
				# Entries may be namespaced ("frappe/erpnext"); the app is the last part.
				name = element.value.strip().split("/")[-1]
				if name and name != "frappe" and name not in requires:
					requires.append(name)
	return requires


def requirements(apps_dir: Path, app: str) -> list[str]:
	requires = declared_requires(apps_dir, app)
	for extra in EXTRA_REQUIRES.get(app, []):
		if extra not in requires:
			requires.append(extra)
	return requires


def resolve(raw: str | None, apps_dir: Path, apps_txt: Path) -> list[str]:
	requested = parse_list(raw) or [DEFAULT_APPS]
	available = bench_apps(apps_txt)
	unknown = [app for app in requested if app not in available or not (apps_dir / app).is_dir()]
	if unknown:
		raise ValueError(
			"unknown app(s): "
			+ ", ".join(unknown)
			+ f"; available: {', '.join(sorted(available))}"
		)

	missing: dict[str, list[str]] = {}
	seen: set[str] = set()
	pending = list(requested)
	while pending:
		app = pending.pop()
		if app in seen:
			continue
		seen.add(app)
		for required in requirements(apps_dir, app):
			if required not in requested:
				missing.setdefault(app, []).append(required)
			pending.append(required)
	if missing:
		details = "; ".join(f"{app} requires {', '.join(sorted(set(reqs)))}" for app, reqs in missing.items())
		raise ValueError(f"{details}; add the missing app(s) to INSTALL_APPS")
	return requested


def main() -> None:
	parser = argparse.ArgumentParser(description=__doc__)
	parser.add_argument("--apps-dir", type=Path, default=Path("apps"))
	parser.add_argument("--apps-txt", type=Path, default=Path("sites/apps.txt"))
	args = parser.parse_args()
	try:
		apps = resolve(os.environ.get("INSTALL_APPS"), args.apps_dir, args.apps_txt)
	except (ValueError, SyntaxError) as exc:
		sys.exit(f"INSTALL_APPS error: {exc}")
	print(" ".join(apps))


if __name__ == "__main__":
	main()
