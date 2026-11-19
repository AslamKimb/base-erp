# Gauntlet Run Board — QMS Department Ownership Correction

## Summary
- Goal: replace the wrong ERPNext-Department-based access model with QMS `Departmennt` ownership. Members are managed directly inside each QMS Department; ERPNext Department is optional context only. Queue lists, actions, realtime, audio, transfers and Desk Save all use the same QMS department. The department queue screen and the Queue List dashboard must both render correctly.
- Quality bar: dedicated members section in QMS Department; one membership source; no Service-mapping dependency to open a QMS Department; cross-department transfer directory without exposing other queues; optional ERPNext link never grants/denies access; preserved ticket history; independent critics; integration; whole-system; live two-user proof; real desk visual of BOTH queue screens; backup before migration; patch replay/hash; commit/push.
- Constraints: Frappe 16.56.0, site `base-erp.localhost` only, URL `http://base-erp.localhost:8001`, no new sites, gitignored bench source delivered via pinned patch. Preserve existing records and QMS `Departmennt` naming. No destructive rename/delete of existing masters. Builders may not migrate, touch live site/DB, use browser, commit or push.
- Overall state: PASSED (including deployment fix)
- Current wave: complete
- Required modules: 5 / 5 PASSED + integration + live API + visual + final whole-system PASSED
- Active: none
- Blocked: none
- Backup gate: VERIFIED — 20261119_112949 backup copied off D:, 4/4 SHA-256 match
- Migration gate: APPLIED + VERIFIED — Departmennt columns present, cache cleared, web restarted
- Live API gate: PASSED — 9/9 checks, zero defects, all fixtures purged to baseline
- Visual gate: PASSED — 7/7 checks, both queue screens, transfer dialog, 400px layout, denials, cleanup; zero QMS defects
- Whole-system gate: PASSED (independent critic, failed criterion none)
- Last update: 2026-11-19T10:05:00Z

## Decisions (locked)
- D-1 QMS `Departmennt` is the sole ownership/security authority. Existing misspelled DocType name retained.
- D-2 Membership lives in `Departmennt.members` using the existing `Queue Department Member` child DocType. No competing active membership list.
- D-3 `Queue Department Access` is retained as inert legacy data; runtime code must never read it. Any migration copy is additive and explicit, never guessed.
- D-4 Service.legacy_department is the Service→QMS Department routing field. Service.erp_department is optional context only.
- D-5 Queue.department is canonical ticket ownership. Queue.erp_department is optional context only.
- D-6 Access capability names and whitelisted API names stay stable, but their semantics now reference QMS `Departmennt` names.
- D-7 Transfer directory lists all enabled, mapped Services with department labels; it exposes no other department's tickets.
- D-8 ERPNext Department/Company User Permissions may narrow only when explicitly configured on the QMS Department, never required for access.

## Frozen interface contract
- QMS department identifier: `Departmennt.name` (e.g. `Reception`).
- `department_access.allowed_departments(user, capability) -> [Departmennt names]`; `allowed_legacy_departments` remains a compatibility alias with identical values.
- `department_for_doc`: Queue→`department`; Service→`legacy_department`; Office→Service.legacy_department; Queue Call→Queue.department; Departmennt→`name`.
- `get_allowed_services(capability)` filters Service by `legacy_department` in allowed QMS departments, `disabled=0`, returns `{name,title,department}`.
- `get_service_context(service)` returns `department = legacy_department`, plus optional erp_department/company/branch.
- NEW whitelisted `get_transfer_services()` returns all enabled, mapped Services as `{name,title,department}` — directory only, no queue rows.
- Query conditions scope `tabQueue.department`, `tabService.legacy_department`, Office by Service.legacy_department, Queue Call by Queue.department, and `tabDepartmennt.name`.
- `notification_scope.publish_to_department(event,message,department,...)` receives a QMS `Departmennt` name.
- All existing visitor-admission, transition, numbering, and privacy guarantees remain.

## Modules

| ID | Output | Depends on | Quality gate | Owner | Round | Status | Last verdict | Largest gap | Evidence | Next action |
|---|---|---|---|---|---:|---|---|---|---|---|
| B1 | QMS Department schema: members child table, optional ERPNext context, nav cleanup | None | additive; members visible; no broad perms; JSON parse; critic PASS | Builder | 1 | PASSED | PASS | None | Final critic PASS after clean suite; additive schema, QDA write only, nav corrected | Done |
| B2 | Access core rewrite: QMS department authority + scoped notifications + hooks | None (frozen contract) | membership from Departmennt.members; legacy access inert; all query conditions corrected; critic PASS | Builder | 1 | PASSED | PASS | get_transfer_services not yet called by UI (B4) | Critic PASS: no QDA reads, correct columns, 203/203, mutations caught | Unlocks B3 |
| B3 | Operations/audio/controller rewrite to QMS department ownership | B2 | Service mapping validated by legacy_department; no ERPNext requirement; transfer directory; privacy; critic PASS | Builder | 1 | PASSED | PASS | Optional stale stub cleanup only | Critic PASS: QMS gates/publish, ERP optional, 212/212, 4 mutations caught | Unlocks B4 |
| B4 | UI: Department members/queue screen, transfer dialog, dashboard CSS, scoped pickers | B1, B2, B3 | real endpoints; correct labels; both queue screens render; no PII; critic PASS | Builder | 1 | PASSED | PASS | Static only; visual deferred to live gate | Critic PASS: get_transfer_services wired, header Service, CSS matches markup, escaping intact | Unlocks B5 |
| B5 | Migration copy (opt-in/additive), tests, qms patch replay/hash | B3, B4 | replay byte-identical; hash lock; all tests green; critic PASS | Builder | 1 | PASSED | PASS | Real-data migration only mock-proven until B6 | Independent critic PASS: additive unique-mapping copy, 16 mutation-proof tests, 228/228, replay 92/92, qms-only hash change | Unlocks whole-system |
| B6 | Live: backup, migrate, two-user proof, both screens visual | B5 + whole-system PASS | department list opens; scoped queues; transfer; Save; both screens correct | Lead | 1 | BLOCKED | None | None | None | Await whole-system |

## Dependency DAG

`B1 || B2 -> B3 -> B4 -> B5 -> INTEGRATION -> WHOLE-SYSTEM -> B6`

## Deployment-Fix Wave (DF) — user reported fresh deployment failure

| ID | Output | Depends on | Quality gate | Owner | Round | Status | Evidence | Next action |
|---|---|---|---|---|---:|---|---|---|
| DF1 | LF-normalize qms source + patch; relock hash; update docs | None | committed blob hash == versions.json lock in a fresh clone; replay byte-identical; 228/228 | Lead | 1 | PASSED | Source CRLF removed; patch 92 files sha ba43585b... 0 CRLF; replay 92/92; 228/228; staged blob == lock; fresh clone hash/lock match, all four locks match | Done |
| DF2 | Remove host port-80 binding that blocks container recreate after Windows reserves port 80 | None | normal `docker compose up -d` recreates frappe; 8001 ping 200; desk 200 | Lead | 1 | PASSED | port 80 removed from compose.yaml; plain force-recreate succeeded with 8001/9001 bindings; ping 200, desk 200 | Done |
| DF3 | Commit + push both fixes | DF1, DF2 | origin/main contains fixes; clean tree | Lead | 1 | PASSED | commits 21fa0b4 + 9f6522d on origin/main | Done |

### DF DAG
`DF1 || DF2 -> DF3`

## Event Log

| When | Module | Transition | Evidence or decision | Unlocked / next |
|---|---|---|---|---|
| 2026-11-19T04:43:13Z | — | CREATED | Approved ownership correction; frozen contract recorded; no writes to bench/site | B1, B2 READY |
| 2026-11-19T10:45:00Z | DF | DEPLOYMENT FIXES VERIFIED + PUSHED | Fresh clone qms patch sha ba43585b... = lock, 0 CRLF, all four locks match; replay 92/92; 228/228; plain docker compose up recreates with 8001/9001, ping/desk 200; commits 9f6522d (and 21fa0b4) pushed. | **DEPLOYMENT READY** |
| 2026-11-19T10:32:00Z | DF1, DF2 | CREATED → BUILDING | Deployment diagnosis: committed qms patch LF-normalized (blob sha 0ff2d762...) while lock kept CRLF sha 1d43f161..., so sync_apps hash gate aborts fresh deploys; Windows reserved host port 80, blocking normal container recreate. Lead fixing both. | Await verification, then commit/push |
| 2026-11-19T10:05:00Z | ALL | FINAL WHOLE-SYSTEM RECHECK → PASSED | Independent verdict PASS, failed criterion none, required fix none. Artifacts unchanged: pin 353b7f3, patch 92 files sha 1d43f161 replay 92/92, 228/228, all hash locks match. B6 live API 9/9 and visual 7/7 accepted. | **RUN COMPLETE — commit and push** |
| 2026-11-19T09:58:00Z | B6 | VISUAL GATE PASSED | Read-only Desk verification of QMS Department queue table (Members grid, Service header, A-only rows) and desk dashboard (card CSS, A-only, 400px responsive) plus transfer directory and denials: 7/7 PASS, 0 QMS errors, all QMSY fixtures purged to baseline. Final whole-system recheck dispatched before push. | Await final verdict, then commit/push |
| 2026-11-19T05:35:00Z | ALL | INTEGRATION READY | Integrator verdict READY_FOR_WHOLE_SYSTEM: single membership source (Departmennt.members), no ERPNext-required path, transfer directory wired, additive migration, patch/hash verified, prior gates preserved. Residuals handed to whole-system: live visual/two-user proof, real Frappe hook scoping, stale unrelated docs/web-template artifacts. | Await whole-system critic, then B6 |
| 2026-11-19T05:30:00Z | B5 | BUILDING → CRITIC | Additive legacy-access copy patch + 16 tests; 228/228; qms patch 92 files sha 1d43f161... replay 92/92, hash locks match, pins/visitor untouched. Fresh critic dispatched. | Await verdict; integration/whole-system next |
| 2026-11-19T05:24:00Z | B4 | CRITIC → PASSED; B5 BUILDING | UI critic PASS: transfer uses directory, QMS context, header Service, CSS matches markup, no external URLs, escaping intact. B5 dispatched for additive migration + delivery. | Await B5; integration/whole-system next |
| 2026-11-19T05:18:00Z | B3 | CRITIC → PASSED; B4 BUILDING | Independent verdict PASS: QMS gates and publish, ERP optional, transfer legacy mapping, 212/212, four mutations caught. B4 builder dispatched for members UI, transfer directory, labels and dashboard CSS. | Await B4; B5 blocked |
| 2026-11-19T05:12:00Z | B3 | BUILD → STALE TEST FIX | Operations/audio switched to QMS department; 9 new tests pass; one old transfer test expects ERP link required. Bounded assertion fix dispatched. | Await 212/212 then B3 critic |
| 2026-11-19T05:08:00Z | B1 | CRITIC → PASSED | Final verdict PASS after clean suite: additive schema, QDA +write only, nav corrected, mutations caught, 203/203. | B1 done |
| 2026-11-19T05:05:00Z | B2 | CRITIC → PASSED | Independent verdict PASS: QMS membership source, no QDA reads, correct columns, optional narrowing, no writes/recursion, full suite 203/203, two mutations caught. Noted get_transfer_services has no production caller yet (B4 will wire). | Unlocks B3 after B1 final |
| 2026-11-19T04:57:00Z | TESTS | STALE MIGRATION → GREEN | Four legacy test files rewritten to QMS-department semantics without weakening coverage; full bench suite 203/203 OK, no production edits. B1/B2 critics dispatched. | Await verdicts; B3 blocked |
| 2026-11-19T04:54:00Z | B2 | BUILDING → CRITIC | Access core + notifications rewritten to QMS department; 22 new tests pass; 4 old test files still ERPNext-model. Test-migration builder dispatched to update semantics without weakening. | Await green suite, then B1/B2 critics |
| 2026-11-19T04:50:00Z | B1 | BUILDING → CRITIC | QMS Department gained members/disabled/optional ERPNext link; QDA nav removed; QDA role now read+write on Departmennt; 10 new tests pass. Full suite red in stale ERPNext-model tests; routed for B2/re-critic. | Await B2; critics batched |
| 2026-11-19T04:46:00Z | B1, B2 | READY → BUILDING | Two builders dispatched in one batch on disjoint files: B1 owns Departmennt schema/nav; B2 owns department_access + notification_scope + tests. No migrate/site/browser/commit. | Await both, then critics |
