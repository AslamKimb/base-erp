# Gauntlet Run Board — Visitor Management ↔ ERPNext Masters

## Summary
- Goal: Integrate Visitor Management with ERPNext masters so a persistent visitor identity can optionally link to Contact/Customer/Supplier/Lead, while visits keep their own security history. Walk-ins remain visitor-only; linking is deliberate.
- Quality bar: Visitor can register without a Contact; repeat visits reuse one profile; optional Contact link/create with no auto party/User creation; host Employee + Company + Department alignment preserving historical snapshots; restricted master lookups (no broad DocPerm); permission-filtered connected history; existing invitation/hospitality/room/gate workflows preserved; additive resumable migration + delivery patch/hash/replay; real Desk proof; whole-system critic PASS.
- Constraints: Docker Bench Frappe 16.56.0; site `base-erp.localhost`; developer mode on; NO new sites; backup + files verified off D: before migrate; use `http://base-erp.localhost:8001`.
- Overall state: PASSED
- Current wave: complete
- Required modules: 4 / 4 (V1, V2, V3, V4 all passed)
- Active: none
- Blocked: none
- Backup gate: VERIFIED — 2026-11-17 22:29:56Z backup copied off D: with matching SHA-256
- Migration gate: APPLIED + VERIFIED on base-erp.localhost
- Delivery patch: 24 files, sha256 e4286e11..., replay 24/24 byte-identical, hash lock matches
- Test suite: 33/33 OK
- Whole-system gate: PASSED (independent critic, failed criterion none)
- Last update: 2026-11-17T20:15:14Z

## Decisions
- Visitor-only registration allowed; Contact linking optional and explicit (D-1).
- One Visitor Profile = persistent identity; Visitor Pass/Invitation = per-visit records (D-2).
- Represented organization + host belong on the visit, not the profile (D-3).
- Extend existing restricted link-query / link-detail pattern; never grant broad read on Employee/Job Applicant/Supplier (D-4).
- No automatic Customer/Supplier/Lead/User creation; no two-way sync; no auto identity merge (D-5).

## Modules

| ID | Output | Depends on | Quality gate | Owner | Round | Status | Last verdict | Largest gap | Evidence | Next action |
|---|---|---|---|---|---:|---|---|---|---|---|
| V1 | Visitor Profile master DocType + optional profile link fields on Pass/Invitation/Group Member | None | regular DocType, human title, stable naming, disabled flag, optional Contact link field (no logic), additive fields preserve existing records; JSON parses; focused tests; independent critic PASS | Builder | 2 | PASSED | PASS | None (runtime DB insert is V4 scope) | Critic FAIL on before_insert lifecycle → fixed to validate + behavioral test; retest PASS 8/8; source-order verified | Unlocked V2+V3 |
| V2 | Repeat-visitor flow: profile-based prefill, walk-in + portal paths, server endpoints | V1 | same person multiple visits; no guest enumeration; group members independent; existing approval/hospitality/gate flows intact; focused tests + critic PASS | Builder | 2 | PASSED | PASS | None (UI/Desk wiring is V4 scope) | Retest critic PASS; 12/12 targeted + 20/20 V1+V2 green; walk-in/invitation/disabled-filter tests non-vacuous; production code unchanged | V4 waits on V3 only |
| V3 | Contact linking + org alignment + connected navigation: profile form link/create actions, permissions, hooks, restricted link queries, workspace/sidebar, history | V1 | explicit link/create; no auto party/User; permission-filtered history; no broad master perms; critic PASS | Builder | 2 | PASSED | PASS | None (real Desk display of created Contact is V4 scope — done below) | Retest critic PASS: append-noop mutation failed as expected, real derivation persisted all fields, 13/13 + 21/21; all other V3 criteria re-verified | V4 integration |
| V4 | Integration: additive migration/backfill, delivery patch + hash + replay, regression suite, real Desk verification, whole-system critic | V2, V3 | patch byte-identical replay; hash lock; existing workflows preserved; real Desk desktop+mobile; whole-system PASS | Builder | 1 | PASSED | PASS | None (residual: org_context endpoint has no production caller — harmless dead endpoint, not a bar failure) | Whole-system critic PASS: independent replay hash match, 33/33, DB + Desk verified, coherence confirmed, no passed module broken | Done |
| V4 | Integration: additive migration/backfill, delivery patch + hash + replay, regression suite, real Desk verification, whole-system critic | V2, V3 | patch byte-identical replay; hash lock; existing workflows preserved; real Desk desktop+mobile; whole-system PASS | Builder | 1 | BLOCKED | None | Await V2/V3 | — | Integrate |

## Dependency DAG

`V1 profile+schema -> V2 repeat-visitor flows || V3 contact+org+navigation -> V4 integration/replay/Desk/whole-system`

## Event Log

| When | Module | Transition | Evidence or decision | Unlocked / next |
|---|---|---|---|---|
| (pending) | — | CREATED | Run board created from approved plan; triage: Frappe 16.56.0, developer mode on, visitormanagement installed | V1 READY |
| 2026-11-17T18:52:33Z | V1 | READY → BUILDING | V1 foundation builder dispatched: Visitor Profile master + additive profile link fields, disjoint from V2/V3 owners | Await builder, then fresh critic |
| 2026-11-17T18:56:43Z | V1 | BUILDING → CRITIC | Builder returned 8 files: new Visitor Profile DocType (VPROF naming, title_field full_name, disabled, Contact link field, role set from Visitor Pass) + additive visitor_profile links on Pass/Invitation/Group Member; 7/7 schema tests green, JSON parses, no removals. Independent critic dispatched. | Await verdict; V2/V3 blocked |
| 2026-11-17T19:02:36Z | V1 | CRITIC → FAIL → FIX → PASSED | Critic FAIL: before_insert runs before set_new_name (document.py 718 vs 719), so visitor_id would be blank. Fixed to validate() (runs at 724) + added behavioral controller test; 8/8 OK. Retest PASS, failed criterion none. | Unlocked V2+V3 |
| 2026-11-17T19:02:36Z | V2, V3 | READY → BUILDING | Both builders dispatched in one batch on disjoint files: V2 owns visitor_pass.py/walk_in.py/portal.py/visitor_invitation.py/visitor_search.py; V3 owns permissions.py/hooks.py/link_queries.py/link_details.py/profile controller+JS/org_context.py/workspace/sidebar. No migrate, no live mutation. | Await both, then independent critics |
| 2026-11-17T19:10:43Z | V2 | BUILDING → CRITIC | Builder returned visitor_search.py (staff-only masked search), pass snapshot fill in validate, walk-in explicit-create flag, invitation→pass profile carry. 9 new + 8 V1 = 17/17 tests OK, py_compile OK. Independent critic dispatched; V3 still building. | Await verdicts |
| 2026-11-17T19:14:14Z | V2 | CRITIC → FAIL → FIX → BUILDING | Independent critic: code correct, but missing tests for walk-in explicit-create gate, invitation→pass carry/disabled-skip, and search disabled:0 filter. Builder resumed to add 3 no-DB tests (production code untouched). | Await tests, then fresh critic; V3 critic still running |
| 2026-11-17T19:17:15Z | V2 | BUILDING → CRITIC (retest) | Builder added 3 tests: targeted 12/12, full discover 32/32, py_compile OK; only test file changed. Fresh critic retest dispatched. | Await verdicts |
| 2026-11-17T19:19:17Z | V2 | CRITIC → PASSED | Retest critic PASS, failed criterion none: 3 new tests non-vacuous (real production functions), 12/12 targeted + 20/20 V1+V2 green; production code unchanged since first review. | V4 now gated on V3 only |
| 2026-11-17T19:24:24Z | V3 | CRITIC → FAIL → FIX → BUILDING | Independent critic FAIL: create-Contact uses derived read_only email_id/mobile_no; without email_ids/phone_nos child rows, Contact.validate() clears both → name-only Contact; mocked insert hid it. All other criteria PASS. Builder resumed to append child rows + real-boundary test. | Await fix then fresh critic |
| 2026-11-17T19:26:56Z | V3 | BUILDING → CRITIC (retest) | Fix: append email_ids/phone_nos rows, drop derived sets; real-derivation test. 13/13 targeted, 21/21 combined; mutation proof shows blank without fix. Fresh critic retest dispatched. | Await verdict |
| 2026-11-17T19:49:00Z | V3 | CRITIC → PASSED | Retest critic PASS, failed criterion none: append-noop mutation fails, real derivation persists all fields, all prior V3 criteria re-verified. | V4 unblocked |
| 2026-11-17T19:49:00Z | V4 | BUILDING — migration + runtime proof | Backup 22:29:56Z verified off D: (4 SHA-256 matches); migrate exit 0; bench build + clear-cache done. DB: Visitor Profile regular DocType (title full_name, VPROF naming), 10 fields, 3 additive links, 10 roles, table exists. bench console: profile visitor_id==name True; Contact create persisted name+email+mobile with primary child rows; test data cleaned up. Real Desk verification agent dispatched. | Await Desk proof, then delivery patch replay + whole-system critic |
| 2026-11-17T20:07:10Z | V4 | INTEGRATION COMPLETE → CRITIC | Desk: all checks PASS (button FAIL was a wrong assumption — gating to saved profile is correct; verified button renders on saved profile); 0 page/API errors. Delivery patch regenerated 24 files sha256 e4286e11..., replay 24/24 byte-identical, hash lock matches. Full suite 33/33. Test profile deleted. Whole-system critic dispatched. | Await whole-system verdict |
| 2026-11-17T20:15:14Z | ALL | WHOLE-SYSTEM CRITIC → PASSED | Independent verdict PASS, failed criterion none, required fix none. Critic independently replayed patch (90,265 bytes, 24 files, sha256 e4286e11... matching hash lock), reran 33/33, confirmed DB state (istable=0, title full_name, VPROF naming, 10 fields/roles, 3 links, empty table), Desk render, coherence of shared helpers, no broad master DocPerms, no auto party/User creation, no passed module broken. Largest gap: org_context endpoint currently has no production caller (harmless dead endpoint). | **RUN COMPLETE — all 4 modules passed, whole-system PASS** |
| 2026-11-17T19:12:09Z | V3 | BUILDING → CRITIC | Builder returned visitor_contact.py + org_context.py (new), visitor_profile.js, additive link_queries/permissions/hooks, workspace/sidebar Setup links. 12 new + 8 V1 = 20/20 tests OK. Independent critic dispatched. | Await verdict |
