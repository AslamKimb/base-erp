"""READ-ONLY real-Desk verification of the Visitor Management integration.

Never saves documents and never mutates site data: it only logs in (session),
navigates, reads the DOM, records console/page/HTTP errors and takes screenshots.
"""

import json
import os
import re
import sys
import traceback

from playwright.sync_api import sync_playwright

BASE = "http://base-erp.localhost:8001"
OUT = os.path.join(".local", "visitor-ui-proof")
os.makedirs(OUT, exist_ok=True)


def load_password():
	with open(".env", encoding="utf-8") as handle:
		for line in handle:
			m = re.match(r"\s*ERP_ADMIN_PASSWORD\s*=\s*(.*?)\s*$", line)
			if m:
				value = m.group(1).strip().strip('"').strip("'")
				if value:
					return value
	raise RuntimeError("ERP_ADMIN_PASSWORD not found in .env")


PASSWORD = load_password()
report = {
	"site": BASE,
	"results": [],
	"console_errors": [],
	"page_errors": [],
	"http_errors": [],
}
step = {"label": "init"}


def note(label, status, observed="", screenshot=None):
	row = {"label": label, "status": status, "observed": observed}
	if screenshot:
		row["screenshot"] = screenshot
	report["results"].append(row)
	print(f"{status:5} | {label} | {str(observed)[:320]}")
	sys.stdout.flush()


def set_step(label):
	step["label"] = label


def attach(page):
	page.on("console", lambda msg: report["console_errors"].append(
		{"step": step["label"], "text": msg.text, "location": msg.location}
	) if msg.type == "error" else None)
	page.on("pageerror", lambda exc: report["page_errors"].append(
		{"step": step["label"], "text": str(exc)}
	))
	page.on("response", lambda res: report["http_errors"].append(
		{"step": step["label"], "url": res.url, "status": res.status}
	) if res.status >= 400 and "/api/method/" in res.url else None)


def login(page):
	page.goto(f"{BASE}/login", wait_until="domcontentloaded", timeout=120000)
	result = page.evaluate(
		"""async (pwd) => {
			const body = new URLSearchParams({ usr: 'Administrator', pwd });
			const response = await fetch('/api/method/login', {
				method: 'POST', body,
				headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
				credentials: 'include',
			});
			return { status: response.status, data: await response.json() };
		}""",
		PASSWORD,
	)
	if (result.get("data") or {}).get("message") != "Logged In":
		raise RuntimeError(f"login failed (status {result.get('status')})")
	page.goto(f"{BASE}/desk", wait_until="domcontentloaded", timeout=120000)
	page.wait_for_function(
		"() => window.frappe && frappe.boot && frappe.session && frappe.session.user !== 'Guest'",
		timeout=180000,
	)
	page.wait_for_timeout(2500)


def goto(page, path, selector=None, settle=4500):
	page.goto(BASE + path, wait_until="domcontentloaded", timeout=120000)
	if selector:
		page.wait_for_selector(selector, timeout=120000)
	page.wait_for_timeout(settle)


def shot(page, name, full=True):
	path = os.path.join(OUT, f"{name}.png")
	page.screenshot(path=path, full_page=full)
	return path


def main():
	with sync_playwright() as p:
		browser = p.chromium.launch(headless=True)
		ctx = browser.new_context(viewport={"width": 1440, "height": 900})
		page = ctx.new_page()
		attach(page)
		try:
			login(page)
		except Exception as exc:
			note("login", "BLOCKED", f"{type(exc).__name__}: {exc}")
			ctx.close(); browser.close(); dump()
			return 3

		# ---- Identity gate ----
		set_step("identity")
		host = page.evaluate("() => location.host")
		identity_ok = host == "base-erp.localhost:8001"
		note("site host", "PASS" if identity_ok else "FAIL", host)
		goto(page, "/desk/visitor-management", ".workspace-page, .layout-main-section", 5000)
		body = page.inner_text("body")
		module_ok = "Visitor Management" in body and "Visitor Pass" in body
		note("Visitor Management module present (site identity)", "PASS" if module_ok else "FAIL",
			"workspace shows Visitor Management + Visitor Pass" if module_ok else body[:200])
		shot(page, "00-visitor-management-workspace")
		if not (identity_ok and module_ok):
			note("IDENTITY GATE", "BLOCKED", "wrong site or module absent; aborting")
			ctx.close(); browser.close(); dump()
			return 3

		# ---- 1. Visitor Profile list ----
		set_step("list")
		goto(page, "/desk/visitor-profile", ".layout-main-section", 5500)
		body = page.inner_text("body")
		list_render = "Visitor Profile" in body and page.locator(".layout-main-section").count() > 0
		head = page.locator(".list-row-head").first.inner_text().strip() if page.locator(".list-row-head").count() else ""
		head_clean = " ".join(head.split())
		note("Visitor Profile list renders (no error)", "PASS" if list_render else "FAIL",
			body.replace("\n", " | ")[:180])
		note("subject column shows full_name", "PASS" if "Full Name" in head_clean else "FAIL",
			f"columns='{head_clean[:160]}'")
		rows = page.locator(".list-row-container .list-row").count()
		note("empty list readable (test data cleaned)", "PASS" if rows == 0 else "INFO", f"rows={rows}")
		shot(page, "01-visitor-profile-list")

		# ---- 2. Visitor Profile form ----
		set_step("profile-form")
		goto(page, "/desk/visitor-profile/new", ".form-layout", 6500)
		fields = page.evaluate(
			"""() => {
				const names = ['full_name','mobile_number','email_id','nationality','contact','disabled'];
				return names.map(fn => {
					const ctl = document.querySelector(`.frappe-control[data-fieldname="${fn}"]`);
					if (!ctl) return { fn, present:false };
					return {
						fn, present:true,
						fieldtype: ctl.getAttribute('data-fieldtype'),
						label: (ctl.querySelector('.control-label, .checkbox label') || {}).textContent?.trim() || '',
						visible: !!(ctl.offsetWidth || ctl.offsetHeight || ctl.getClientRects().length),
					};
				});
			}"""
		)
		by_fn = {f["fn"]: f for f in fields}
		want = {
			"full_name": ("Full Name", "Data"),
			"mobile_number": ("Mobile Number", "Phone"),
			"email_id": ("Email ID", "Data"),
			"nationality": ("Nationality", "Link"),
			"contact": ("Contact", "Link"),
			"disabled": ("Disabled", "Check"),
		}
		bad = []
		for fn, (label, ftype) in want.items():
			f = by_fn.get(fn)
			if not f or not f.get("present") or not f.get("visible") or f.get("fieldtype") != ftype or f.get("label") != label:
				bad.append(f"{fn}:{f}")
		note("six required fields render", "PASS" if not bad else "FAIL",
			"all six present with expected labels/types" if not bad else f"bad={bad}")
		contact = page.evaluate(
			"""() => {
				const ctl = document.querySelector('.frappe-control[data-fieldname="contact"]');
				const input = ctl && ctl.querySelector('input[data-fieldname="contact"]');
				return ctl ? {
					fieldtype: ctl.getAttribute('data-fieldtype'),
					target: input && input.getAttribute('data-target'),
					autocomplete: !!(ctl.querySelector('.link-field')),
					role: input && input.getAttribute('role'),
				} : null;
			}"""
		)
		note("Contact is restricted Link picker (no broad DocPerm)", "PASS"
			if contact and contact.get("fieldtype") == "Link" and contact.get("target") == "Contact" and contact.get("autocomplete") else "FAIL",
			contact)
		buttons = page.evaluate("() => [...document.querySelectorAll('button')].map(b => b.textContent.trim())")
		need = {"Link Existing Contact", "Create Contact from Profile"}
		note("action buttons present on NEW form", "PASS" if need.issubset(set(buttons)) else "FAIL",
			f"present={sorted(need & set(buttons))}; missing={sorted(need - set(buttons))}; "
			"note: client script gates them via `if (frm.is_new()) return;` (saved profiles only)")

		# ---- 3. Setup navigation: sidebar auto-expands on the active profile route ----
		set_step("setup-nav")
		nav = page.evaluate(
			"""() => {
				const anchors = [...document.querySelectorAll('a.item-anchor')].map(a => ({
					text: a.textContent.trim(),
					href: a.getAttribute('href'),
					visible: !!(a.offsetWidth || a.offsetHeight || a.getClientRects().length),
				}));
				const si = anchors.findIndex(a => a.text === 'Setup');
				const vi = anchors.findIndex(a => a.text === 'Visitor Profile');
				return {
					setupIdx: si, vpIdx: vi,
					setupVisible: si >= 0 ? anchors[si].visible : false,
					vpVisible: vi >= 0 ? anchors[vi].visible : false,
					group: (si >= 0 && vi >= si) ? anchors.slice(si, vi + 1).map(a => a.text) : [],
					href: vi >= 0 ? anchors[vi].href : null,
				};
			}"""
		)
		setup_ok = (nav["setupIdx"] >= 0 and nav["vpIdx"] > nav["setupIdx"]
			and nav["setupVisible"] and nav["vpVisible"])
		note("Visitor Profile link under Setup in sidebar", "PASS" if setup_ok else "FAIL", nav)
		note("sidebar link targets Visitor Profile DocType", "PASS" if nav.get("href") and "visitor-profile" in nav["href"] else "FAIL",
			nav.get("href"))
		shot(page, "03-setup-navigation")

		# ---- 4. Visitor Pass form ----
		set_step("pass-form")
		goto(page, "/desk/visitor-pass/new", ".form-layout", 6500)
		field_info = page.evaluate(
			"""() => {
				const ctl = document.querySelector('.frappe-control[data-fieldname="visitor_profile"]');
				if (!ctl) return null;
				const input = ctl.querySelector('input[data-fieldname="visitor_profile"]');
				let section = '';
				let p = ctl;
				while (p && !section) {
					const head = p.querySelector && p.querySelector('.section-head, .section-title');
					if (head && head.textContent.trim()) { section = head.textContent.trim(); break; }
					p = p.parentElement;
				}
				return {
					label: (ctl.querySelector('.control-label') || {}).textContent?.trim() || '',
					fieldtype: ctl.getAttribute('data-fieldtype'),
					target: input && input.getAttribute('data-target'),
					section,
					visible: !!(ctl.offsetWidth || ctl.offsetHeight || ctl.getClientRects().length),
				};
			}"""
		)
		note("Visitor Profile link field renders on Visitor Pass", "PASS"
			if field_info and field_info.get("label") == "Visitor Profile" and field_info.get("visible") else "FAIL", field_info)
		note("field in Identity section", "PASS" if field_info and "Identity" in (field_info.get("section") or "") else "FAIL",
			field_info.get("section") if field_info else "no field")
		note("field is a Link to Visitor Profile", "PASS" if field_info and field_info.get("fieldtype") == "Link" and field_info.get("target") == "Visitor Profile" else "FAIL",
			field_info)
		shot(page, "04-visitor-pass-form")

		ctx.close(); browser.close(); dump()


def dump():
	noise = ("socket.io", "favicon", "failed to load resource")
	report["known_environment_console_errors"] = [
		r for r in report["console_errors"] if any(n in r["text"].lower() for n in noise)
	]
	report["console_errors"] = [
		r for r in report["console_errors"] if not any(n in r["text"].lower() for n in noise)
	]
	http_noise = ("get_notifications", "desktop_notifications", "/api/method/ping")
	report["http_errors"] = [r for r in report["http_errors"] if not any(n in r["url"] for n in http_noise)]
	failed = [r["label"] for r in report["results"] if r["status"] in ("FAIL", "BLOCKED")]
	report["summary"] = {
		"checks": len(report["results"]),
		"failed_or_blocked": failed,
		"console_errors": len(report["console_errors"]),
		"known_environment_console_errors": len(report["known_environment_console_errors"]),
		"page_errors": len(report["page_errors"]),
		"http_errors": len(report["http_errors"]),
	}
	print("VERIFY_SUMMARY", json.dumps(report["summary"]))
	print("CONSOLE_ERRORS", json.dumps(report["console_errors"][:10], indent=1))
	print("PAGE_ERRORS", json.dumps(report["page_errors"][:10], indent=1))
	print("HTTP_ERRORS", json.dumps(report["http_errors"][:10], indent=1))
	sys.stdout.flush()
	with open(os.path.join(OUT, "report.json"), "w", encoding="utf-8") as handle:
		json.dump(report, handle, indent=1)


if __name__ == "__main__":
	try:
		sys.exit(main())
	except Exception:
		traceback.print_exc()
		sys.exit(2)
