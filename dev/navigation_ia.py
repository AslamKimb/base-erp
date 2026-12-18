"""Generate app navigation fixtures from a dev/<app>_ia.json description.

Writes tracked navigation fixtures in an app checkout:
  <package>/workspace_sidebar/<stem>.json              (legacy sidebars, converted by prepare_sidebars.py)
  <package>/<module_dir>/workspace/<stem>/<stem>.json

Run inside the bench container:
  env/bin/python /workspace/base-erp/dev/navigation_ia.py --app <checkout> --ia <ia.json>
Then regenerate the compatibility patch from the checkout diff.
"""

import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
DEFAULT_APP = Path("/home/frappe/benches/frappe-bench/apps/education")


def now():
	return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S.%f")


def scrub(value):
	return re.sub(r"[^a-z0-9]+", "_", value.lower()).strip("_")


def block_id(*parts):
	return hashlib.md5("|".join(parts).encode()).hexdigest()[:10]


def load(path):
	return json.loads(path.read_text(encoding="utf-8"))


def dump(path, doc):
	path.parent.mkdir(parents=True, exist_ok=True)
	path.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def sidebar_item(entry, child, indent, report=False):
	item = {
		"type": "Link",
		"label": entry["label"],
		"link_type": "Report" if report else entry.get("link_type", "DocType"),
		"link_to": entry["link_to"],
		"child": child,
		"indent": indent,
		"collapsible": 1,
		"keep_closed": 0,
		"show_arrow": 0,
	}
	if entry.get("icon"):
		item["icon"] = entry["icon"]
	return item


def section_item(section):
	item = {
		"type": "Section Break",
		"label": section["name"],
		"link_type": "DocType",
		"link_to": "",
		"child": 0,
		"indent": 1,
		"collapsible": 1,
		"keep_closed": 1,
		"show_arrow": 0,
	}
	if section.get("icon"):
		item["icon"] = section["icon"]
	return item


def sidebar_doc(sidebar, template, app_name, module):
	items = [
		{
			"type": "Link",
			"label": "Home",
			"link_type": "Workspace",
			"link_to": sidebar["workspace"],
			"icon": "home",
			"child": 0,
			"indent": 0,
			"collapsible": 1,
			"keep_closed": 0,
			"show_arrow": 0,
		}
	]
	for section in sidebar["sections"]:
		items.append(section_item(section))
		for entry in section.get("items", []):
			items.append(sidebar_item(entry, 1, 0))
		for entry in section.get("reports", []):
			items.append(sidebar_item(entry, 1, 0, report=True))
	doc = {
		"app": app_name,
		"creation": template.get("creation", now()),
		"docstatus": 0,
		"doctype": "Workspace Sidebar",
		"header_icon": sidebar["header_icon"],
		"idx": 0,
		"items": items,
		"modified": now(),
		"modified_by": "Administrator",
		"module": module,
		"name": sidebar["title"],
		"owner": "Administrator",
		"standard": 1,
		"title": sidebar["title"],
	}
	return doc


def shortcut_block(label):
	return {"id": block_id("shortcut", label), "type": "shortcut", "data": {"shortcut_name": label, "col": 3}}


def card_block(name):
	return {"id": block_id("card", name), "type": "card", "data": {"card_name": name, "col": 4}}


def header_block(text):
	return {"id": block_id("header", text), "type": "header", "data": {"text": text, "col": 12}}


def spacer_block(key):
	return {"id": block_id("spacer", key), "type": "spacer", "data": {"col": 12}}


def link_entry(entry, report):
	doc = {
		"dependencies": "",
		"hidden": 0,
		"is_query_report": 1 if report else 0,
		"label": entry["label"],
		"link_count": 0,
		"link_to": entry["link_to"],
		"link_type": "Report" if report else entry.get("link_type", "DocType"),
		"onboard": 0,
		"type": "Link",
	}
	return doc


def card_break(name):
	return {"hidden": 0, "is_query_report": 0, "label": name, "link_count": 0, "onboard": 0, "type": "Card Break"}


def workspace_doc(sidebar, template):
	blocks = [
		spacer_block("top"),
		header_block('<span class="h4"><b>Your Shortcuts</b></span>'),
	]
	shortcuts = template.get("shortcuts", [])
	for shortcut in shortcuts:
		blocks.append(shortcut_block(shortcut["label"]))
	blocks.append(spacer_block("sections"))

	links = []
	for section in sidebar["sections"]:
		blocks.append(card_block(section["name"]))
		links.append(card_break(section["name"]))
		for entry in section.get("items", []):
			links.append(link_entry(entry, report=False))
		for entry in section.get("reports", []):
			links.append(link_entry(entry, report=True))

	doc = dict(template)
	doc.update(
		{
			"content": json.dumps(blocks, separators=(",", ":")),
			"links": links,
			"modified": now(),
			"type": "Workspace",
		}
	)
	return doc


def main():
	parser = argparse.ArgumentParser(description=__doc__)
	parser.add_argument("--app", type=Path, default=DEFAULT_APP)
	parser.add_argument("--ia", type=Path, default=PROJECT / "dev" / "education_ia.json")
	args = parser.parse_args()

	ia = load(args.ia)
	app_name = ia.get("app", "education")
	module = ia.get("module", "Education")
	module_dir = ia.get("module_dir", scrub(module))
	package = args.app / args.app.name
	written = []
	for sidebar in ia["sidebars"]:
		stem = scrub(sidebar["title"])
		legacy_path = package / "workspace_sidebar" / f"{stem}.json"
		workspace_path = package / module_dir / "workspace" / stem / f"{stem}.json"
		if not workspace_path.is_file():
			raise SystemExit(f"Workspace fixture not found: {workspace_path}")
		legacy_template = load(legacy_path) if legacy_path.is_file() else {}
		workspace_template = load(workspace_path)
		dump(legacy_path, sidebar_doc(sidebar, legacy_template, app_name, module))
		dump(workspace_path, workspace_doc(sidebar, workspace_template))
		written.extend([legacy_path, workspace_path])
	print("Wrote " + ", ".join(str(path) for path in written))


if __name__ == "__main__":
	main()
