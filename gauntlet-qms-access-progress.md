# Gauntlet Run Board — QMS Department-Scoped Access

## Summary
- Goal: enforce multi-user department boundaries in QMS. A user may view and control only queues for departments they are explicitly allowed to access; transfers move ownership; Desk ticket creation works through one shared preparation path.
- Quality bar: no cross-department read or action (UI, API, list, realtime, print, report, audio); transfer requires source and destination authorization and resets ownership; Desk Save creates a routed, numbered ticket; two-user live proof; independent critic PASS per module; integration and whole-system PASS; no regression of visitor-admission or numbering work; backup verified off D: before migration; reproducible qms patch replay/hash; Desk visual/interaction proof.
- Constraints: Frappe 16.56.0, site `base-erp.localhost` only, URL `http://base-erp.localhost:8001`, no new sites, gitignored bench source delivered by pinned patch. Preserve unrelated records and legacy `Departmennt` history. Default deny when access is not configured. No destructive rename or inferred department mapping. Builders must not migrate, touch site/DB, use browser, commit, or push.
- Overall state: PASSED
- Current wave: complete
- Required modules: 6 / 6 PASSED + integration fixes + live application PASSED
- Active: none
- Blocked: none
- Backup gate: VERIFIED — 20261118_232415 + 20261119_022240 backups copied off D:, 4/4 SHA-256 host/container match each
- Migration gate: APPLIED + VERIFIED — two migrations on base-erp.localhost
- Delivery patch: qms 86 files sha 222e6d36... replay 86/86; all four patch pins match; visitor untouched
- Test suite: 167/167 OK
- Whole-system gate: PASSED (final recheck, failed criterion none)
- Last update: 2026-11-19T02:35:00Z

## Decisions (locked)
- D-1 Reuse ERPNext Department as the security authority; do not add a second Department master.
- D-2 Add a `Queue Department Access` configuration keyed by ERPNext Department with an explicit member child table and capabilities (`can_register`, `can_operate`, `can_transfer`, `can_administer`). Membership is not inferred from Employee department.
- D-3 Existing `Departmennt` remains a legacy routing label; Service.erp_department plus Queue.erp_department are the ownership fields. No guessed backfill for ambiguous Service mappings.
- D-4 Deny by default when no access record or membership exists. Administrator/System Manager global recovery access is explicitly documented.
- D-5 Transfer requires source `can_transfer` and destination `can_operate`/`can_register`; ticket ownership changes atomically; sender loses access unless also authorized at destination.
- D-6 One ticket preparation path serves Desk Save and `join_queue`; service is required at creation; existing unchanged tickets are not revalidated.
- D-7 Realtime and audio are addressed to explicitly authorized users.
- D-8 Existing visitor-admission, terminal-state, atomic-numbering, privacy, and patch gates remain intact.

## Frozen interface contract (all builders MUST honor)
New DocTypes: `Queue Department Access` — fields `department` (Link Department, reqd, unique, autoname field), `company` (Link Company, reqd), `branch` (Link Branch), `enabled` (Check default 1), `members` (Table → `Queue Department Member`); permissions restricted to System Manager. `Queue Department Member` child — `user` (Link User, reqd), `can_view`, `can_register`, `can_operate`, `can_transfer`, `can_administer` (Check fields). View capability is explicit; no capability inferred from other flags.
Roles created by patch: `Queue Operator`, `Queue Department Administrator`.

`qms/department_access.py` public API:
- `allowed_departments(user=None, capability="view") -> list[str]`
- `allowed_legacy_departments(user=None, capability="view") -> list[str]`
- `assert_department_access(doctype, ptype="read", doc=None, department=None, capability=None, user=None)`
- `department_for_doc(doc) -> str | None`
- `assert_service_access(service, capability)`
- `queue_query_condition(user=None) -> str` (safe SQL fragment; `1=1` for global admins)
- `has_permission(doc, ptype, user=None) -> bool` (Frappe hook)
- whitelisted `get_allowed_services(capability="register") -> list[{name, title, department}]`
- whitelisted `get_service_context(service) -> {service, department, company, branch, erp_department, legacy_department, disabled}`

`qms/notification_scope.py`: `publish_to_department(event, message, department, exclude_user=None)` — publishes only to authorized users with `view` capability (plus global administrators), `after_commit=True`.

`qms/queue_management_system/operations.py`: `prepare_ticket(doc)` called from `Queue.validate()`; idempotent; new tickets require Service; all existing action endpoints assert department access; `get_queue_list` always scopes by allowed departments.

## Modules

| ID | Output | Depends on | Quality gate | Owner | Round | Status | Last verdict | Largest gap | Evidence | Next action |
|---|---|---|---|---|---:|---|---|---|---|---|
| A1 | Department access schema, member child DocType, roles patch, page roles, workspace/sidebar | None | JSON parses; additive; least-privilege permissions; roles create cleanly; critic PASS | Builder | 1 | PASSED | PASS | None (roles only exist after migration; expected) | Independent critic: exact field/types/perms, idempotent role patch, additions-only nav; shortcut repoint judged non-breaking | Done |
| A2 | `department_access.py` shared policy + no-DB tests | None (frozen contract) | default deny; capability checks; SQL safe; no broad grants; critic PASS | Builder | 2 | PASSED | PASS | None | Retest critic PASS: read-alike ptypes map to view, mutation non-vacuous, 86/86, prior guarantees intact | Unlocks A3 |
| A3 | `notification_scope.py`, hooks, app permission | A2 | no cross-department realtime; app access for Queue Operator with membership; critic PASS | Builder | 1 | PASSED | PASS | None (mock-only Has Role to be smoke-tested live) | Independent critic: additive hooks, recipient/Guest mutation proofs, 100/100 | Unlocks A4 |
| A4 | Operations + controller + prepare_ticket rewiring | A2, A3 | all reads/writes scoped; transfer atomic; Desk Save fixed; critic PASS | Builder | 1 | PASSED | PASS | None (shims judged unreachable in production) | Independent critic: all endpoints gated, mutations caught, transfer ownership, 117/117 | Unlocks A5 |
| A5 | Forms/dashboard/transfer UI + visual slices | A1, A2, A4 | real endpoints; restricted service pickers; no leaking; real runtime render/interaction; critic PASS | Builder | 2 | PASSED | PASS | Visual/interaction proof deferred to A7 | Retest critic PASS: all ctx values escaped, node 6/6, no regression, other criteria intact | Unlocks A6 |
| A6 | Migration/backfill patch, tests, qms delivery patch + replay/hash | A4, A5 | byte-identical replay; locks match; all tests green; critic PASS | Builder | 1 | CRITIC | None | Live runtime still pending A7 | backfill + role patches, 12 tests, 129/129, 79-file replay byte-identical sha beb50128..., locks match | Await fresh critic |
| A7 | Live application: backup, migrate, two-user proof, Desk verification | A6 + whole-system PASS | zero cross-department access; transfer ownership; Save works; realtime scoped | Lead | 1 | BLOCKED | None | None | None | Await whole-system |

## Dependency DAG

`A1 || A2 -> A3 -> A4 -> A5 -> A6 -> INTEGRATION -> WHOLE-SYSTEM -> A7`

## Event Log

| When | Module | Transition | Evidence or decision | Unlocked / next |
|---|---|---|---|---|
| 2026-11-18T17:53:53Z | — | CREATED | Plan approved; frozen access contract recorded; no writes to bench/site made | A1, A2 READY |
| 2026-11-19T02:35:00Z | ALL | FINAL WHOLE-SYSTEM RECHECK → PASSED | Independent verdict PASS, failed criterion none, required fix none. No gate regressed after transfer/call/page fixes; 167/167, replay 86/86 hash 222e6d36..., live A7/A7B/A7C and Desk QMSV/QMSW proofs accepted. Non-blocking residuals: notification_scope duplicate membership read, office.py legacy wrappers, gTTS pyproject note. | **RUN COMPLETE — commit and push** |
| 2026-11-19T02:30:00Z | PAGE FIX | CRITIC → PASSED, LIVE RECHECK ALL PASS | Page role/DocPerm fix verified (167/167, replay 86/86 sha 222e6d36...); fresh backup, migrate, cache clear, worker restart; scoped HR/QDA dashboards 200, FIN doc 403, lists scoped, cleanup to baseline. Final whole-system recheck dispatched before push. | Await verdict, then commit/push |
| 2026-11-19T00:58:00Z | PAGE FIX | BUILD → CRITIC + REGEN | Idempotent two-store grant (Has Role on Page + DocPerm read on Page DocType) for both scoped roles; 167/167, 2 mutation proofs. Critic and patch/hash regeneration dispatched. | Await both, then migrate + clear-cache + scoped Desk recheck + push |
| 2026-11-19T00:52:00Z | DESK VISUAL | 1 FAIL, 2 BLOCKED → PAGE FIX | Scoped Queue Operator gets 403 on QMS dashboard: Page roles/DocPerm not synced (Has Role + tabDocPerm contain only System Manager). Other UI checks PASS; realtime UI blocked by container DNS to base-erp.localhost (source-level scoping confirmed). Cleanup to baseline. Page-permission patch builder dispatched. | Fix, critic, patch regen, migrate, re-verify, push |
| 2026-11-19T00:46:00Z | A7C | FINAL LIVE RECHECK ALL PASS | FIN operate-only call succeeds with one Queue Call + scoped queue/audio events; forced Queue Call save failure leaves Queue/Office/history/publish untouched; HR denial, clean admission failure, negative gates, terminal protection all PASS; full cleanup to baseline. Desk visual verifier dispatched. | Await visual, then commit/push |
| 2026-11-19T00:40:00Z | CALL FIX | CRITIC → PASSED | Independent verdict PASS: ignore_permissions audit write + savepoint/rollback verified from real Frappe 16 source, 159/159, three mutations caught, patch sha 961a3291... replay 84/84. Final live recheck dispatched. | Await live, then Desk visual + push |
| 2026-11-19T00:37:00Z | DELIVERY | PATCH REGENERATED | qms patch 84 files sha 961a3291... replay 84/84, lock match, visitor/pins untouched; 2/2 call-fix files present. Await call critic. | Await verdict, then final live recheck + Desk + push |
| 2026-11-19T00:34:00Z | CALL FIX | BUILD → CRITIC + REGEN | ignore_permissions Queue Call audit write + savepoint/rollback; 159/159, 3 mutation proofs. Critic and patch/hash regeneration dispatched in parallel. | Await both, then final live recheck + Desk + push |
| 2026-11-19T00:28:00Z | A7B | LIVE RECHECK 6/7 → CALL FIX | Transfer semantics, admission atomicity, negative gates, cleanup all PASS. FIN call failed (operate-only denied by create→register hook) and left half-applied state when Queue Call insert failed. Bounded fix dispatched: authorized audit write + savepoint rollback. | Fix, critic, patch regen, live recheck, Desk, push |
| 2026-11-19T00:22:00Z | DELIVERY | FINAL PATCH LOCKED | qms patch 83 files sha e5f806f7... replay 83/83, lock match, pins/visitor untouched. Focused live transfer recheck dispatched. | Await live result, then Desk visual, commit/push |
| 2026-11-19T00:19:00Z | TRANSFER FIX | COSMETIC FIX DONE | stale test renamed, in-memory assigned_employee cleared, 155/155; final patch regeneration in progress, then focused live recheck. | Await patch then live |
| 2026-11-19T00:16:00Z | TRANSFER FIX | CRITIC → PASSED (cosmetic fix) | Independent verdict PASS, failed criterion none, mutation proofs. Two cosmetic issues (stale test name, in-memory assigned_employee) being fixed; patch must be regenerated once more afterward. | Final regen + live recheck + Desk + push |
| 2026-11-19T00:12:00Z | DELIVERY | PATCH REGENERATED | qms patch 83 files sha 6cbd304a... replay 83/83, lock match, pins/visitor untouched; 3/3 transfer files present. Await transfer critic. | Await verdict, then live recheck + Desk + push |
| 2026-11-19T00:09:00Z | TRANSFER FIX | 155/155 → CRITIC + REGEN | Two legacy tests rewritten to approved hand-off semantics; 155/155, py_compile OK. Transfer critic and patch/hash regeneration dispatched in parallel. | Await both, then focused live recheck + Desk visual + push |
| 2026-11-19T00:05:00Z | TRANSFER FIX | BUILD → STALE TEST FIX | Admission-before-write and source-only transfer authorization implemented; 9 new tests pass; 2 legacy tests encode the old destination-membership rule and fail by design. Builder authorized to update those assertions to new hand-off semantics. | Await 155/155, then critic + patch regen + live recheck |
| 2026-11-18T23:45:00Z | A7 | LIVE PROOF 9/9 → TRANSFER FIX | All nine live checks PASS with full cleanup to baseline; two evidence-bound issues: admission checked after ownership write, and transfer required actor membership in destination. Revising semantics per user intent: source transfer right only, destination must be valid/mapped, admission before writes. | Fix, critic, patch regen, live recheck, Desk visual, push |
| 2026-11-18T23:30:00Z | A7 | BACKUP + MIGRATE + LIVE VERIFIER | Fresh 20261118_232415 backup copied off D: with 4/4 hash match; bench migrate completed; whole-system recheck PASS after five query-condition scoping fix; two-user real-DB verifier dispatched with mandatory fixture cleanup. | Await live proof, then Desk visual, commit/push |
| 2026-11-18T19:20:00Z | SCOPING FIX | CRITIC → PASSED | Independent verdict PASS: five escaped query conditions, correct sources, 146/146, mutation proof. Patch 82 files sha f0a3a629... replay 82/82. Whole-system recheck dispatched. | Await final verdict, then A7 backup/migrate/two-user proof |
| 2026-11-18T19:17:00Z | DELIVERY | PATCH REGENERATED | qms patch 82 files sha f0a3a629... replay 82/82, lock match, pins/visitor untouched; 4/4 scoping files present. Await scoping critic, then whole-system recheck. | Await verdict |
| 2026-11-18T19:14:00Z | SCOPING FIX | 146/146 → CRITIC + REGEN | Stale hooks assertion updated without weakening; full suite 146/146 OK. Scoping critic and patch/hash regeneration dispatched in parallel. | Await both, then whole-system recheck, then A7 |
| 2026-11-18T19:11:00Z | SCOPING FIX | BUILD → STALE TEST FIX | Four query conditions + hook mappings + 12 tests added; full suite 145/146 with one stale exact-equality assertion in test_notification_scope.py (old one-mapping dict). Builder authorized to update that assertion without weakening it. | Await 146/146, then critic + patch regen |
| 2026-11-18T19:08:00Z | WHOLE-SYSTEM | PASS with gap → SCOPING FIX | Independent verdict PASS, failed criterion none, but flagged that native lists of Service/Office/Queue Call/Departmennt are not row-scoped. User requires no cross-department visibility, so gap is being closed: builder dispatched for four query conditions + hook mappings + tests. | Fresh critic + patch regen + whole-system recheck, then A7 |
| 2026-11-18T19:02:00Z | DELIVERY | PATCH REGENERATED | qms patch 81 files sha f939736f... replay 81/81, lock match, visitor/pins untouched; 6/6 critical DocPerm files present. Awaiting DocPerm re-critic, then whole-system critic. | Await re-critic |
| 2026-11-18T18:59:00Z | INTEGRATION | FIX → CRITIC + REGEN | Minimal DocPerms added for both scoped roles on five DocTypes; System Manager untouched; access config still System Manager only; 134/134 tests, stripped(current)==pinned baseline, 3 mutation proofs. Re-critic and patch/hash regeneration dispatched in parallel. | Await both, then whole-system critic |
| 2026-11-18T18:55:00Z | INTEGRATION | NEEDS_FIX | Blocking: Frappe 16 has_permission hook is DENY-ONLY; Queue Operator/Department Administrator have no DocPerms, so base frappe.has_permission denies _authorize, Document.insert, get_list, print/export despite membership. Bounded fix: add minimal DocPerm rows to five DocType JSONs; keep hooks as row-level deny. Patch/hash + re-critic required. | Fix, re-critic, then whole-system |
| 2026-11-18T18:50:00Z | A6 | CRITIC → PASSED; INTEGRATION STARTED | Independent verdict PASS, failed criterion none: replay 79/79, hash lock, 129/129 in real bench venv, backfill mutations caught, pins/visitor untouched. Integrator dispatched with explicit Queue Operator DocPerm/hook check. | Await integration verdict |
| 2026-11-18T18:45:00Z | A6 | BUILDING → CRITIC | Backfill/pre-role patches, 12 tests, 129/129, qms patch 79 files sha beb50128... replay 79/79, lock match, visitor/pins untouched. Host shim used for tests; critic dispatched. | Await verdict; integration blocked |
| 2026-11-18T18:40:00Z | A5 | CRITIC (retest) → PASSED; A6 BUILDING | Independent verdict PASS, failed criterion none: all three context values escaped, node 6/6, other A5 files unchanged. A6 builder dispatched for backfill/roles migration, delivery replay/hash and final test suite. | Await A6; integration blocked |
| 2026-11-18T18:36:00Z | A5 | FIX → CRITIC (retest) | service.js now escapes all three ctx values via local esc helper; node --check OK, grep confirms no unescaped ctx. Fresh critic dispatched. | Await verdict; A6 blocked |
| 2026-11-18T18:34:00Z | A5 | CRITIC → FAIL → FIX | Independent critic FAIL on escaped-output bar: service.js showServiceContext builds HTML description from unescaped ctx.department/company/branch. All other A5 criteria PASS; Service-form informational interpretation cleared. Bounded escape fix dispatched. | Await fix, then fresh critic |
| 2026-11-18T18:30:00Z | A5 | BUILDING → CRITIC | Six JS files updated for scoped pickers, transfer by Service, dashboard privacy, Queue new-form required Service; node --check 6/6, forbidden grep 0. Fresh critic dispatched; live visual/interaction deferred to A7. | Await verdict; A6 blocked |
| 2026-11-18T18:26:00Z | A4 | CRITIC → PASSED; A5 BUILDING | Independent verdict PASS, failed criterion none: all endpoints gated, transfer ownership, scoped publish, 117/117, M1/M2 mutations caught, shims unreachable in production. A5 builder dispatched for restricted pickers and Desk form behavior. | Await A5; A6 blocked |
| 2026-11-18T18:22:00Z | A4 | BUILDING → CRITIC | All endpoints gated, prepare_ticket in Queue.validate, scoped publish/audio, transfer ownership; office.py unchanged as thin wrappers; 117/117. Two test-compat fallbacks flagged for critic judgment. | Await verdict; A5 blocked |
| 2026-11-18T18:18:00Z | A3 | CRITIC → PASSED; A4 BUILDING | Independent verdict PASS, failed criterion none: scoped recipients, additive hooks, Guest denial, mutation proofs, 100/100. A4 builder dispatched for all-list/write authorization, scoped realtime, transfer ownership and prepare_ticket. | Await A4; A5 blocked |
| 2026-11-18T18:15:00Z | A3 | BUILDING → CRITIC | notification_scope, additive hooks, app permission, 14 tests; 100/100, mutation proofs for recipient filter and Guest denial. Fresh critic dispatched. | Await verdict; A4 blocked |
| 2026-11-18T18:11:00Z | A2 | CRITIC (retest) → PASSED; A3 BUILDING | Independent verdict PASS, failed criterion none; five read-alike ptypes mapped to view, target test fails when mapping removed, 86/86, no writes/recursion. A3 builder dispatched for hooks/app-permission/scoped realtime. | Await A3; A4 remains blocked |
| 2026-11-18T18:09:00Z | A2 | FIX → CRITIC (retest) | Added print/email/report/export/share → view mapping + boundary test; retargeted unknown-ptype test; 86/86 OK, py_compile clean. Fresh critic dispatched. | Await verdict; A3 blocked until PASS |
| 2026-11-18T18:06:00Z | A1 | CRITIC → PASSED | Independent verdict PASS, failed criterion none. Exact field/permission audit, idempotent role patch registered, page roles + additive navigation; repointed Queue List shortcut judged non-breaking. | A1 done |
| 2026-11-18T18:03:00Z | A2 | BUILDING → CRITIC | department_access.py with 9-function API + 26 tests; 85/85 full discovery; flagged unknown-ptype denial of print/export/report and disabled-Service handling for critic judgment. A1+A2 critics dispatched together. | Await verdicts |
| 2026-11-18T18:00:00Z | A1 | BUILDING → CRITIC | Builder returned access/member DocTypes, idempotent role patch, page roles, workspace/sidebar. JSON parse + py_compile OK, additions-only. Flagged that roles exist only after patch runs and app permission still System-Manager-only (A3). | Await critic with A2 |
| 2026-11-18T17:56:00Z | A1, A2 | READY → BUILDING | Two builders dispatched in one batch on disjoint files: A1 owns new DocTypes/roles patch/page/workspace; A2 owns department_access.py + tests. No migrate/site/browser/commit. | Await both, then two fresh critics |
