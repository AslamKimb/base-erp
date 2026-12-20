# Gauntlet Run Board

## Summary
- Goal: Every installed app's website pages remain reachable under its own namespace, with an automated contract test.
- Quality bar: `dev/test_website_routes.py` exits 0 inside the bench; unlisted duplicate claims fail; every app `www` page resolves at root or under `/apps/<app>/...`; access renderers and path traversal are respected.
- Overall state: DONE
- Current wave: W5-complete
- Required modules: 4 / 4
- Active: none
- Blocked: image builds still need the app vendored
- Whole-system gate: PASS
- Last update: 2026-12-19

## Modules

| ID | Output | Depends on | Quality gate | Owner | Round | Status | Last verdict | Largest gap | Evidence | Next action |
|---|---|---|---|---|---:|---|---|---|---|---|
| M1 | `dev/base_routes/` app source (manifest + namespace renderer) | None | Resolves from the requested app only; respects app renderers; rejects traversal | Builder | 1 | PASSED | PASS | Not installed in image yet | Wire into deployment |
| M2 | `dev/test_website_routes.py` contract test | M1 | Exits 0 inside the bench; catches unlisted duplicates, segment drift, app-order drift, unreachable pages | Builder | 1 | PASSED | PASS | Fast mode skips non-contested pages by default | Final rerun after access-renderer change |
| M3 | Live install of `base_routes` in the dev deployment | M1 | `/apps/<app>/...` serves the owning app; `/` redirects to `/desk` | Builder | 1 | PASSED | PASS | Not in the image build | Vendor app for image builds |
| M4 | Contract updated to post-install reality | M2, M3 | T1-T6 PASS on the live site after install | Builder | 2 | PASSED | PASS | None | Done |
| M5 | Repair the broken portal pages | M3 | /tasks, /certification, /admissions redirect to working pages; /issues renders | Builder | 1 | PASSED | PASS (HTTP) | Browser hung on the student-portal SPA, target changed to /student-applicant | 200 for all four | Contract rerun |

## Event Log

| When | Module | Transition | Evidence or decision | Unlocked / next |
|---|---|---|---|---|
| 2026-12-19 | — | CREATED | Namespace policy agreed with user: keep every app's website, give each its own route | Decompose |
| 2026-12-19 | M1 | READY -> BUILDING | Manifest + renderer written from the live route inventory | M2 blocked until M1 verified |
| 2026-12-19 | M1 | BUILDING -> PASSED | Forced-app probe: /churchit/about -> churchit/www/about.html; commera, posawesome and frappe also resolve | M2 READY |
| 2026-12-19 | M2 | READY -> BUILDING | Contract test written | Run |
| 2026-12-19 | M2 | BUILDING -> PASSED | First run caught real drift (app order 39 vs 41, same-app claim noise); fixed; all 5 checks PASS | Critic |
| 2026-12-19 | M1 | PASSED -> CRITIC | Hardened: traversal rejection + delegate to the app's own page renderers before rendering | Re-run |
| 2026-12-19 | M2 | CRITIC -> FAIL | Critic: T2 exempted new duplicates under an already-shared segment | Fix |
| 2026-12-19 | M2 | FAIL -> FIX | Exemption removed; /portal/<path:app_path> documented; injection probe now fails as required | Re-run |
| 2026-12-19 | M2 | FIX -> CRITIC | Contract test rerun: T1-T5 PASS | Critic re-verdict |
| 2026-12-19 | M2 | CRITIC -> PASSED | Critic verdict PASS: injection probe flags the shared-segment duplicate; T1-T5 PASS | Whole-system gate |
| 2026-12-19 | — | WHOLE-SYSTEM GATE -> PASS | Independent critic: "Verdict: PASS", largest gap none, required fix none | Report |
| 2026-12-19 | M3 | READY -> PASSED | Full backup taken (DB+files+config); `base_routes` installed on the site; live probes: /apps/frappe/about 200, /apps/posawesome/offline 200, /apps/church/portal 200, /apps/commera/account/dashboard 403 (app's own access check), traversal 404; / -> 301 /desk | M4 |
| 2026-12-19 | M4 | READY -> BUILDING | churchit public website re-enabled (`disable_public_website` 1 -> 0); /about /contact /home now 200; contract rerun started | Update manifest |
| 2026-12-19 | M4 | BUILDING -> PASSED | Manifest updated for the install (app order 40, `/` redirect, churchit templates); fast run PASS; `--full` run PASS (111 pages, 25 preserved via namespace, 0 skipped) | Whole-system gate |
| 2026-12-19 | — | WHOLE-SYSTEM GATE -> RUNNING | Fresh critic spawned on the live install | Integrate verdict |
| 2026-12-19 | M4 | PASSED -> FAILED | Critic: `/apps/frappe/about` served churchit's template; commera's guard bypassed under the namespace | Fix |
| 2026-12-19 | M4 | FAILED -> BUILDING | Fixed `get_raw_template` + `render_template` to use the forced app's file; delegate now sees the stripped request path; T6 regression check added | Re-verify |
| 2026-12-19 | M4 | BUILDING -> PASSED | Critic round 2: PASS, largest gap none. Retest 0 / 1 / 503; T1-T6 PASS | Whole-system gate |
| 2026-12-19 | — | WHOLE-SYSTEM GATE -> PASS | Independent critic verdict PASS after the fixes | Done |
| 2026-12-19 | M5 | READY -> PASSED | /issues: hid Issue.package from list view. /tasks, /certification, /admissions: base_routes redirects. Verified 200 with real content over HTTP | Contract rerun |
| 2026-12-19 | M5 | PASSED -> CRITIC | Contract rerun: T1-T6 PASS (30 path/persona checks, 10 duplicate claims, 9 shared segments) | Critic verdict |
| 2026-12-19 | M5 | CRITIC -> PASSED | Critic: PASS. Hop-by-hop: /tasks -> /tasks/new 200; /certification -> /certification-application/new 200; /admissions -> /student-applicant/list 200; /issues -> /issues/list 200. No loops, no error text | Done |
