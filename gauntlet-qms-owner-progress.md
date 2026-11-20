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

## Department-First Wave (DF2) — user requested Service removal + operations view

Goal: remove Service from QMS operations; QMS Department owns queue, Office, admission policy and membership. Dedicated Department Queues operations Page; Queue Department Access canonical membership view; Queue Display preserved; all QMS DocTypes discoverable; no contradictory authority.

Bar B1–B6:
- DF2-A backend department-first: no runtime Service dependency for normal paths; atomic calls; capability semantics; membership admin gate; visitor admission from department; unique reference and Office in audio/print.
- DF2-B navigation/UI: sidebar/workspace corrected, new Department Queues + Department Access Pages, Queue Display preserved, responsive and capability-aware controls.
- DF2-C VMS integration: Visitor Pass queue entry selects register-capable department; VMS hospitality services untouched.
- DF2-D migration/preflight: additive idempotent data migration, conflict report/block, backup verified before live migrate.
- DF2-E tests + delivery: full suite, new mutation-sensitive tests, LF patch/hash/replay for qms and visitor, clean install sanity.
- DF2-F live: backup, migrate, two-user proof, UI visual proof, commit/push.

DAG: `DF2-A || DF2-B || DF2-C || DF2-D -> DF2-E -> INTEGRATION -> WHOLE-SYSTEM -> DF2-F`

| ID | Output | Depends on | Quality gate | Owner | Round | Status | Evidence | Next action |
|---|---|---|---|---|---:|---|---|---|
| DF2-A | Backend department-first | None | code + focused tests; no service in normal path; atomic call; capability gates | Builder A | 2 | PASSED | 13 files; re-critic PASS after transfer-only + terminal-state fixes; py_compile/JSON/LF OK | Done |
| DF2-B | Navigation + two new Pages + display update | Frozen API contract | page JSON/JS/CSS; capability-aware; visual-ready | Builder B | 2 | PASSED | 21 files; re-critic PASS after Start-on-Skipped fix; JSON/JS/LF OK | Done |
| DF2-C | VMS queue-button department selector | Frozen API contract | visitor patch + lock | Builder C | 1 | PASSED | single file; critic PASS; node --check OK | Done |
| DF2-D | Migration, preflight, Page access patch | Backend schema contract | idempotent, conflict-safe, backup gate | Builder D | 2 | PASSED | 4 files; re-critic PASS after field-aware explicitness fix; py_compile/simulation OK | Done |
| DF2-E | Tests + patch delivery | A–D | all green, replay/hash | Builder E | 2 | PASSED | 240/240 OK; qms patch 104 files sha f09f35b8... 0 CRLF replay 104/104; visitor 25/25 sha 01f1c042...; all locks match | Done |
| DF2-F | Live migrate + proof + push | E + critics | backup, migrate, 2-user, visual, push | Lead | 3 | PASSED* | backup 4/4; migrate clean; schema/Page roles verified; live proof 18/18, fixtures cleaned; ping 200; browser visual BLOCKED at login (no admin password), reported UNVERIFIED | Commit/push; visual residual disclosed |

### DF2 decisions (locked)
- D-9 Service is historical/read-only; normal queue operations never require it.
- D-10 Capabilities: view base; register/operate/transfer imply view; transfer does not require operate; administer implies all and gates membership/settings edits from persisted pre-change state.
- D-11 Skipped tickets require explicit Requeue to Waiting; no direct Skipped→Being Served.
- D-12 Public reference is Queue.name plus assigned Office; short daily ticket number secondary.
- D-13 Department Queues and Queue Department Access are separate Pages; existing queue_dashboard is Queue Display.
- D-14 One shared waiting line per department; old Service-specific Office pools merge intentionally.
- D-15 Conflicting admission/ERP settings block migration until explicitly resolved; history never rewritten.

## Display Scope Wave (DS) — user reported unselectable Department and requested scoped displays

| ID | Output | Depends on | Quality gate | Owner | Round | Status | Evidence | Next action |
|---|---|---|---|---|---:|---|---|---|
| DS-A | Queue Display Screen + child DocTypes, display API, sidebar item + patch, tests | None | server-scoped departments/calls; no PII; invalid key denied | Builder A | 2 | PASSED | 13/13 focused tests; critic PASS after dedup + office-scope fix | Done |
| DS-B | Queue form editable Department picker | None | single option auto-select; no read-only blank field | Builder B | 3 | PASSED | node --check; critic PASS after removing server-owned writes and async error fixes | Done |
| DS-C | Public Queue Display two-column layout + scoped polling + speech announcements | DS-A contract | 5s poll, department-scoped calls, Enable Sound, no CDN | Builder C | 1 | PASSED | static critic PASS 15/15; runtime visual pending DS-E | Done |
| DS-D | Stop staff/department realtime audio | None | no `queue_call_audio` publication; tests updated | Builder D | 2 | PASSED | no active publish/listen; re-critic PASS; suite 253/253 | Done |
| DS-E | Integrate + suite + patch delivery + migrate + live proof | A–D | green tests, replay/hash, backup, migrate, UI proof | Lead | 2 | PASSED | suite 253/253; patch 116 files sha 38c8dc84... replay 116/116; backup 4/4; migrate clean (after Docker restart + touched_tables fix); ping 200; general display 200; live ownership 18/18; display scope 6/6; visual render no errors | Commit/push |

DAG: `DS-A || DS-B || DS-C || DS-D -> DS-E`

Decisions: each display has multiple QMS departments; one department list controls visible queues AND announcements. General display shows all active queues and no speech. No separate floor module. Public screen key is the display capability. Browser speech replaces private audio files; Enable Sound required.

| 2026-11-19T18:50:00Z | DS-E | LIVE + VISUAL GATE PASSED | Migrate clean after Docker Desktop restart + recreating touched_tables.json; schema + sidebar verified; ping 200; general display API 200 (general=1, no calls); live ownership proof 18/18; display-scope proof 6/6 (2 screens scoped to own departments, invalid key denied, general no calls); public /queue_dashboard rendered with no console errors, correct panels/welcome/video/Enable Sound, responsive stacking at 1000px. Fixtures cleaned. | Commit/push |
| 2026-11-19T17:51:20Z | DS | BACKUP VERIFIED | backup 20261119_175110 copied off D: 4/4 SHA-256 match | Safe to migrate |

## App Upgrade Wave (UP) — add pdf_forms + update frappe/erpnext/hrms to latest version-16

| ID | Output | Depends on | Quality gate | Owner | Round | Status | Evidence | Next action |
|---|---|---|---|---|---:|---|---|---|
| UP-0 | Backup before upgrade | None | copied off D: 4/4 hash match | Lead | 1 | PASSED | 20261119_230752 copied, 4/4 SHA match | Done |
| UP-A | Rebase ERPNext approvals patch to new head 886ab6ae | None | applies clean + reverse + 47 new files byte-identical | Builder A | 1 | BUILDING | 47 new files apply; 4 context hunks conflict | Await rebase builder |
| UP-B | Add poppler-utils to start.sh; install in container | None | pdftoppm present; start.sh installs on boot | Lead | 1 | PASSED | installed in container; start.sh updated | Done |
| UP-C | Update versions.json (new commits, rebased patch hash, add pdf_forms) | UP-A | all locks match; fresh clone applies | Lead | 2 | BLOCKED | none | Await UP-A |
| UP-D | Install pdf_forms app + deps, checkout new commits, apply patch, migrate | UP-C | apps installed, migrate clean, ping 200 | Lead | 2 | PASSED | all 8 apps at pinned commits; frappe 16.60.2/erpnext 16.60.0/hrms 16.60.0/pdf_forms 0.0.1; migrate clean; ping 200; QMS 253/253; pdf_forms smoke 5/5 | Done |
| UP-E | Verify + commit + push | UP-D | tests, replay, live checks, git sync | Lead | 3 | PASSED | patch replay 116/116 + 25/25; all locks match; fresh clone verified 8 apps; pushed f19236f; clean tree | Done |
| UP-F | Clean up + prune the repo | UP-E completed | user instruction; no user work destroyed | Lead | 4 | PASSED | git worktree prune (no stale), reflog expire, git gc --prune=now --aggressive; clean tree; HEAD==origin/main | Done |

DAG: `UP-0 done; UP-A || UP-B -> UP-C -> UP-D -> UP-E`

Upstream heads: frappe 2df0425571, erpnext 886ab6ae18, hrms 1b2d7e034. pdf_forms: github.com/frappe/pdf_forms develop @ 81c584ed (no version-16 branch; pyproject requires frappe >=16,<18). New ERPNext head does NOT natively include approvals (our earlier read was wrong — live working tree had the patch applied).

## Event Log

| When | Module | Transition | Evidence or decision | Unlocked / next |
|---|---|---|---|---|
| 2026-11-19T04:43:13Z | — | CREATED | Approved ownership correction; frozen contract recorded; no writes to bench/site | B1, B2 READY |
| 2026-11-19T15:30:00Z | DF2-F | LIVE GATE DONE | Preflight OK; migrate clean (no errors); new columns + 3 Pages + roles verified; cache cleared; ping 200; two-user live proof 18/18 with baseline restored; browser visual BLOCKED at login wall (admin password unavailable) and reported UNVERIFIED. Patch f09f35b8..., replay 104/104; visitor 01f1c042..., replay 25/25. | Commit/push |
| 2026-11-19T14:45:11Z | DF2-F | BACKUP GATE VERIFIED | `bench --site base-erp.localhost backup --with-files` produced 20261119_144455; database/public/private/config copied to `C:\Users\user\AppData\Local\Temp\opencode\base-erp-backup-20261119-df2`; source and copy SHA-256 matched 4/4. | Safe to migrate after code gates |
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
