# Gauntlet Run Board: nl_school (Junior School) completion

## Summary
- Goal: fix the remaining confirmed defects between `education` (navariltd/education) and `nl_school` (navariltd/Junior-School), then prove them in TDD suites and on the live stack.
- Quality bar: every fix red-before/green-after; no new schema invented unless the live DB already has that field; full patch stack applies and reverses cleanly; live migrate + smoke test with a fresh backup first; independent critic PASS.
- Overall state: COMPLETE
- Current wave: none
- Required modules: 10 / 10 passed
- Active: none
- Blocked: none
- Whole-system gate: PASS (final browser retest: Subject Scheduling Tool 0 console errors, Days editor renders; dashboard chart clean; socket connected on 9001; spot-check forms clean)
- Last update: 2026-12-23

## Modules

| ID | Output | Depends on | Quality gate | Owner | Round | Status | Last verdict | Largest gap | Evidence | Next action |
|---|---|---|---|---|---:|---|---|---|---|---|
| R1 | Live runtime inspection report (read-only) | None | apps/commits, Patch Log, Custom Field and DB column inventory, role usage, scheduler state, Error Log, 403 reproduction | Inspector | 1 | PASSED | PASS | None | All 43 locked app commits match; only add_company_field in Patch Log; none of the assumed fields exist live; role desk_access=1 (1 user); 2 cron jobs never ran; 403 = missing Assessment Plan.status | Feed M4 |
| M2 | Guard patch for `apis/utils.py` + Student custom JSONs | None | TDD red then green; patch LF and sha-locked | Builder | 1 | PASSED | PASS (independent critic) | None | Red 5F/3P, green 8P; critic PASS; risk: shift clause omitted when field absent | Integrated |
| M3 | Guard patch for group JS, transfer, report card | None | TDD red then green; patch LF and sha-locked | Builder | 1 | PASSED | PASS (independent critic) | None | Red 13F/4P, green 17P; critic PASS | Integrated |
| M5 | Cleanup patch for dead hooks/links and labels | None | Static tests red then green; patch LF and sha-locked | Builder | 1 | PASSED | PASS (independent critic) | None | Red 6F, green 6P; critic PASS; residual Grade label noted | Integrated |
| M6 | Runtime fixes: chart company guard + `days_html` field | None | TDD red then green; fresh critic PASS | Builder | 2 | PASSED | PASS (critic round 2) | None | Round 1 FAIL (dict rows lacking school); fixed and re-critiqued PASS; patch sha `8f179f3e…` | Integrated |
| M4 | Payment entry residual, override registration, install/role | R1 | TDD red then green; role decision documented | Builder | 1 | PASSED | PASS (R1 evidence) | None | Live: role already desk_access=1; no payment/scholarship fields exist, so guards (not schema) are correct | Closed |
| V1 | Integrated patch stack + all suites + independent critic | M2, M3, M4, M5 | Every suite green; apply/reverse clean; independent critic PASS | Integrator | 1 | PASSED | PASS | None | 6-patch stack: 61 tests pass; reverse clean; 5 overlay shas match | Done |
| V2 | Live backup, migrate, smoke test | V1 | DB backup exists; migrate exit 0; ping/login 200; smoke checks pass | Verifier | 1 | PASSED | PASS | None | Backup 13:08; migrate exit 0; cards 0.0; PE hook OK; browser retest PASS; residuals: socket.io :9000, Academics User read on Assessment Plan, RQ backlog | Report |

## Event Log

| When | Module | Transition | Evidence or decision | Unlocked / next |
|---|---|---|---|---|
| 2026-12-23 | — | CREATED | Scope from the conflict investigation; live stack confirmed running | W1 |
| 2026-12-23 | R1, M2, M3, M5 | DISPATCHED | Wave 1 subagents spawned in isolated workspaces | Await returns |
| 2026-12-23 | R1 | PASSED | Live: all commits match lock; missing fields absent; role already desk-enabled; 403 root cause confirmed | M4 |
| 2026-12-23 | M2, M3, M5 | PASSED | Independent critics PASS after my own red/green re-runs | V1 |
| 2026-12-23 | M4 | PASSED | R1 evidence closes it: role OK, fields absent, guards correct | V1 |
| 2026-12-23 | V1 | FIX | Core critic FAIL: Custom Field names must be DocType-fieldname; merged core patch regenerated and tests seed real names | Re-critique |
| 2026-12-23 | V1 | FIX | Core critic round 2 FAIL: `Meta.get_fieldnames()` does not exist in Frappe v16; switched to `has_field()` and updated the test stub | Re-critique round 3 |
| 2026-12-23 | V1 | SCOPE | Live backup shows pre-existing optional `Student-school` / `Instructor-school` fields and no `*-company`; relax patch now handles both names and backfills `company` from `school` | Re-critique round 4 |
| 2026-12-23 | V1 | PASSED | Core critic round 4 PASS; sha `33bd57dd…`; all 55 tests green; reverse clean | V2 |
| 2026-12-23 | V2 | BUILDING | Sidebar guard OK; fresh backup 13:08 (DB + public + private files); 4 patches applied live; migrate failed once on `has_column` for a missing table, guarded and re-verified; migrate re-running | Await migrate |
| 2026-12-23 | V2 | VERIFY | Patches `relax_company_field` and `add_assessment_plan_status` logged 13:24; weekly jobs registered; ping/login 200; no Error Log since; first full migrate wrapper exited 1 with buffered output lost | Re-run migrate with full log |
| 2026-12-23 | V2 | FIX | Full-log migrate failed on `DocumentLockedError`: Module Profile fixture import while a queued action held a 3h document lock. Backlog sampled: 587 default + 8 long RQ scheduled jobs. Lock now expired; migrate retried | Await migrate |
| 2026-12-23 | V2 | PASSED | Migrate exit 0 (orphan doctypes phase ~2h on 9p mount, then search index queued). Runtime: both Assessment Plan cards return 0.0, status field permlevel 0, Payment Entry Pay hook returns cleanly. Gap: sample Academics User still has no read on Assessment Plan (permission config, not field) | Browser critic |
| 2026-12-23 | V2 | CRITIC | Whole-system browser critic PASS with 2 noted defects: dashboard chart 500 (`ar.company`), Subject Scheduling Tool JS (`days_html`); socket.io :9000 refused is pre-existing infra. Module M6 opened | Fix + recheck |
| 2026-12-23 | M6 | DISPATCHED | TDD builder for chart company guard + days_html field | Await |
| 2026-12-23 | M6 | PASSED | Round 1 critic FAIL (get_chart still read d.school); fixed with dict/object row accessor and added dict-row test. Round 2 critic PASS; 61 tests on full stack; patch sha `8f179f3e…` | Live apply |
| 2026-12-23 | V2 | VERIFY | Runtime patch applied live, doctype reloaded, cache cleared, restarted. Server checks: report executes, get_chart handles rows without school, days_html in meta | Browser retest |
| 2026-12-23 | V2 | PASSED | Browser retest PASS: dashboard chart 0 console errors/no 500; Subject Scheduling Tool 0 console errors, Days editor renders | Residual round |
| 2026-12-23 | M7, M8 | BUILDING | Residual round: schema fields patch (red 4F, green 4P) and code-nits patch (red 4F, green 4P); 69 tests on 8-patch stack; critics dispatched | Await critics |
| 2026-12-23 | RQ | DIAGNOSED | Backlog is duplicate list entries (494 entries / 81 unique jobs) plus 274 scheduled job types on one worker; workers healthy, no deadlock. Safe action: dedupe only finished entries; no worker restart | Maintenance window |
| 2026-12-23 | PERMS | CLOSED | No permission defect: Academics User has read at permlevel 0; only Administrator holds it; earlier failure was missing status field or stale role cache | None |
| 2026-12-23 | SOCKETIO | DIAGNOSED | Server reachable on 9001 (mapped); 9000 refused. Boot should carry socketio_port=9001; needs browser check of frappe.boot.socketio_port | Final browser check |
| 2026-12-23 | SOCKETIO | PASSED | Browser: frappe.boot.socketio_port=9001, socket connected, 0 socket.io errors | None |
| 2026-12-23 | ONBOARDING | BUILDING | Final browser check found core boot race: `current_route` null and the guard only checks `route?.[0]`; added frappe core guard patch `frappe-onboarding-null-route.patch`, applied live, rebuilding frappe assets | Browser retest |
| 2026-12-23 | M7, M8 | PASSED | Schema-fields and code-nits critics PASS; both patches applied live; fields verified in DB; dashboards updated to 1 chart each | Final verify |
| 2026-12-23 | ONBOARDING | PASSED | Frappe assets rebuilt, cache cleared, browser retest: 0 console errors, Days editor renders on first load; visitor-type and student-group forms clean | Run complete |
