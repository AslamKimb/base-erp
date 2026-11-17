"""Create the stable Desk fixture the UI probe drives.

Run through dev/_run_probe.sh. Creates a
governed Material Request whose rule supplies two ordered approvers and leaves
it Pending, so the manager form and the first approver's queue are deterministic.
After the probe, run this script again with APPROVALS_UI_FIXTURE_ACTION=teardown.
An unfinished setup leaves recovery state that must be torn down before retrying.
"""

import json
import os
from pathlib import Path
from uuid import uuid4

import frappe
from frappe.utils import add_days, nowdate

from erpnext.approvals import service

TAG = "APPR-UI"
TITLE = f"{TAG}-access-{uuid4().hex[:12]}"
REQUESTER = "approval.requester@example.com"
APPROVER_ONE = "approval.one@example.com"
APPROVER_TWO = "approval.two@example.com"
ITEM = f"{TAG}-ITEM-{uuid4().hex[:12]}"
RULE_DOCTYPE = "Approval DocType Rule"
OUT = Path("/workspace/base-erp/.local/ui-fixture.json")
STATE = OUT.with_name("ui-fixture-restore.json")


def purge_previous(names):
	if not names:
		return
	request_names = frappe.get_all(
		service.REQUEST_DOCTYPE,
		filters={"reference_doctype": "Material Request", "reference_name": ["in", names]},
		pluck="name",
	)
	frappe.db.delete(service.DELIVERY_DOCTYPE, {"request": ["in", request_names]})
	frappe.db.delete(service.LOG_DOCTYPE, {"request": ["in", request_names]})
	frappe.db.delete(service.APPROVER_DOCTYPE, {"parenttype": service.REQUEST_DOCTYPE, "parent": ["in", request_names]})
	frappe.db.delete("Email Queue", {"reference_doctype": "Approval Request", "reference_name": ["in", request_names]})
	frappe.db.delete(service.REQUEST_DOCTYPE, {"name": ["in", request_names]})
	frappe.db.delete(service.DELIVERY_DOCTYPE, {"reference_doctype": "Material Request", "reference_name": ["in", names]})
	frappe.db.delete(service.LOG_DOCTYPE, {"reference_doctype": "Material Request", "reference_name": ["in", names]})
	frappe.db.delete("Email Queue", {"reference_doctype": "Material Request", "reference_name": ["in", names]})
	frappe.db.delete("Notification Log", {"document_type": "Material Request", "document_name": ["in", names]})
	frappe.db.delete(service.MIRROR_DOCTYPE, {"parenttype": "Material Request", "parent": ["in", names]})
	frappe.db.delete("Material Request Item", {"parenttype": "Material Request", "parent": ["in", names]})
	frappe.db.delete("Material Request", {"name": ["in", names]})
	frappe.db.commit()


def ensure_item():
	if frappe.db.exists("Item", ITEM):
		return frappe.get_doc("Item", ITEM)
	item = frappe.get_doc(
		{
			"doctype": "Item",
			"item_code": ITEM,
			"item_name": ITEM,
			"item_group": "Products",
			"stock_uom": "Nos",
			"is_stock_item": 1,
		}
	)
	item.insert(ignore_permissions=True)
	frappe.db.commit()
	return item


def ensure_rule():
	rule_name = frappe.db.get_value(
		RULE_DOCTYPE, {"document_type": "Material Request"}, "name"
	)
	values = {
		"enabled": 1,
		"assignment_source": "DocType",
		"approval_mode": "Sequential",
		"allow_self_approval": 0,
		"reset_on_edit": 1,
	}
	if not rule_name:
		raise RuntimeError("UI fixture requires a preconfigured Material Request approval rule")
	rule = frappe.get_doc(RULE_DOCTYPE, rule_name)
	settings = frappe.get_doc("Approval Settings")
	roster = [(int(row.sequence), row.approver_type, row.approver) for row in rule.approvers or []]
	if (
		any(rule.get(field) != value for field, value in values.items())
		or roster != [(1, "User", APPROVER_ONE), (2, "User", APPROVER_TWO)]
		or not any(row.rule == rule.name for row in settings.get("doctype_rules") or [])
	):
		raise RuntimeError("UI fixture requires a matching preconfigured rule and roster; shared policy was not changed")
	return rule.name


def teardown():
	require_disposable_site()
	if not STATE.exists():
		return
	frappe.set_user("Administrator")
	frappe.db.rollback()
	state = json.loads(STATE.read_text(encoding="utf-8"))
	if state.get("site") != frappe.local.site:
		raise RuntimeError("UI fixture recovery belongs to a different or unknown site")
	names = frappe.get_all("Material Request", filters={"title": state["title"]}, pluck="name")
	purge_previous(names)
	if state["item_owned"] and frappe.db.exists("Item", state["item"]):
		frappe.delete_doc("Item", state["item"], ignore_permissions=True)
	frappe.db.commit()
	if state.get("rule"):
		raise RuntimeError("Legacy policy recovery requires manual review; recovery state retained")
	STATE.unlink()


def main():
	require_disposable_site()
	frappe.set_user("Administrator")
	if STATE.exists():
		raise RuntimeError("UI fixture recovery is pending; run teardown before setup")
	if frappe.db.exists("Item", ITEM) or frappe.db.exists("Material Request", {"title": TITLE}):
		raise RuntimeError("UI fixture identity already exists")
	STATE.write_text(json.dumps({
		"site": frappe.local.site,
		"title": TITLE,
		"item": ITEM,
		"item_owned": True,
	}), encoding="utf-8")
	try:
		create_fixture(ensure_item())
	except BaseException:
		teardown()
		raise


def require_disposable_site():
	site = frappe.local.site
	if site != "base-erp.localhost" or os.environ.get("APPROVALS_TEST_SITE") != site:
		raise RuntimeError("UI fixture requires explicit APPROVALS_TEST_SITE=base-erp.localhost")


def create_fixture(item):
	ensure_rule()
	company = frappe.get_all("Company", pluck="name", limit=1)[0]
	warehouse = frappe.db.get_value("Warehouse", {"company": company, "is_group": 0}, "name")
	row = {
		"item_code": ITEM,
		"item_name": item.item_name,
		"description": "UI verification line",
		"qty": 2,
		"uom": item.stock_uom,
		"stock_uom": item.stock_uom,
		"conversion_factor": 1,
		"schedule_date": add_days(nowdate(), 3),
	}
	if warehouse:
		row["warehouse"] = warehouse

	frappe.set_user(REQUESTER)
	mr = frappe.get_doc(
		{
			"doctype": "Material Request",
			"title": TITLE,
			"material_request_type": "Material Issue",
			"company": company,
			"transaction_date": nowdate(),
			"schedule_date": add_days(nowdate(), 3),
			"items": [row],
		}
	)
	mr.insert()
	frappe.db.commit()
	token = {
		"expected_modified": str(mr.modified),
		"expected_cycle": 0,
		"expected_revision": 0,
	}
	service.request_approval("Material Request", mr.name, **token)
	frappe.db.commit()
	frappe.set_user("Administrator")

	request = service.get_current_request("Material Request", mr.name)
	OUT.write_text(
		json.dumps({"site": frappe.local.site, "name": mr.name, "title": TITLE, "request": request.name}),
		encoding="utf-8",
	)
	print("UI_FIXTURE", mr.name, TITLE)


if os.environ.get("APPROVALS_UI_FIXTURE_ACTION") == "teardown":
	teardown()
else:
	main()
