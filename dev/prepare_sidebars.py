"""Prepare native Frappe sidebar exports before app installation or migration."""

import argparse
import json
import os
from pathlib import Path


# These apps already have reviewed native navigation or an existing integration
# decision for exactly these legacy files. New files require another review.
REVIEWED_LEGACY = {
	"livestock_management": {"livestock"},
	"erpnext": {
		"assets", "buying", "crm", "erpnext_settings", "financial_reports", "home",
		"invoicing", "manufacturing", "payments", "projects", "quality", "selling", "stock", "support",
	},
	# Ships a curated native Sidebar with grouped workspace links; its v15 legacy
	# fixture is intentionally not converted or used on v16.
	"frappe_npo": {"frappe_npo"},
	# Ships a curated native Sidebar (frappe_sign/sidebar/frappe_sign); its v15
	# legacy fixture is intentionally not converted or used on v16.
	"frappe_sign": {"frappe_sign"},
	# Ships curated native Sidebars (x_pos, promotions_&_offers); its v15
	# workspace_sidebar fixture is intentionally not converted or used on v16.
	"xpos": {"x_pos"},
	# Ships native Sidebars for both menus; its v15 legacy fixtures are
	# intentionally not converted or used on v16.
	"vuna_transport": {"dispatch_operations", "fleet_management"},
	"healthcare": {"diagnostics", "healthcare", "inpatient", "insurance", "outpatient", "rehabilitation", "setup"},
	"hrms": {
		"expenses", "hr_setup", "leaves", "payroll", "performance", "recruitment",
		"shift_&_attendance", "tax_&_benefits", "tenure",
	},
	"uganda_compliance": {"uganda_compliance"},
	"utility_billing": {"utility_&_rental"},
	"visitormanagement": {"gate_desk", "rooms", "vms"},
}

# Apps whose workspaces intentionally use computed navigation. Every other app
# with a public workspace must ship a native Sidebar export.
COMPUTED_OK = {"uganda_compliance"}

# Apps that also get a generated Dock mounting their converted sidebars.
# Poultry deliberately has seven different menus under one module: merging
# them would lose its workspace-specific navigation.
DOCK_APPS = {"poultry", "education", "nl_school", "ask_alyf"}

# Fixture stems, in dock order. Poultry deliberately has seven different menus
# under one module: merging them would lose its workspace-specific navigation.
CONVERT = {
	"ask_alyf": ("ask_alyf", ("ask_alyf",)),
	"cargo_management": ("parcel_management", ("parcels",)),
	"education": ("education", ("education", "scholarship")),
	"lending": ("loan_management", ("lending",)),
	"nl_school": ("junior_school_customization", ("junior_school",)),
	"poultry": (
		"poultry_management",
		("poultry", "management", "flock_operations", "poultry_health", "hatchery",
		 "poultry_analytics", "poultry_setup"),
	),
}


def generated_paths(app):
	if app not in CONVERT:
		return set()
	module, stems = CONVERT[app]
	paths = {f"{app}/{module}/sidebar/{stem}/{stem}.json" for stem in stems}
	if app in DOCK_APPS:
		paths.add(f"{app}/dock/{app}/{app}.json")
	return paths


def prepare(apps_dir, site=None, verify=False):
	from frappe.desk.doctype.sidebar.sidebar import shell_slug

	# Controlled export-generation path: an app can be installed temporarily with
	# computed navigation, then mark_as_standard writes the native export. The
	# final pin must include that patch and pass the guard without this override.
	computed_ok = COMPUTED_OK | {
		name.strip() for name in os.environ.get("SIDEBAR_ALLOW_COMPUTED", "").split(",") if name.strip()
	}
	exports = {}
	sidebar_routes = {}
	workspace_routes = {}
	for checkout in sorted(apps_dir.iterdir()):
		root = checkout / checkout.name
		app = checkout.name
		if not (root / "modules.txt").is_file():
			continue
		legacy = {path.stem: path for path in (root / "workspace_sidebar").glob("*.json")}
		module, stems = CONVERT.get(app, ("", ()))
		unreviewed = legacy.keys() - set(stems) - REVIEWED_LEGACY.get(app, set())
		if unreviewed:
			raise ValueError(f"{app} ships unreviewed legacy sidebars: {', '.join(sorted(unreviewed))}")
		missing = set(stems) - legacy.keys()
		if missing:
			raise ValueError(f"{app} no longer ships {', '.join(sorted(missing))}; review its sidebar conversion")
		managed = generated_paths(app)
		native = [*root.glob("*/sidebar/*/*.json"), *root.glob("sidebar/*/*.json")]
		workspaces = list(root.glob("*/workspace/*/*.json"))
		if not native and not stems and workspaces and app not in computed_ok:
			raise ValueError(f"{app} ships workspaces but no native sidebar; run mark_as_standard before accepting it")
		for path in native:
			if path.relative_to(checkout).as_posix() not in managed:
				for doc in read_docs(path):
					check_no_overflow(doc, path)
					claim_route(sidebar_routes, shell_slug(doc["name"]), path, "Sidebar")
		for path in root.glob("*/workspace/*/*.json"):
			for doc in read_docs(path):
				if doc.get("public"):
					slug = (doc.get("title") or doc["name"]).lower().replace(" ", "-")
					claim_route(workspace_routes, slug, path, "Workspace")

		sidebars = []
		for stem in stems:
			doc = convert_sidebar(app, legacy[stem])
			path = root / module / "sidebar" / stem / f"{stem}.json"
			exports[path] = doc
			sidebars.append(doc)
		if app in DOCK_APPS:
			exports[root / "dock" / app / f"{app}.json"] = {
				"doctype": "Dock", "name": app, "app": app, "standard": 1, "user": "",
				"modified": max(doc["modified"] for doc in sidebars),
				"items": [
					{"link_type": "Sidebar", "link_to": doc["name"], "icon": doc["header_icon"]}
					for doc in sidebars
				],
			}

	if site:
		check_site(site, exports.values(), verify)
	for path, doc in exports.items():
		if doc["doctype"] == "Sidebar":
			check_no_overflow(doc, path)
			claim_route(sidebar_routes, shell_slug(doc["name"]), path, "Sidebar")
		if path.exists() and json.loads(path.read_text(encoding="utf-8")) != doc:
			raise ValueError(f"{path} differs from the conversion; review before replacing it")

	for path, doc in exports.items():
		if not path.exists():
			if verify:
				raise ValueError(f"Missing native export: {path}")
			path.parent.mkdir(parents=True, exist_ok=True)
			path.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
	action = "verified" if verify else "prepared"
	print(f"Checked legacy sidebar coverage and {action} {len(exports)} native navigation exports.")


def read_docs(path):
	docs = json.loads(path.read_text(encoding="utf-8"))
	return docs if isinstance(docs, list) else [docs]


def check_no_overflow(doc, path):
	for item in doc.get("items") or []:
		if "more not shown" in (item.get("label") or "").lower():
			raise ValueError(f"{path} uses a computed display-limit placeholder; expand its items")


def claim_route(routes, slug, path, doctype):
	if slug in routes:
		raise ValueError(f"{path} and {routes[slug]} both claim /desk/{slug} as {doctype}")
	routes[slug] = path


def convert_sidebar(app, path):
	import frappe
	from frappe.desk.doctype.sidebar.sidebar import SIDEBAR_ITEM_FIELDS, options_as_filters
	from frappe.desk.doctype.sidebar_item.sidebar_item import set_item_type, set_legacy_columns

	legacy = json.loads(path.read_text(encoding="utf-8"))
	title = legacy["title"]
	module = legacy["module"]
	module_dir, _ = CONVERT[app]
	if legacy.get("for_user") or not legacy["items"] or frappe.scrub(module) != module_dir:
		raise ValueError(f"{path} is not a standard fixture for {module_dir}")
	if frappe.scrub(title) != path.stem:
		raise ValueError(f"{path} title does not match its filename")

	items = []
	for source in legacy["items"]:
		row = frappe._dict({field: source[field] for field in SIDEBAR_ITEM_FIELDS if field in source})
		options_as_filters(row)
		set_item_type(row)
		set_legacy_columns(row)
		items.append(row)
	return {
		"doctype": "Sidebar", "name": title, "title": title, "app": app, "module": module,
		"standard": 1, "modified": legacy["modified"], "header_icon": legacy.get("header_icon"),
		"items": items,
	}


def check_site(site, exports, verify):
	import frappe
	from frappe.desk.doctype.sidebar.sidebar import shell_slug

	frappe.init(site=site, sites_path="sites")
	try:
		frappe.connect()
		installed = set(frappe.get_installed_apps()) if verify else None
		for doctype in ("Sidebar", "Dock"):
			if not frappe.db.table_exists(doctype):
				# On an older site there is no native record to collide with.
				if verify:
					raise ValueError(f"{site} is missing the {doctype} table")
				continue
			fields = ["name", "app", "standard"]
			if doctype == "Sidebar":
				fields.append("module")
			existing = {shell_slug(row.name): row for row in frappe.get_all(doctype, fields=fields)}
			item_fields = ("label", "link_to") if doctype == "Sidebar" else ("link_type", "link_to")
			for doc in exports:
				if doc["doctype"] != doctype or (installed is not None and doc["app"] not in installed):
					continue
				row = existing.get(shell_slug(doc["name"]))
				if row and (
					row.name != doc["name"] or not row.standard or row.app != doc["app"]
					or row.get("module") != doc.get("module")
				):
					raise ValueError(f"{site} already has a different {doctype} named {row.name}")
				if verify:
					items = frappe.get_doc(doctype, doc["name"]).items if row else []
					actual = [tuple(item.get(field) or "" for field in item_fields) for item in items]
					expected = [tuple(item.get(field) or "" for field in item_fields) for item in doc["items"]]
					if actual != expected:
						raise ValueError(f"{site} did not import the defaults for {doctype} {doc['name']}")
	finally:
		frappe.destroy()


if __name__ == "__main__":
	parser = argparse.ArgumentParser(description=__doc__)
	parser.add_argument("--site", help="Check for collisions with existing site navigation before writing")
	parser.add_argument("--verify", action="store_true", help="Check that migration imported the exports")
	args = parser.parse_args()
	if args.verify and not args.site:
		parser.error("--verify requires --site")
	try:
		prepare(Path("apps"), args.site, args.verify)
	except (KeyError, ValueError) as exc:
		parser.exit(1, f"Sidebar preparation failed: {exc}\n")
