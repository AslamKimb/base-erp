"""READ-ONLY check of a saved Visitor Profile's custom button area."""
import json, os, re, sys, traceback
from playwright.sync_api import sync_playwright

BASE = "http://base-erp.localhost:8001"
OUT = os.path.join(".local", "visitor-ui-proof")
os.makedirs(OUT, exist_ok=True)
NAME = "VPROF-2026-00001"

PWD = next(
	(m.group(1).strip().strip('"').strip("'"))
	for line in open(".env", encoding="utf-8")
	if (m := re.match(r"\s*ERP_ADMIN_PASSWORD\s*=\s*(.*?)\s*$", line))
)

report = {"console_errors": [], "page_errors": [], "http_errors": [], "checks": []}

def note(label, status, observed):
	row = {"label": label, "status": status, "observed": observed}
	report["checks"].append(row)
	print(f"{status:5} | {label} | {str(observed)[:300]}")
	sys.stdout.flush()

with sync_playwright() as p:
	browser = p.chromium.launch(headless=True)
	ctx = browser.new_context(viewport={"width": 1440, "height": 900})
	page = ctx.new_page()
	page.on("console", lambda m: report["console_errors"].append({"text": m.text, "loc": m.location})
		if m.type == "error" else None)
	page.on("pageerror", lambda e: report["page_errors"].append({"text": str(e)}))
	page.on("response", lambda r: report["http_errors"].append({"url": r.url, "status": r.status})
		if r.status >= 400 and "/api/method/" in r.url else None)

	page.goto(f"{BASE}/login", wait_until="domcontentloaded", timeout=120000)
	res = page.evaluate("""async (pwd) => {
		const body = new URLSearchParams({ usr: 'Administrator', pwd });
		const r = await fetch('/api/method/login', { method:'POST', body,
			headers:{'Content-Type':'application/x-www-form-urlencoded'}, credentials:'include' });
		return await r.json();
	}""", PWD)
	if res.get("message") != "Logged In":
		note("login", "BLOCKED", res)
		ctx.close(); browser.close(); sys.exit(3)

	page.goto(f"{BASE}/desk/visitor-profile/{NAME}", wait_until="domcontentloaded", timeout=120000)
	page.wait_for_function(
		"() => window.cur_frm && cur_frm.doc && cur_frm.doc.name === 'VPROF-2026-00001'",
		timeout=180000,
	)
	page.wait_for_timeout(9000)  # allow refresh() custom-button wiring

	data = page.evaluate("""() => {
		const frm = window.cur_frm;
		const btns = [...document.querySelectorAll('.custom-actions button, .custom-actions a, .page-actions button, .page-actions a')]
			.map(b => ({ text: (b.textContent||'').trim(), cls: b.className, visible: !!(b.offsetWidth||b.offsetHeight||b.getClientRects().length) }))
			.filter(b => b.text);
		return {
			docName: frm.doc.name,
			title: frm.doc.full_name,
			isNew: !!frm.is_new(),
			contact: frm.doc.contact || null,
			customButtons: Object.keys(frm.custom_buttons || {}),
			buttons: btns,
			pageHasCreate: document.body.innerText.includes('Create Contact from Profile'),
			pageHasLink: document.body.innerText.includes('Link Existing Contact'),
		};
	}""")
	note("saved profile opened", "PASS" if not data["isNew"] and data["docName"] == NAME else "FAIL",
		f"name={data['docName']} full_name={data['title']} is_new={data['isNew']} contact={data['contact']}")
	note("Create Contact from Profile button present", "PASS" if data["pageHasCreate"] and "Create Contact from Profile" in data["customButtons"] else "FAIL",
		f"custom_buttons={data['customButtons']}; matching_buttons={[b['text'] for b in data['buttons'] if 'Create Contact' in b['text'] or 'Link Existing' in b['text']]}")
	note("Link Existing Contact correctly absent (no contact linked)", "PASS" if not data["pageHasLink"] else "FAIL",
		f"contact={data['contact']}; pageHasLink={data['pageHasLink']}")

	path = os.path.join(OUT, "05-saved-visitor-profile-create-button.png")
	page.screenshot(path=path, full_page=True)
	note("screenshot saved", "PASS", path)

	ctx.close(); browser.close()

noise = ("socket.io", "favicon", "failed to load resource")
env_errs = [e for e in report["console_errors"] if any(n in e["text"].lower() for n in noise)]
real_errs = [e for e in report["console_errors"] if not any(n in e["text"].lower() for n in noise)]
http_noise = ("get_notifications", "desktop_notifications", "/api/method/ping")
real_http = [e for e in report["http_errors"] if not any(n in e["url"] for n in http_noise)]
note("console/page errors", "PASS" if not real_errs and not report["page_errors"] else "FAIL",
	f"console={len(real_errs)} page={len(report['page_errors'])} known_env={len(env_errs)}")
note("HTTP 4xx/5xx on /api/method/*", "PASS" if not real_http else "FAIL", real_http)

report["summary"] = {
	"failed": [c["label"] for c in report["checks"] if c["status"] in ("FAIL", "BLOCKED")],
	"console_errors": len(real_errs),
	"known_env_console_errors": len(env_errs),
	"page_errors": len(report["page_errors"]),
	"http_errors": len(real_http),
}
print("SAVED_CHECK_SUMMARY", json.dumps(report["summary"]))
sys.stdout.flush()
with open(os.path.join(OUT, "saved-profile-report.json"), "w", encoding="utf-8") as fh:
	json.dump(report, fh, indent=1)
sys.exit(0 if not report["summary"]["failed"] else 1)
