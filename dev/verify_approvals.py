"""Runtime verification for S001 Reusable Document Approvals.

Runs inside the bench process:
    APPROVALS_TEST_SITE=base-erp.localhost bench --site base-erp.localhost execute "(__import__('runpy').run_path('<this file>'), None)[1]"

Dev-site only. Creates tagged fixtures (title ``APPR-VERIFY-*``), exercises the
service against real DocTypes, and prints a PASS/FAIL line per check.
"""

import json
import os
from uuid import uuid4

import frappe
from frappe.utils import add_days, now_datetime, nowdate

from erpnext.approvals import api, notifications, service

TAG = "APPR-VERIFY"
STAMP = uuid4().hex
RULE_DOCTYPE = "Approval DocType Rule"

REQUESTER = "approval.requester@example.com"
APPROVER_ONE = "approval.one@example.com"
APPROVER_TWO = "approval.two@example.com"
OUTSIDER = "approval.outsider@example.com"
PASSWORD = "Approval#2026!"
ITEM = f"{TAG}-ITEM"
SUPPLIER = f"{TAG}-SUPPLIER-{STAMP}"

RESULTS = []
OWNED = {"Material Request": [], "Purchase Order": []}
CREATED = []


# ---------------------------------------------------------------------------
# Harness
# ---------------------------------------------------------------------------


def check(name, fn):
	previous_mode = None
	notification_settings = None
	try:
		frappe.set_user("Administrator")
		if fn is c_parallel_mode:
			rule_name = frappe.db.get_value(RULE_DOCTYPE, {"document_type": "Material Request"}, "name")
			previous_mode = frappe.db.get_value(RULE_DOCTYPE, rule_name, "approval_mode")
		if fn is c_notifications:
			exists = frappe.db.exists("Notification Settings", APPROVER_TWO)
			notification_settings = (
				bool(exists),
				frappe.db.get_value("Notification Settings", APPROVER_TWO, "enabled") if exists else None,
			)
		fn()
		frappe.db.commit()
		RESULTS.append((name, "PASS", ""))
		print("PASS", name)
	except Exception as exc:
		frappe.db.rollback()
		RESULTS.append((name, "FAIL", f"{type(exc).__name__}: {exc}"))
		print("FAIL", name, "|", type(exc).__name__, "|", str(exc)[:400])
	finally:
		if previous_mode:
			frappe.set_user("Administrator")
			set_material_request_mode(previous_mode)
		if notification_settings is not None:
			frappe.set_user("Administrator")
			frappe.db.rollback()
			if notification_settings[0]:
				frappe.db.set_value("Notification Settings", APPROVER_TWO, "enabled", notification_settings[1])
			elif frappe.db.exists("Notification Settings", APPROVER_TWO):
				frappe.delete_doc("Notification Settings", APPROVER_TWO, ignore_permissions=True)
			frappe.db.commit()
			frappe.clear_cache()


def eq(actual, expected, label):
	assert actual == expected, f"{label}: {actual!r} != {expected!r}"


def truthy(value, label):
	assert value, label


def expect_error(code, fn, kind=service.ApprovalError):
	try:
		fn()
	except kind as exc:
		got = getattr(exc, "code", None)
		if code is not None:
			assert got == code, f"expected {code}, got {got} ({exc})"
		frappe.db.rollback()
		return
	except Exception as exc:  # noqa: BLE001 - report the wrong class explicitly
		frappe.db.rollback()
		raise AssertionError(f"expected {code or kind.__name__}, got {type(exc).__name__}: {exc}") from exc
	raise AssertionError(f"expected {code or kind.__name__}, no error raised")


def setup():
	frappe.set_user("Administrator")
	print("SETUP start", STAMP)
	ensure_item()
	ensure_supplier()
	ensure_users()
	ensure_email_account()
	ensure_policy()
	print("SETUP done")


def cleanup():
	frappe.set_user("Administrator")
	frappe.db.rollback()
	purge("Material Request", OWNED["Material Request"], "Material Request Item")
	purge("Purchase Order", OWNED["Purchase Order"], "Purchase Order Item")
	for doctype, name in reversed(CREATED):
		if frappe.db.exists(doctype, name):
			frappe.delete_doc(doctype, name, ignore_permissions=True)
	frappe.db.commit()


def purge(doctype, names, child_doctype):
	"""Remove fixture documents and every approval artifact pointing at them."""
	if not names:
		return
	request_names = frappe.get_all(
		service.REQUEST_DOCTYPE,
		filters={"reference_doctype": doctype, "reference_name": ["in", names]},
		pluck="name",
	)
	if request_names:
		frappe.db.delete(service.DELIVERY_DOCTYPE, {"request": ["in", request_names]})
		frappe.db.delete(service.LOG_DOCTYPE, {"request": ["in", request_names]})
		frappe.db.delete(service.APPROVER_DOCTYPE, {"parenttype": service.REQUEST_DOCTYPE, "parent": ["in", request_names]})
		frappe.db.delete("Email Queue", {"reference_doctype": "Approval Request", "reference_name": ["in", request_names]})
		frappe.db.delete(service.REQUEST_DOCTYPE, {"name": ["in", request_names]})
	frappe.db.delete(service.DELIVERY_DOCTYPE, {"reference_doctype": doctype, "reference_name": ["in", names]})
	frappe.db.delete(service.LOG_DOCTYPE, {"reference_doctype": doctype, "reference_name": ["in", names]})
	frappe.db.delete("Email Queue", {"reference_doctype": doctype, "reference_name": ["in", names]})
	frappe.db.delete("Notification Log", {"document_type": doctype, "document_name": ["in", names]})
	frappe.db.delete(service.MIRROR_DOCTYPE, {"parenttype": doctype, "parent": ["in", names]})
	frappe.db.delete(child_doctype, {"parenttype": doctype, "parent": ["in", names]})
	frappe.db.delete(doctype, {"name": ["in", names]})


def ensure_item():
	if frappe.db.exists("Item", ITEM):
		return
	uoms = frappe.get_all("UOM", filters={"enabled": 1}, pluck="name", limit=1)
	uom = "Nos" if frappe.db.exists("UOM", "Nos") else (uoms[0] if uoms else "Nos")
	item = frappe.get_doc(
		{
			"doctype": "Item",
			"item_code": ITEM,
			"item_name": ITEM,
			"item_group": "Products",
			"stock_uom": uom,
			"is_stock_item": 1,
		}
	)
	item.insert(ignore_permissions=True)
	CREATED.append(("Item", item.name))
	frappe.db.commit()


def ensure_user(email, roles):
	if frappe.db.exists("User", email):
		return
	else:
		user = frappe.get_doc(
			{
				"doctype": "User",
				"email": email,
				"first_name": email.split("@")[0],
				"enabled": 1,
				"user_type": "System User",
				"send_welcome_email": 0,
				"new_password": PASSWORD,
				"roles": [{"role": role} for role in roles],
			}
		)
		user.insert(ignore_permissions=True)
		CREATED.append(("User", user.name))
	frappe.db.commit()


def ensure_users():
	ensure_user(REQUESTER, ["Stock User", "Purchase User"])
	ensure_user(APPROVER_ONE, ["Employee"])
	ensure_user(APPROVER_TWO, ["Employee"])
	ensure_user(OUTSIDER, ["Employee"])


def ensure_supplier():
	if frappe.db.exists("Supplier", SUPPLIER):
		return
	group = frappe.get_all("Supplier Group", filters={"is_group": 0}, pluck="name", limit=1)
	doc = {
		"doctype": "Supplier",
		"supplier_name": SUPPLIER,
		"supplier_type": "Company",
		"supplier_group": group[0] if group else "All Supplier Groups",
	}
	supplier = frappe.get_doc(doc).insert(ignore_permissions=True)
	CREATED.append(("Supplier", supplier.name))
	frappe.db.commit()


def ensure_email_account():
	"""Dev fixture: an outgoing account makes frappe.sendmail hand off to Email Queue."""
	if frappe.db.exists("Email Account", {"email_account_name": "Approval Dev Outgoing"}):
		return
	account = frappe.get_doc(
		{
			"doctype": "Email Account",
			"email_account_name": "Approval Dev Outgoing",
			"email_id": "approvals-dev@example.com",
			"enable_outgoing": 1,
			"default_outgoing": 1,
			"awaiting_password": 1,
			"no_smtp_authentication": 1,
			"smtp_server": "localhost",
			"smtp_port": 1025,
			"use_tls": 0,
			"use_ssl": 0,
		}
	).insert(ignore_permissions=True)
	CREATED.append(("Email Account", account.name))
	frappe.db.commit()


def ensure_rule(document_type):
	name = frappe.db.get_value(RULE_DOCTYPE, {"document_type": document_type}, "name")
	values = {
		"enabled": 1,
		"assignment_source": "Document",
		"approval_mode": "Sequential",
		"allow_self_approval": 0,
		"reset_on_edit": 1,
	}
	if not name:
		raise RuntimeError(f"Missing preconfigured approval rule for {document_type}")
	rule = frappe.get_doc(RULE_DOCTYPE, name)
	settings = frappe.get_doc("Approval Settings")
	if any(rule.get(field) != value for field, value in values.items()) or not any(
		row.rule == name for row in settings.get("doctype_rules") or []
	):
		raise RuntimeError(f"Approval rule for {document_type} differs from fixture; shared policy was not changed")
	return rule.name


def ensure_policy():
	for document_type in ("Material Request", "Purchase Order"):
		ensure_rule(document_type)
	assert service.is_governed("Material Request"), "Material Request is not governed after setup"
	assert service.is_governed("Purchase Order"), "Purchase Order is not governed after setup"


def set_material_request_mode(mode):
	rule_name = frappe.db.get_value(
		RULE_DOCTYPE, {"document_type": "Material Request"}, "name"
	)
	if frappe.db.get_value(RULE_DOCTYPE, rule_name, "approval_mode") != mode:
		raise RuntimeError(f"BLOCKED: approval mode must already be {mode}; shared policy was not changed")


def company():
	return frappe.get_all("Company", pluck="name", limit=1)[0]


def new_mr(title, qty=2):
	frappe.set_user(REQUESTER)
	item = frappe.get_doc("Item", ITEM)
	warehouse = frappe.db.get_value("Warehouse", {"company": company(), "is_group": 0}, "name")
	row = {
		"item_code": ITEM,
		"item_name": item.item_name,
		"description": "Approval verification line",
		"qty": qty,
		"uom": item.stock_uom,
		"stock_uom": item.stock_uom,
		"conversion_factor": 1,
		"schedule_date": add_days(nowdate(), 3),
	}
	if warehouse:
		row["warehouse"] = warehouse
	mr = frappe.get_doc(
		{
			"doctype": "Material Request",
			"title": f"{TAG}-{STAMP}-{title}",
			"material_request_type": "Material Issue",
			"company": company(),
			"transaction_date": nowdate(),
			"schedule_date": add_days(nowdate(), 3),
			"items": [row],
		}
	)
	try:
		mr.insert()
	finally:
		if mr.name and frappe.db.get_value("Material Request", mr.name, "title") == f"{TAG}-{STAMP}-{title}":
			OWNED["Material Request"].append(mr.name)
	frappe.db.commit()
	frappe.set_user("Administrator")
	return mr.name


def tokens(name):
	request = service.get_current_request("Material Request", name)
	return {
		"expected_modified": str(frappe.db.get_value("Material Request", name, "modified")),
		"expected_cycle": int(request.cycle) if request else 0,
		"expected_revision": int(request.revision) if request else 0,
	}


def current(name):
	return service.get_current_request("Material Request", name)


def rows(name):
	request = current(name)
	return [(row.approver, int(row.sequence or 0), row.status) for row in (request.approvers or [])]


def log_types(request_name):
	return [
		row.event_type
		for row in frappe.get_all(
			service.LOG_DOCTYPE,
			filters={"request": request_name},
			fields=["event_type"],
			order_by="creation asc, name asc",
		)
	]


def roster(*users):
	return [{"approver": user, "sequence": index + 1} for index, user in enumerate(users)]


def submit(name):
	frappe.set_user(REQUESTER)
	try:
		doc = frappe.get_doc("Material Request", name)
		doc.submit()
		frappe.db.commit()
	finally:
		frappe.set_user("Administrator")


def request_it(name, token=None, operation_id=None):
	frappe.set_user(REQUESTER)
	try:
		result = service.request_approval(
			"Material Request", name, operation_id=operation_id, **(token or tokens(name))
		)
		frappe.db.commit()
		return result
	finally:
		frappe.set_user("Administrator")


def projection(name):
	return frappe.db.get_value(
		"Material Request", name, ["approval_status", "approval_request", "approval_cycle"], as_dict=True
	)


def approve_when_ready(name, user, remarks=None):
	frappe.set_user(user)
	service.approve("Material Request", name, remarks=remarks, **tokens(name))
	frappe.db.commit()
	frappe.set_user("Administrator")


def new_po(title):
	frappe.set_user(REQUESTER)
	item = frappe.get_doc("Item", ITEM)
	warehouse = frappe.db.get_value("Warehouse", {"company": company(), "is_group": 0}, "name")
	po = frappe.get_doc(
		{
			"doctype": "Purchase Order",
			"supplier": SUPPLIER,
			"company": company(),
			"transaction_date": nowdate(),
			"currency": frappe.db.get_value("Company", company(), "default_currency"),
			"items": [
				{
					"item_code": ITEM,
					"item_name": item.item_name,
					"description": "Approval reuse verification line",
					"qty": 1,
					"rate": 10,
					"uom": item.stock_uom,
					"stock_uom": item.stock_uom,
					"conversion_factor": 1,
					"schedule_date": add_days(nowdate(), 3),
					"warehouse": warehouse,
				}
			],
		}
	)
	try:
		po.insert()
	finally:
		if po.name and frappe.db.get_value("Purchase Order", po.name, "supplier") == SUPPLIER:
			OWNED["Purchase Order"].append(po.name)
	frappe.db.commit()
	frappe.set_user("Administrator")
	return po.name


def po_tokens(name):
	request = service.get_current_request("Purchase Order", name)
	return {
		"expected_modified": str(frappe.db.get_value("Purchase Order", name, "modified")),
		"expected_cycle": int(request.cycle) if request else 0,
		"expected_revision": int(request.revision) if request else 0,
	}


def submit_doc(doctype, name):
	frappe.set_user(REQUESTER)
	try:
		frappe.get_doc(doctype, name).submit()
		frappe.db.commit()
	finally:
		frappe.set_user("Administrator")


# ---------------------------------------------------------------------------
# Checks
# ---------------------------------------------------------------------------


def c_schema():
	doctypes = frappe.get_all("DocType", filters={"module": "Approvals"}, pluck="name")
	eq(len(doctypes), 10, "approval doctypes")
	for doctype in ("Approval Settings", "Approval Request", "Approval Log"):
		truthy(frappe.db.exists("DocType", doctype), f"missing {doctype}")
	fields = frappe.get_all(
		"Custom Field",
		filters={"dt": "Material Request", "fieldname": ["in", ["approval_status", "approvers", "approval_request", "approval_cycle"]]},
		pluck="fieldname",
	)
	eq(sorted(fields), ["approval_cycle", "approval_request", "approval_status", "approvers"], "projection fields")
	truthy(frappe.db.has_column("Approval Request", "revision"), "Approval Request.revision column")
	truthy(frappe.db.exists("Workspace", "Approvals"), "workspace")
	truthy(frappe.db.exists("Sidebar", "Approvals"), "sidebar")
	truthy(frappe.db.exists("Page", "pending-approvals"), "page")
	truthy(frappe.db.exists("Report", "Approval Log"), "report")
	eq(frappe.local.module_app.get("approvals"), "erpnext", "module app")
	# hooks are what make the gate reach Desk, API, bulk and Workflow submits
	doc_events = repr(frappe.get_hooks("doc_events"))
	for hook in (
		"erpnext.approvals.service.validate_reference",
		"erpnext.approvals.service.before_submit",
		"erpnext.approvals.service.on_submit",
		"erpnext.approvals.service.on_cancel",
		"erpnext.approvals.service.on_trash",
		"erpnext.approvals.service.before_rename",
	):
		truthy(hook in doc_events, f"doc event {hook}")
	truthy("Approval Request" in frappe.get_hooks("has_permission"), "has_permission hook")
	truthy("Approval Request" in frappe.get_hooks("permission_query_conditions"), "permission query hook")
	scheduler = repr(frappe.get_hooks("scheduler_events"))
	truthy("erpnext.approvals.notifications.flush" in scheduler, "notification sweeper scheduled")


def c_unassigned_request():
	name = new_mr("unassigned")
	# A governed draft with no cycle advertises Pending Approval from its first
	# save, so the UI never claims the gate is irrelevant.
	eq(projection(name)["approval_status"], "Pending Approval", "fresh draft projection")
	expect_error("APPROVAL_REQUIRED", lambda: submit(name))
	frappe.set_user(REQUESTER)
	request_it(name)
	frappe.db.commit()
	frappe.set_user("Administrator")
	request = current(name)
	eq(request.status, "Pending", "request status")
	eq(int(request.cycle), 1, "cycle")
	eq(len(request.approvers or []), 0, "approvers")
	eq(projection(name)["approval_status"], "Pending Approval", "pending projection")
	expect_error("UNASSIGNED_APPROVERS", lambda: submit(name))
	expect_error("REJECTION_REASON_REQUIRED", lambda: service.reject("Material Request", name, "", **tokens(name)))
	expect_error("APPROVAL_EXISTS", lambda: service.request_approval("Material Request", name, **tokens(name)))
	log = log_types(request.name)
	eq(log[0], "Request", "first event")
	Ctx.unassigned = {"name": name, "request": request.name}


def c_assignment_rules():
	ctx = Ctx.unassigned
	frappe.set_user(REQUESTER)
	expect_error("NOT_PERMITTED", lambda: service.set_approvers("Material Request", ctx["name"], roster(APPROVER_ONE), **tokens(ctx["name"])), kind=frappe.PermissionError)
	frappe.set_user("Administrator")
	expect_error(
		"SELF_APPROVAL_DENIED",
		lambda: service.set_approvers("Material Request", ctx["name"], roster(REQUESTER), **tokens(ctx["name"])),
	)
	expect_error(
		"INVALID_ROSTER",
		lambda: service.set_approvers(
			"Material Request", ctx["name"], roster(APPROVER_ONE, APPROVER_ONE), **tokens(ctx["name"])
		),
	)
	service.set_approvers("Material Request", ctx["name"], roster(APPROVER_ONE, APPROVER_TWO), **tokens(ctx["name"]))
	frappe.db.commit()
	request = current(ctx["name"])
	eq(request.status, "Pending", "assigned status")
	eq(int(request.current_sequence), 1, "sequence")
	eq(rows(ctx["name"]), [(APPROVER_ONE, 1, "Pending"), (APPROVER_TWO, 2, "Pending")], "roster")
	mirror = frappe.get_all(
		service.MIRROR_DOCTYPE,
		filters={"parenttype": "Material Request", "parent": ctx["name"]},
		fields=["approver", "sequence", "status"],
		order_by="sequence asc",
	)
	eq([(row.approver, int(row.sequence), row.status) for row in mirror], [(APPROVER_ONE, 1, "Pending"), (APPROVER_TWO, 2, "Pending")], "mirror")
	eq(log_types(request.name), ["Request", "Assign"], "events after assign")
	ctx["tokens"] = tokens(ctx["name"])


def c_sequential_decisions():
	ctx = Ctx.unassigned
	name = ctx["name"]
	frappe.set_user(APPROVER_TWO)
	token = tokens(name)
	expect_error("NOT_YOUR_TURN", lambda: service.approve("Material Request", name, **token))
	approve_when_ready(name, APPROVER_ONE, "First approval")
	request = current(name)
	eq(request.status, "In Progress", "status after first approval")
	eq(int(request.current_sequence), 2, "next sequence")
	eq(projection(name)["approval_status"], "Pending Approval", "projection stays pending")
	expect_error("APPROVAL_REQUIRED", lambda: submit(name))
	approve_when_ready(name, APPROVER_TWO, "Second approval")
	request = current(name)
	eq(request.status, "Approved", "final status")
	eq(int(request.current_sequence), 0, "sequence reset")
	eq(projection(name)["approval_status"], "Approved", "approved projection")
	eq(
		frappe.get_all(
			service.MIRROR_DOCTYPE,
			filters={"parenttype": "Material Request", "parent": name},
			fields=["approver", "status"],
			order_by="sequence asc",
		),
		[
			{"approver": APPROVER_ONE, "status": "Approved"},
			{"approver": APPROVER_TWO, "status": "Approved"},
		],
		"mirror statuses",
	)
	submit(name)
	request = current(name)
	eq(int(request.is_closed), 1, "closed after submit")
	eq(request.closed_reason, "Submitted", "close reason")
	eq(log_types(request.name), ["Request", "Assign", "Approve", "Approve", "Submit"], "decision events")
	expect_error(
		"INVALID_TRANSITION",
		lambda: service.request_approval("Material Request", name, **tokens(name)),
	)


def c_forged_projection():
	name = new_mr("forged")
	request_it(name)
	frappe.db.commit()
	service.set_approvers("Material Request", name, roster(APPROVER_ONE), **tokens(name))
	frappe.db.commit()
	frappe.set_user(REQUESTER)
	doc = frappe.get_doc("Material Request", name)
	doc.approval_status = "Approved"
	try:
		doc.save()
	except frappe.PermissionError:
		frappe.db.rollback()
	else:
		raise AssertionError("forged approval_status was accepted")
	frappe.set_user("Administrator")
	doc = frappe.get_doc("Material Request", name)
	doc.approvers[0].status = "Approved"
	try:
		doc.save()
	except frappe.PermissionError:
		frappe.db.rollback()
	else:
		raise AssertionError("forged approver row was accepted")


def c_rejection_and_withdraw():
	name = new_mr("rejection")
	request_it(name)
	frappe.db.commit()
	service.set_approvers("Material Request", name, roster(APPROVER_ONE, APPROVER_TWO), **tokens(name))
	frappe.db.commit()
	frappe.set_user(APPROVER_ONE)
	expect_error("REJECTION_REASON_REQUIRED", lambda: service.reject("Material Request", name, "  ", **tokens(name)))
	service.reject("Material Request", name, "Budget not verified", **tokens(name))
	frappe.db.commit()
	frappe.set_user("Administrator")
	request = current(name)
	eq(request.status, "Rejected", "rejected status")
	eq(projection(name)["approval_status"], "Rejected", "rejected projection")
	eq(frappe.db.get_value(service.APPROVER_DOCTYPE, request.approvers[0].name, "remarks"), "Budget not verified", "rejection remarks")
	expect_error("APPROVAL_REJECTED", lambda: submit(name))
	frappe.set_user(APPROVER_TWO)
	expect_error("APPROVAL_REJECTED", lambda: service.approve("Material Request", name, **tokens(name)))
	frappe.set_user(APPROVER_ONE)
	service.withdraw_rejection_and_approve("Material Request", name, "Budget clarified", **tokens(name))
	frappe.db.commit()
	frappe.set_user("Administrator")
	request = current(name)
	eq(request.status, "In Progress", "resumed status")
	eq(int(request.current_sequence), 2, "resumed at next approver")
	eq(rows(name)[0], (APPROVER_ONE, 1, "Approved"), "rejector row approved")
	truthy("Withdraw Rejection" in log_types(request.name), "withdraw event")
	approve_when_ready(name, APPROVER_TWO, "Approved after withdrawal")
	eq(current(name).status, "Approved", "approved after withdraw")
	submit(name)
	eq(current(name).closed_reason, "Submitted", "submitted after withdraw")


def c_withdraw_request_and_rerequest():
	name = new_mr("withdraw")
	request_it(name)
	frappe.db.commit()
	service.set_approvers("Material Request", name, roster(APPROVER_ONE), **tokens(name))
	frappe.db.commit()
	frappe.set_user(REQUESTER)
	service.withdraw_request("Material Request", name, "Please rework", **tokens(name))
	frappe.db.commit()
	frappe.set_user("Administrator")
	request = current(name)
	eq(int(request.is_closed), 1, "withdrawn closed")
	eq(request.closed_reason, "Withdrawn", "withdrawn reason")
	eq(projection(name)["approval_status"], "Pending Approval", "withdrawn projection")
	expect_error("APPROVAL_CLOSED", lambda: submit(name))
	request_it(name)
	frappe.db.commit()
	request = current(name)
	eq(int(request.cycle), 2, "re-request cycle")
	eq(request.status, "Pending", "re-request unassigned")
	eq(len(request.approvers or []), 0, "re-request roster empty")
	eq(projection(name)["approval_cycle"], 2, "projection cycle")


def c_reset_on_edit():
	name = new_mr("reset")
	request_it(name)
	frappe.db.commit()
	service.set_approvers("Material Request", name, roster(APPROVER_ONE, APPROVER_TWO), **tokens(name))
	frappe.db.commit()
	approve_when_ready(name, APPROVER_ONE, "Before edit")
	request_one = current(name)
	eq(request_one.status, "In Progress", "pre-edit status")
	frappe.set_user(REQUESTER)
	doc = frappe.get_doc("Material Request", name)
	doc.items[0].qty = 3
	doc.save()
	frappe.db.commit()
	frappe.set_user("Administrator")
	old = frappe.get_doc(service.REQUEST_DOCTYPE, request_one.name, check_permission=False)
	eq(int(old.is_closed), 1, "old cycle closed")
	eq(old.closed_reason, "Superseded", "old cycle superseded")
	request_two = current(name)
	eq(int(request_two.cycle), 2, "new cycle")
	eq(request_two.status, "Pending", "new cycle pending")
	eq(rows(name), [(APPROVER_ONE, 1, "Pending"), (APPROVER_TWO, 2, "Pending")], "new roster reset")
	eq(projection(name)["approval_cycle"], 2, "projection cycle reset")
	truthy("Reset" in log_types(old.name), "reset audit event")
	eq(log_types(request_two.name), ["Request"], "successor request event")
	expect_error("APPROVAL_REQUIRED", lambda: submit(name))
	approve_when_ready(name, APPROVER_ONE, "After reset one")
	approve_when_ready(name, APPROVER_TWO, "After reset two")
	submit(name)
	eq(current(name).closed_reason, "Submitted", "submitted after reset")


def c_parallel_mode():
	set_material_request_mode("Parallel")
	name = new_mr("parallel")
	request_it(name)
	frappe.db.commit()
	service.set_approvers("Material Request", name, roster(APPROVER_ONE, APPROVER_TWO), **tokens(name))
	frappe.db.commit()
	eq(current(name).approval_mode, "Parallel", "mode snapshot")
	approve_when_ready(name, APPROVER_TWO, "Parallel second first")
	request = current(name)
	eq(request.status, "In Progress", "parallel partial")
	eq(int(request.current_sequence), 0, "parallel no sequence")
	approve_when_ready(name, APPROVER_ONE, "Parallel first last")
	eq(current(name).status, "Approved", "parallel approved")
	submit(name)
	set_material_request_mode("Sequential")
	policy_events = frappe.get_all(
		service.LOG_DOCTYPE,
		filters={"event_type": "Policy Change"},
		fields=["before_revision", "after_revision"],
		order_by="creation desc",
		limit=2,
	)
	eq(len(policy_events), 2, "policy change audit")
	truthy(policy_events[0]["after_revision"] == policy_events[0]["before_revision"] + 1, "revision increments")


def c_force_approve():
	name = new_mr("force")
	request_it(name)
	frappe.db.commit()
	service.set_approvers("Material Request", name, roster(APPROVER_ONE, APPROVER_TWO), **tokens(name))
	frappe.db.commit()
	expect_error("REJECTION_REASON_REQUIRED", lambda: service.force_approve("Material Request", name, " ", **tokens(name)))
	service.force_approve("Material Request", name, "Audit committee override", **tokens(name))
	frappe.db.commit()
	request = current(name)
	eq(request.status, "Approved", "forced status")
	eq(request.override_by, "Administrator", "override actor")
	eq(request.override_reason, "Audit committee override", "override reason")
	eq(rows(name), [(APPROVER_ONE, 1, "Pending"), (APPROVER_TWO, 2, "Pending")], "override does not fake rows")
	truthy("Override" in log_types(request.name), "override event")
	submit(name)
	eq(current(name).closed_reason, "Submitted", "forced submit")


def c_content_divergence():
	name = new_mr("content")
	request_it(name)
	frappe.db.commit()
	service.set_approvers("Material Request", name, roster(APPROVER_ONE), **tokens(name))
	frappe.db.commit()
	token = tokens(name)
	frappe.db.sql(
		"update `tabMaterial Request` set transaction_date = %s where name = %s",
		(add_days(nowdate(), 1), name),
	)
	frappe.db.commit()
	frappe.set_user(APPROVER_ONE)
	expect_error("CONTENT_CHANGED", lambda: service.approve("Material Request", name, **token))
	frappe.db.rollback()
	frappe.set_user("Administrator")
	frappe.db.sql(
		"update `tabMaterial Request` set transaction_date = %s where name = %s",
		(nowdate(), name),
	)
	frappe.db.commit()


def c_access_control():
	name = new_mr("access")
	request_it(name)
	frappe.db.commit()
	service.set_approvers("Material Request", name, roster(APPROVER_ONE, APPROVER_TWO), **tokens(name))
	frappe.db.commit()
	request_name = current(name).name

	frappe.set_user(REQUESTER)
	truthy(frappe.has_permission("Material Request", "read", name), "requester ordinary read")
	payload = service.get_request(request_name)
	eq(payload["requester"], REQUESTER, "requester sees request")
	truthy(payload["actions"]["can_approve"] is False, "requester cannot act")
	frappe.set_user("Administrator")
	frappe.db.commit()

	frappe.set_user(APPROVER_ONE)
	truthy(not frappe.has_permission("Material Request", "read", name), "assignee has no ordinary read")
	viewer = service.read_reference(request_name)
	eq(viewer["access_basis"], "approval_only", "scoped viewer")
	truthy(viewer.get("warnings"), "scoped viewer warning")
	truthy(viewer["fields"].get("company"), "scoped viewer shows business fields")
	eq(
		frappe.get_all(
			"DocShare", filters={"share_doctype": "Material Request", "share_name": name}
		),
		[],
		"no DocShare",
	)
	try:
		visible_logs = frappe.get_list("Approval Log", pluck="name")
	except frappe.PermissionError:
		visible_logs = []
	eq(visible_logs, [], "non-manager cannot list approval log")
	try:
		visible_requests = frappe.get_list("Approval Request", pluck="name")
	except frappe.PermissionError:
		visible_requests = []
	eq(visible_requests, [], "non-manager cannot list requests")
	truthy(not frappe.has_permission("Approval Request", "read", request_name), "assignee cannot read requests")
	payload = service.get_request(request_name)
	truthy(payload["actions"]["can_approve"], "assignee can act")
	frappe.set_user("Administrator")
	frappe.db.commit()

	frappe.set_user(OUTSIDER)
	expect_error("NOT_PERMITTED", lambda: service.get_request(request_name), kind=frappe.PermissionError)
	truthy(not frappe.has_permission("Approval Request", "read", request_name), "outsider cannot read requests")
	expect_error("NOT_PERMITTED", lambda: service.read_reference(request_name), kind=frappe.PermissionError)
	frappe.set_user("Administrator")
	frappe.db.commit()


def deliver_owned(requests):
	for row in frappe.get_all(
		service.DELIVERY_DOCTYPE,
		filters={"request": ["in", requests], "state": ["in", ["Pending", "Queued"]]},
		fields=["name"],
	):
		notifications._deliver(frappe.get_doc(service.DELIVERY_DOCTYPE, row.name))


def c_notifications():
	requests = []
	for doctype, names in OWNED.items():
		if names:
			requests.extend(frappe.get_all(
				service.REQUEST_DOCTYPE,
				filters={"reference_doctype": doctype, "reference_name": ["in", names]},
				pluck="name",
			))
	delivery_filter = {"request": ["in", requests]}
	batch = frappe.get_all(service.DELIVERY_DOCTYPE, filters=delivery_filter, fields=["name"])
	truthy(len(batch) > 0, "delivery intents queued")
	deliver_owned(requests)
	frappe.db.commit()
	deliveries = frappe.get_all(
		service.DELIVERY_DOCTYPE,
		filters=delivery_filter,
		fields=["name", "recipient", "channel", "state", "delivery_key", "provider_reference", "attempt_count", "last_error_code"],
	)
	states = {row["state"] for row in deliveries}
	truthy(states & {"Sent", "Queued"}, f"delivery settles ({states})")
	truthy(any(row["channel"] == "In App" and row["state"] == "Sent" for row in deliveries), "in-app delivered")
	truthy(any(row["channel"] == "Email" and row["state"] in ("Queued", "Sent") for row in deliveries), "email handed to queue")
	truthy(len({row["delivery_key"] for row in deliveries}) == len(deliveries), "delivery keys unique")
	request_doc = frappe.get_doc(service.REQUEST_DOCTYPE, current(Ctx.unassigned["name"]).name, check_permission=False)
	event = frappe.get_all(service.LOG_DOCTYPE, filters={"request": request_doc.name}, fields=["name"], order_by="creation desc", limit=1)[0].name
	before = frappe.db.count(service.DELIVERY_DOCTYPE, delivery_filter)
	notifications.queue(
		frappe.get_doc(service.LOG_DOCTYPE, event), [APPROVER_ONE], "Dedupe probe", "Dedupe probe", request_doc
	)
	frappe.db.commit()
	after_first = frappe.db.count(service.DELIVERY_DOCTYPE, delivery_filter)
	notifications.queue(
		frappe.get_doc(service.LOG_DOCTYPE, event), [APPROVER_ONE], "Dedupe probe", "Dedupe probe", request_doc
	)
	frappe.db.commit()
	after_second = frappe.db.count(service.DELIVERY_DOCTYPE, delivery_filter)
	eq(after_second, after_first, "queue dedupe")
	truthy(after_first - before <= 2, "dedupe probe adds at most one in-app and one email intent")
	eq(len({row["delivery_key"] for row in frappe.get_all(service.DELIVERY_DOCTYPE, filters=delivery_filter, fields=["delivery_key"])}), after_second, "delivery keys unique after probe")

	# preference suppression is visible, never silent
	settings_name = APPROVER_TWO
	if not frappe.db.exists("Notification Settings", settings_name):
		frappe.get_doc({"doctype": "Notification Settings", "name": settings_name}).insert(
			ignore_permissions=True
		)
	probe_event = frappe.get_doc(
		{
			"doctype": service.LOG_DOCTYPE,
			"request": request_doc.name,
			"reference_doctype": "Material Request",
			"reference_name": Ctx.unassigned["name"],
			"cycle": 1,
			"event_type": "Policy Change",
			"actor": "Administrator",
			"correlation_id": f"{TAG}-{STAMP}-suppress",
			"event_key": f"{TAG}-{STAMP}-suppress",
		}
	)
	probe_event.insert(ignore_permissions=True)
	frappe.db.commit()
	frappe.db.set_value("Notification Settings", settings_name, "enabled", 0)
	frappe.db.commit()
	frappe.clear_cache()
	notifications.queue(probe_event, [APPROVER_TWO], "Suppressed probe", "Suppressed probe", request_doc)
	frappe.db.commit()
	for row in frappe.get_all(service.DELIVERY_DOCTYPE, filters={"event": probe_event.name}, pluck="name"):
		notifications._deliver(frappe.get_doc(service.DELIVERY_DOCTYPE, row))
	frappe.db.commit()
	suppressed = frappe.get_all(
		service.DELIVERY_DOCTYPE,
		filters={"event": probe_event.name, "recipient": APPROVER_TWO},
		fields=["channel", "state", "last_error_code"],
	)
	truthy(suppressed, "suppression probe queued")
	in_app = [row for row in suppressed if row["channel"] == "In App"]
	eq([row["state"] for row in in_app], ["Suppressed"], "in-app delivery suppressed")
	eq([row["last_error_code"] for row in in_app], ["USER_PREFERENCE_OFF"], "suppression reason recorded")
	truthy(
		all(row["state"] != "Pending" for row in suppressed),
		"no delivery left silently pending",
	)
	frappe.db.set_value("Notification Settings", settings_name, "enabled", 1)
	frappe.db.commit()
	frappe.clear_cache()
	truthy(
		frappe.db.count("Notification Log", {"for_user": APPROVER_ONE, "document_type": "Material Request", "document_name": ["in", OWNED["Material Request"]]}) > 0,
		"notification log written",
	)


def c_idempotency():
	name = new_mr("idempotent")
	operation = f"{TAG}-{STAMP}-request"
	token = tokens(name)
	first = request_it(name, token=token, operation_id=operation)
	second = request_it(name, token=token, operation_id=operation)
	eq(second["replayed"], True, "replayed")
	eq(second["event"], first["event"], "replay event")
	request = current(name)
	eq(request.status, "Pending", "replay leaves one cycle")
	eq(frappe.db.count(service.REQUEST_DOCTYPE, {"reference_name": name}), 1, "single cycle after replay")
	other = new_mr("idempotent-other")
	expect_error(
		"OPERATION_CONFLICT",
		lambda: request_it(other, token=tokens(other), operation_id=operation),
	)


def c_audit_immutable():
	request = frappe.get_all(service.REQUEST_DOCTYPE, fields=["name"], limit=1)[0].name
	entry = frappe.get_all(service.LOG_DOCTYPE, filters={"request": request}, fields=["name"], limit=1)
	truthy(entry, "audit entry")
	doc = frappe.get_doc(service.LOG_DOCTYPE, entry[0].name)
	doc.reason = "tampered"
	try:
		doc.save()
	except frappe.PermissionError:
		frappe.db.rollback()
	else:
		raise AssertionError("approval log edit was accepted")
	doc = frappe.get_doc(service.LOG_DOCTYPE, entry[0].name)
	try:
		doc.delete()
	except frappe.PermissionError:
		frappe.db.rollback()
	else:
		raise AssertionError("approval log delete was accepted")
	row = frappe.get_all(service.LOG_DOCTYPE, filters={"request": request}, fields=["name", "event_type"], limit=1)[0]
	eq(frappe.db.get_value(service.LOG_DOCTYPE, row.name, "event_type"), row.event_type, "audit row intact")


def c_api_contract():
	if not getattr(frappe.local, "session", None):
		frappe.local.session = frappe._dict()
	frappe.local.session.data = frappe._dict({"user_type": "System User"})
	name = new_mr("api")
	frappe.set_user(REQUESTER)
	result = api.request_approval("Material Request", name)
	frappe.db.commit()
	eq(result["status"], "Pending", "api request")
	frappe.set_user("Administrator")
	api.set_approvers("Material Request", name, json.dumps(roster(APPROVER_ONE)), reason="API assign", **tokens(name))
	frappe.db.commit()
	eq(current(name).status, "Pending", "api assign")
	token = tokens(name)
	frappe.set_user(APPROVER_ONE)
	api.approve("Material Request", name, **token)
	frappe.db.commit()
	eq(current(name).status, "Approved", "api approve")
	frappe.set_user("Administrator")
	submit(name)
	eq(current(name).closed_reason, "Submitted", "api flow submitted")


def c_reusability():
	"""The gate is doctype-agnostic; prove it on a second governed DocType."""
	name = new_po("reuse")
	eq(
		frappe.db.get_value("Purchase Order", name, "approval_status"),
		"Pending Approval",
		"second doctype projection",
	)
	expect_error("APPROVAL_REQUIRED", lambda: submit_doc("Purchase Order", name))

	frappe.set_user(REQUESTER)
	try:
		service.request_approval("Purchase Order", name, **po_tokens(name))
		frappe.db.commit()
	finally:
		frappe.set_user("Administrator")
	request = service.get_current_request("Purchase Order", name)
	eq(request.status, "Pending", "second doctype request")
	eq(len(request.approvers), 0, "second doctype unassigned")
	service.set_approvers("Purchase Order", name, roster(APPROVER_ONE), **po_tokens(name))
	frappe.db.commit()
	eq(service.get_current_request("Purchase Order", name).status, "Pending", "second doctype assigned")
	frappe.set_user(APPROVER_ONE)
	try:
		service.approve("Purchase Order", name, remarks="Reuse check", **po_tokens(name))
		frappe.db.commit()
	finally:
		frappe.set_user("Administrator")
	request = service.get_current_request("Purchase Order", name)
	eq(request.status, "Approved", "second doctype approved")
	submit_doc("Purchase Order", name)
	eq(frappe.db.get_value("Purchase Order", name, "docstatus"), 1, "second doctype submitted")
	eq(
		frappe.db.get_value("Purchase Order", name, "approval_status"),
		"Approved",
		"second doctype projection approved",
	)
	request = service.get_current_request("Purchase Order", name)
	eq(request.closed_reason, "Submitted", "second doctype sealed")
	truthy("Submit" in log_types(request.name), "second doctype submit audited")


def run():
	site = frappe.local.site
	if site != "base-erp.localhost" or os.environ.get("APPROVALS_TEST_SITE") != site:
		raise RuntimeError("Approval verification requires explicit APPROVALS_TEST_SITE=base-erp.localhost")
	try:
		setup()
		for name, fn in [
		("C1 schema and hooks", c_schema),
		("C2 unassigned request + fail-closed submit", c_unassigned_request),
		("C2 assignment rules", c_assignment_rules),
		("C2 sequential decisions and close", c_sequential_decisions),
		("C2 forged projection rejected", c_forged_projection),
		("C2 rejection and same-rejector withdrawal", c_rejection_and_withdraw),
		("C2 requester withdrawal and re-request", c_withdraw_request_and_rerequest),
		("C2 reset on edit", c_reset_on_edit),
		("C2 parallel mode", c_parallel_mode),
		("C2 manager override", c_force_approve),
		("C2 content divergence", c_content_divergence),
		("C4 access control", c_access_control),
		("C5 notifications", c_notifications),
		("C2 idempotent operations", c_idempotency),
		("C2 audit immutability", c_audit_immutable),
		("C4 API contract", c_api_contract),
		("C3 second governed doctype", c_reusability),
		]:
			check(name, fn)
	finally:
		cleanup()
	passed = sum(1 for row in RESULTS if row[1] == "PASS")
	print("VERIFY_SUMMARY", passed, "/", len(RESULTS))
	for name, status, error in RESULTS:
		if status != "PASS":
			print("VERIFY_FAILED", name, "|", error)
	print("VERIFY_RESULT", "PASS" if passed == len(RESULTS) else "FAIL")


class Ctx:
	unassigned = {}


run()
