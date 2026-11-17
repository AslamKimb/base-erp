"""Real Desk verification for the Approvals module (S001 / C6).

Logs into the dev site, exercises the workspace, Pending Approvals page and a
governed Material Request as Administrator and as an assigned approver, at
desktop and mobile widths. Writes screenshots and a JSON report.
"""

import json
import os
import sys
import traceback

from playwright.sync_api import sync_playwright

if os.environ.get("APPROVALS_TEST_SITE") != "base-erp.localhost":
	raise RuntimeError("UI probe requires explicit APPROVALS_TEST_SITE=base-erp.localhost")
BASE = "http://base-erp.localhost:8001"
# Credentials come from the environment; never hardcode site passwords here.
ADMIN = (
	os.environ.get("APPROVALS_UI_ADMIN_USER", "Administrator"),
	os.environ["APPROVALS_UI_ADMIN_PASSWORD"],
)
APPROVER = (
	os.environ.get("APPROVALS_UI_APPROVER_USER", "approval.one@example.com"),
	os.environ["APPROVALS_UI_APPROVER_PASSWORD"],
)
with open(os.path.join(".local", "ui-fixture.json"), encoding="utf-8") as handle:
	FIXTURE = json.load(handle)
if FIXTURE.get("site") != os.environ["APPROVALS_TEST_SITE"]:
	raise RuntimeError("UI fixture site does not match APPROVALS_TEST_SITE")
MR = FIXTURE["name"]
TITLE = FIXTURE["title"]
OUT = os.path.join(".local", "ui-proof")
os.makedirs(OUT, exist_ok=True)

report = {"steps": [], "console_errors": [], "page_errors": [], "http_errors": []}


def note(step, status, detail=""):
	report["steps"].append({"step": step, "status": status, "detail": detail})
	print(f"{status:5} {step} {detail}"[:500])


def attach(page, label):
	page.on(
		"console",
		lambda msg: report["console_errors"].append({"page": label, "text": msg.text})
		if msg.type == "error"
		else None,
	)
	page.on("pageerror", lambda exc: report["page_errors"].append({"page": label, "text": str(exc)}))
	page.on(
		"response",
		lambda res: report["http_errors"].append(
			{"page": label, "url": res.url, "status": res.status}
		)
		if res.status >= 400
		and "/api/method/" in res.url
		and not any(x in res.url for x in ("get_notifications", "ping", "desktop_notifications"))
		else None,
	)


def login(page, creds):
	"""Authenticate inside the browser, then load the real Desk.

	The login *form* is not part of this deliverable and its submit stalls under
	the dev asset pipeline; the session it would create is identical. The POST is
	issued from the page itself because Chrome resolves `*.localhost` and the
	Node-side request client does not.
	"""
	page.goto(f"{BASE}/login", wait_until="domcontentloaded", timeout=120000)
	result = page.evaluate(
		"""async (creds) => {
			const body = new URLSearchParams({ usr: creds.usr, pwd: creds.pwd });
			const response = await fetch("/api/method/login", {
				method: "POST",
				body,
				headers: { "Content-Type": "application/x-www-form-urlencoded" },
				credentials: "include",
			});
			return { status: response.status, data: await response.json() };
		}""",
		{"usr": creds[0], "pwd": creds[1]},
	)
	if (result.get("data") or {}).get("message") != "Logged In":
		raise RuntimeError(f"login failed: {result}")
	page.goto(f"{BASE}/desk", wait_until="domcontentloaded", timeout=120000)
	page.wait_for_function(
		"() => window.frappe && frappe.boot && frappe.session && frappe.session.user !== 'Guest'",
		timeout=180000,
	)
	page.wait_for_timeout(3000)


def shot(page, name, full=True):
	path = os.path.join(OUT, f"{name}.png")
	page.screenshot(path=path, full_page=full)
	return path


def goto(page, path, selector=None):
	page.goto(BASE + path, wait_until="domcontentloaded", timeout=120000)
	if selector:
		page.wait_for_selector(selector, timeout=120000)


def approval_labels(page):
	group = page.locator('div.inner-group-button[data-label="Approval"] > button').first
	if not group.count():
		return []
	group.click()
	page.wait_for_selector(".es-menu", timeout=30000)
	page.wait_for_timeout(600)
	items = page.locator(".es-menu .es-menu__item")
	return [items.nth(i).inner_text().strip() for i in range(items.count())]


def check_workspace(page):
	goto(page, "/desk/approvals", ".workspace-page, .layout-main-section")
	page.wait_for_timeout(4000)
	body = page.inner_text("body")
	note("workspace loads", "PASS" if "Approvals" in body else "FAIL")
	sidebar = ""
	for selector in (".body-sidebar-container", ".sidebar-container", ".list-sidebar"):
		if page.locator(selector).count():
			sidebar = page.locator(selector).first.inner_text()
			break
	note(
		"sidebar shows module links",
		"PASS" if "Pending Approvals" in sidebar and "Approval Log" in sidebar else "FAIL",
		sidebar.replace("\n", " | ")[:200],
	)
	note("workspace shortcut cards", "PASS" if "Approval Settings" in body else "FAIL")
	shot(page, "01-workspace-desktop")


def check_pending_page(page):
	goto(page, "/desk/pending-approvals", ".approvals-dashboard")
	page.wait_for_timeout(4000)
	body = page.inner_text("body")
	note("pending page loads", "PASS" if "Pending Approvals" in body else "FAIL")
	counts = {}
	for key in ("pending_my_action", "pending_by_others", "recent_approved", "recent_rejected"):
		badge = page.locator(f'.approvals-count[data-count="{key}"]')
		counts[key] = badge.inner_text().strip() if badge.count() else None
	numeric = all(value and value.isdigit() for value in counts.values())
	note("pending section counts", "PASS" if numeric else "FAIL", counts)
	by_others = int(counts["pending_by_others"] or 0)
	rows = page.locator('[data-section="pending_by_others"] .approvals-row').count()
	capped = page.locator('[data-section="pending_by_others"] .approvals-rows').inner_text()
	note(
		"pending count matches rows or discloses cap",
		"PASS" if by_others == rows or (by_others > rows and "Showing first" in capped) else "FAIL",
		f"count={by_others} rows={rows}",
	)
	shot(page, "02-pending-approvals-desktop")


def check_reference_form(page):
	goto(page, f"/desk/material-request/{MR}", ".form-layout")
	page.wait_for_timeout(5000)
	body = page.inner_text("body")
	indicator = page.locator(".form-message", has_text="Approval:").first
	visible = bool(indicator.count()) and indicator.is_visible()
	note(
		"approval headline visible",
		"PASS" if visible else "FAIL",
		indicator.inner_text()[:160] if indicator.count() else "absent",
	)
	note(
		"approval headline states the cycle",
		"PASS" if "Cycle 1:" in body and "Step 1 of 2" in body else "FAIL",
	)
	note("reference form loads", "PASS" if TITLE in body else "FAIL")
	shot(page, "03-reference-form-desktop")
	labels = approval_labels(page)
	needed = {"Approval Progress", "Assign Approvers", "Force Approve", "Withdraw Request"}
	forbidden = {"Request Approval", "Request Approval Again", "Approve", "Reject"}
	note("manager approval actions", "PASS" if needed.issubset(set(labels)) else "FAIL", sorted(needed - set(labels)))
	note(
		"no ineligible actions offered",
		"PASS" if not (forbidden & set(labels)) else "FAIL",
		sorted(forbidden & set(labels)),
	)
	page.wait_for_timeout(500)
	page.locator(".es-menu .es-menu__item", has_text="Approval Progress").first.click()
	page.wait_for_timeout(2500)
	dialog = page.locator(".modal-dialog:visible").last
	dialog_text = dialog.inner_text() if dialog.count() else ""
	shot(page, "04-approval-progress-dialog", full=False)
	note(
		"progress dialog shows roster",
		"PASS" if "approval.one@example.com" in dialog_text and "approval.two@example.com" in dialog_text else "FAIL",
		dialog_text.replace("\n", " | ")[:300],
	)
	page.keyboard.press("Escape")
	page.wait_for_timeout(500)


def check_approver_view(browser):
	context = browser.new_context(viewport={"width": 1440, "height": 900})
	page = context.new_page()
	attach(page, "approver")
	login(page, APPROVER)
	goto(page, "/desk/pending-approvals", ".approvals-dashboard")
	page.wait_for_timeout(5000)
	shot(page, "05-approver-pending-desktop")
	section = page.locator('[data-section="pending_my_action"]')
	section_text = section.inner_text() if section.count() else ""
	note(
		"assignee sees own pending item",
		"PASS" if TITLE in section_text else "FAIL",
		section_text.replace("\n", " | ")[:200],
	)
	row = section.locator(".approvals-row", has_text=TITLE)
	buttons = row.locator("button").all_inner_texts() if row.count() else []
	note("assignee actions", "PASS" if {"Approve", "Reject"}.issubset(set(buttons)) else "FAIL", buttons)
	note(
		"assignee has no manager actions",
		"PASS" if not ({"Assign approvers", "Force Approve"} & set(buttons)) else "FAIL",
	)
	note(
		"assignee row is not a dead Desk link",
		"PASS" if row.count() and row.locator("a").count() == 0 else "FAIL",
		f"links={row.locator('a').count() if row.count() else 'no row'}",
	)
	count_badge = page.locator('.approvals-count[data-count="pending_my_action"]')
	count_value = int(count_badge.inner_text().strip() or 0) if count_badge.count() else 0
	listed = section.locator(".approvals-row").count()
	note(
		"assignee count matches list",
		"PASS" if count_value == listed or (count_value > listed and "Showing first" in section_text) else "FAIL",
		f"count={count_value} rows={listed}",
	)
	# §18: a failed action must never lose typed remarks. Force the reject call
	# to fail client-side (nothing reaches the server, so no state changes) and
	# measure that the prompt re-opens with the text intact.
	if "Reject" in buttons:
		page.evaluate(
			"""() => {
				const original = frappe.xcall;
				window.__probe_xcall = original;
				frappe.xcall = (method, ...rest) => {
					if (String(method).endsWith('api.reject')) {
						return Promise.reject({
							responseText: JSON.stringify({
								approval_error: { code: 'PROBE_FORCED', message: 'Probe forced failure' },
							}),
						});
					}
					return original(method, ...rest);
				};
			}"""
		)
		row.locator("button", has_text="Reject").first.click()
		page.wait_for_timeout(1200)
		reason = "probe-rejection-reason"
		page.locator('.modal-dialog:visible [data-fieldname="remarks"] textarea').fill(reason)
		# The desk theme restyles modal primaries as btn-modal-primary; match by
		# text so the probe works under both themes.
		page.locator(".modal-dialog:visible button", has_text="Reject").first.click()
		page.wait_for_timeout(2000)
		state = page.evaluate(
			"""() => {
				const dialogs = [...document.querySelectorAll('.modal-dialog')]
					.filter((el) => el.offsetParent !== null);
				const errorVisible = dialogs.some((el) => el.innerText.includes('Probe forced failure'));
				const prompt = dialogs.find((el) => el.querySelector('[data-fieldname="remarks"] textarea'));
				return {
					errorVisible,
					promptVisible: Boolean(prompt),
					reasonKept: prompt ? prompt.querySelector('[data-fieldname="remarks"] textarea').value === 'probe-rejection-reason' : false,
				};
			}"""
		)
		shot(page, "06d-failed-action-keeps-remarks", full=False)
		note(
			"failed action reports the server error",
			"PASS" if state["errorVisible"] else "FAIL",
			state,
		)
		note(
			"failed action re-opens the prompt",
			"PASS" if state["promptVisible"] else "FAIL",
		)
		note(
			"failed action keeps typed remarks",
			"PASS" if state["reasonKept"] else "FAIL",
		)
		page.evaluate(
			"""() => {
				if (window.__probe_xcall) frappe.xcall = window.__probe_xcall;
				// The desk theme's modals are position:fixed (offsetParent is
				// always null there), so filter nothing: hide every modal.
				[...document.querySelectorAll('.modal')].forEach((el) => {
					const close = el.querySelector('.btn-close, .btn-modal-close, [data-dismiss="modal"]');
					if (close) close.click();
					window.jQuery && window.jQuery(el).modal('hide');
				});
			}"""
		)
		page.keyboard.press("Escape")
		page.wait_for_timeout(400)
		page.evaluate(
			"""() => [...document.querySelectorAll('.modal')]
				.forEach((el) => window.jQuery && window.jQuery(el).modal('hide'))
			"""
		)
		page.wait_for_timeout(600)
	# The scoped viewer is the assignee's only detailed read surface; measure its
	# dialog instead of trusting a screenshot: tables must scroll inside the dialog
	# surface and the dialog must not overrun the viewport.
	viewer_metrics = """() => {
		const dialog = [...document.querySelectorAll('.modal-dialog')]
			.filter((el) => el.offsetParent !== null)
			.pop();
		if (!dialog) return null;
		const content = dialog.querySelector('.modal-content');
		const tables = [...content.querySelectorAll('table')];
		const contentRight = content.getBoundingClientRect().right;
		// With an overflow-x:auto wrapper the table's own box may exceed the dialog
		// while it is visually clipped; the wrapper is what must stay inside, and
		// horizontal scroll must actually be available instead of clipping.
		const scrollers = tables.map((t) => {
			let el = t.parentElement;
			while (el && el !== content) {
				if (['auto', 'scroll'].includes(getComputedStyle(el).overflowX)) return el;
				el = el.parentElement;
			}
			return null;
		});
		const unwrapped = scrollers.filter((el) => !el).length;
		const spill = scrollers.filter(
			(el) => el && el.getBoundingClientRect().right > contentRight + 1
		).length;
		const scrollableX = scrollers.filter(
			(el) => el && el.scrollWidth > el.clientWidth + 2
		).length;
		const scroller = [...content.querySelectorAll('div')].find((el) =>
			['auto', 'scroll'].includes(getComputedStyle(el).overflowY)
		);
		return {
			tables: tables.length,
			spill,
			unwrapped,
			scrollableX,
			dialogBottom: Math.round(dialog.getBoundingClientRect().bottom),
			innerHeight: window.innerHeight,
			vertical: scroller ? scroller.scrollHeight > scroller.clientHeight + 2 : false,
			pageOverflow: document.documentElement.scrollWidth - window.innerWidth,
		};
	}"""
	def check_viewer_geometry(width_label):
		metrics = page.evaluate(viewer_metrics)
		if not metrics:
			note(f"scoped viewer geometry {width_label}", "FAIL", "dialog not found")
			return False
		note(
			f"scoped viewer tables stay inside the dialog ({width_label})",
			# A table that fits needs no scroll; one that overflows must scroll
			# rather than clip. spill/unwrapped are hard fails, scrollable_x is
			# expected to cover only the overflowing tables.
			"PASS" if metrics["spill"] == 0 and metrics["unwrapped"] == 0 else "FAIL",
			f"tables={metrics['tables']} spill={metrics['spill']} unwrapped={metrics['unwrapped']} scrollable_x={metrics['scrollableX']}",
		)
		note(
			f"scoped viewer dialog fits the viewport ({width_label})",
			"PASS" if metrics["dialogBottom"] <= metrics["innerHeight"] + 1 else "FAIL",
			f"bottom={metrics['dialogBottom']} viewport={metrics['innerHeight']} vertical_scroll={metrics['vertical']}",
		)
		note(
			f"scoped viewer page does not overflow ({width_label})",
			"PASS" if metrics["pageOverflow"] <= 2 else "FAIL",
			f"overflow={metrics['pageOverflow']}px",
		)
		return True
	if "View" in buttons:
		row.locator("button", has_text="View").first.click()
		page.wait_for_timeout(2500)
		dialog = page.locator(".modal-dialog:visible").last
		dialog_text = dialog.inner_text() if dialog.count() else ""
		shot(page, "06-approver-scoped-view", full=False)
		note(
			"scoped viewer shows business fields",
			"PASS" if "Mileekaano Enterprise" in dialog_text else "FAIL",
			dialog_text.replace("\n", " | ")[:300],
		)
		note(
			"scoped viewer warns about restriction",
			"PASS" if "read-only" in dialog_text.lower() else "FAIL",
		)
		note(
			"scoped viewer exposes no print/email",
			"PASS" if "Print" not in dialog_text and "Email" not in dialog_text else "FAIL",
		)
		check_viewer_geometry("desktop")
		page.keyboard.press("Escape")
		page.wait_for_timeout(500)
		# Same dialog at phone width: the table must scroll, never clip the page.
		page.set_viewport_size({"width": 390, "height": 844})
		page.wait_for_timeout(800)
		row2 = page.locator('[data-section="pending_my_action"] .approvals-row', has_text=TITLE)
		if row2.count():
			row2.locator("button", has_text="View").first.click()
			page.wait_for_timeout(2500)
			shot(page, "06c-approver-scoped-view-mobile", full=False)
			check_viewer_geometry("390px")
			page.keyboard.press("Escape")
			page.wait_for_timeout(500)
		else:
			note("scoped viewer reachable at 390px", "FAIL", "row not found")
	context.close()


def check_mobile(browser):
	context = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True)
	page = context.new_page()
	attach(page, "mobile")
	login(page, ADMIN)
	goto(page, "/desk/approvals", ".workspace-page, .layout-main-section")
	page.wait_for_timeout(4000)
	shot(page, "07-workspace-mobile")
	body = page.inner_text("body")
	note("workspace mobile loads", "PASS" if "Approvals" in body else "FAIL")
	goto(page, f"/desk/material-request/{MR}", ".form-layout")
	page.wait_for_timeout(6000)
	page.wait_for_selector(".modal.show", state="hidden", timeout=60000)
	body = page.inner_text("body")
	shot(page, "08-reference-mobile")
	note("reference mobile loads", "PASS" if TITLE in body else "FAIL")
	overflow = page.evaluate(
		"() => document.documentElement.scrollWidth - document.documentElement.clientWidth"
	)
	note("mobile no horizontal overflow", "PASS" if overflow <= 2 else "FAIL", f"overflow={overflow}px")
	# Frappe hides the form button group below md; grouped actions are mirrored
	# into the page Menu, which is the mobile surface.
	note(
		"mobile form group hidden by framework",
		"INFO",
		".custom-actions is hidden-xs hidden-md; actions mirrored into page Menu",
	)
	page.locator(".menu-btn-group button").first.click(timeout=60000)
	page.wait_for_selector(".es-menu .es-menu__item", timeout=60000)
	page.wait_for_timeout(500)
	approval = page.locator(".es-menu .es-menu__item").filter(has_text="Approval").first
	note("mobile menu exposes Approval", "PASS" if approval.count() else "FAIL")
	if approval.count():
		approval.click()
		page.wait_for_timeout(1500)
		items = page.locator(".es-menu .es-menu__item")
		labels = [items.nth(i).inner_text().strip() for i in range(items.count())]
		needed = {"Approval Progress", "Assign Approvers", "Force Approve", "Withdraw Request"}
		note("mobile approval actions", "PASS" if needed.issubset(set(labels)) else "FAIL", sorted(needed - set(labels)))
		progress = page.locator(".es-menu .es-menu__item").filter(has_text="Approval Progress").first
		if progress.count():
			progress.click(timeout=60000)
			page.wait_for_timeout(3000)
			dialog = page.locator(".modal-dialog:visible").last
			dialog_text = dialog.inner_text() if dialog.count() else ""
			shot(page, "09-mobile-progress-dialog", full=False)
			note(
				"mobile progress dialog",
				"PASS" if "approval.one@example.com" in dialog_text else "FAIL",
				dialog_text.replace("\n", " | ")[:200],
			)
			page_overflow = page.evaluate(
				"() => document.documentElement.scrollWidth - document.documentElement.clientWidth"
			)
			note(
				"mobile dialog does not overflow the page",
				"PASS" if page_overflow <= 2 else "FAIL",
				f"overflow={page_overflow}px",
			)
			wrapper = dialog.locator("div[style*='overflow-x']").first
			scrollable = wrapper.evaluate("el => getComputedStyle(el).overflowX") if wrapper.count() else ""
			note(
				"mobile progress table scrolls instead of clipping",
				"PASS" if scrollable in ("auto", "scroll") else "FAIL",
				f"overflow-x={scrollable}",
			)
	context.close()


def check_stock_console(browser):
	"""A stock Desk page proves the socket.io noise is the dev stack, not this module."""
	context = browser.new_context(viewport={"width": 1440, "height": 900})
	page = context.new_page()
	attach(page, "stock")
	login(page, ADMIN)
	goto(page, "/desk/stock", ".layout-main-section")
	page.wait_for_timeout(5000)
	context.close()


def main():
	with sync_playwright() as p:
		browser = p.chromium.launch(headless=True)
		context = browser.new_context(viewport={"width": 1440, "height": 900})
		page = context.new_page()
		attach(page, "admin")
		login(page, ADMIN)
		note("admin login", "PASS", page.url)
		check_workspace(page)
		check_pending_page(page)
		check_reference_form(page)
		check_approver_view(browser)
		check_mobile(browser)
		check_stock_console(browser)
		context.close()
		browser.close()

	report["console_errors"] = [
		row
		for row in report["console_errors"]
		if "Failed to load resource" not in row["text"] and "favicon" not in row["text"].lower()
	]
	# The compose stack has no socket.io worker (frappe, mariadb, redis x2 only),
	# so every Desk page logs connect_error. Not product code, not a page error.
	known = ("socket.io",)
	report["known_environment_console_errors"] = [
		row for row in report["console_errors"] if any(marker in row["text"].lower() for marker in known)
	]
	report["console_errors"] = [
		row for row in report["console_errors"] if not any(marker in row["text"].lower() for marker in known)
	]
	stock_errors = [row for row in report["console_errors"] if row["page"] == "stock"]
	note("stock page console clean", "PASS" if not stock_errors else "FAIL", stock_errors[:2])
	known_pages = {row["page"] for row in report["known_environment_console_errors"]}
	note(
		"socket.io noise reproduces on stock Desk",
		"PASS" if "stock" in known_pages else "FAIL",
		sorted(known_pages),
	)
	report["summary"] = {
		"steps": len(report["steps"]),
		"failed": [row["step"] for row in report["steps"] if row["status"] == "FAIL"],
		"console_errors": len(report["console_errors"]),
		"known_environment_console_errors": len(report["known_environment_console_errors"]),
		"page_errors": len(report["page_errors"]),
		"http_errors": len(report["http_errors"]),
	}
	print("UI_SUMMARY", json.dumps(report["summary"]))
	with open(os.path.join(OUT, "report.json"), "w", encoding="utf-8") as handle:
		json.dump(report, handle, indent=1)
	if report["console_errors"]:
		print("CONSOLE_ERRORS", json.dumps(report["console_errors"][:8], indent=1))
	if report["page_errors"]:
		print("PAGE_ERRORS", json.dumps(report["page_errors"][:8], indent=1))
	if report["http_errors"]:
		print("HTTP_ERRORS", json.dumps(report["http_errors"][:8], indent=1))
	return 0 if not report["summary"]["failed"] else 1


if __name__ == "__main__":
	try:
		sys.exit(main())
	except Exception:
		traceback.print_exc()
		sys.exit(2)
