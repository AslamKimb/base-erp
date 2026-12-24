# Gauntlet Run Board

## Summary
- Goal: Per-term reports for new student Brian Mugisha via UI (Term 1/2/3 each showing own HW/BOT/AoI/EOT), print table wraps cleanly, forms multi-column, sidebar/workspace cover all DocTypes, Student hub to see assessments+reports, dynamic absence rules with settings toggle, browser E2E, PDFs like sample
- Quality bar: C1 Term1/2/3 PDFs show only that term's details + prior finals chain from published prior reports; C2 no print column merging; C3 layouts + navigation + hub; C4 dynamic absence; C5 browser UI E2E incl paste dialog; C6 full test suite green
- Overall state: COMPLETE
- Current wave: final
- Required modules: 5 / 5
- Active: none
- Blocked: none
- Whole-system gate: PASS (critic round 2; browser verify of TR-0327 view done by lead)
- Last update: 2026-12-24T22:45:00+03:00

## Modules

| ID | Output | Depends on | Quality gate | Owner | Round | Status | Last verdict | Largest gap | Evidence | Next action |
|---|---|---|---|---|---:|---|---|---|---|---|
| M1 | prior-report finals + print wrap/filter | None | C1,C2 | Builder | 1 | PASSED | PASS | colgroup 101% cosmetic | 24 tests | None |
| M2 | form layouts + sidebar/workspace + hub + picker + guide | None | C3 | Builder | 1 | PASSED | PASS | minor guide wording | sidebar 58 items; tests 8/8 | None |
| M4 | dynamic absence + settings + hide-empty print | None | C4 | Builder | 1 | PASSED | PASS | Projects/Turkish shared guard | 31 calc + 33 site tests | None |
| M3 | Brian E2E: UI marks paste + submit, topics, TR-0327/28/29 publish | M1,M2,M4 | C1,C5 | Lead | 2 | PASSED | PASS | None | 42 site tests; 3 published PDFs verified | None |
| M5 | Whole-system final verification | M3 | C1-C6 | Critic | 2 | PASSED | PASS | browser clicks not part of critic | Ran 42 tests OK; PDFs/hashes/DB verified | None |

## Deliverables
- docs/junior-school-reports.md, docs/junior-school-reports-user-guide.md
- docs/e2e-light-academy/ (issued PDFs TR-0327/28/29, Yahya/Aisha PDFs, screenshots, dataset, seed script)

## Event Log

| When | Module | Transition | Evidence or decision | Unlocked / next |
|---|---|---|---|---|
| 2026-12-24T13:49:15+03:00 | — | Wave1 created | New requirements: print wrap, per-term reports, UI layouts/nav, dynamic absence, hub | M1+M2 dispatch |
| 2026-12-24T14:55+03:00 | M1 | PASSED | prior-report chaining test 79.05, filter 23/55/86, 24 tests OK | M4 |
| 2026-12-24T15:05+03:00 | M2 | PASSED | layouts + sidebar 58 items + hub; critic PASS | integration |
| 2026-12-24T16:10+03:00 | M4 | PASSED | 31 calc + 33 site; settings default Exclude; critic PASS | M3 |
| 2026-12-24T16:30+03:00 | Lead | FIX | logo missing in PDFs -> jinja hook report_branding.image_data_uri + template; prior-report fingerprint uses source_hash (not modified) | re-render |
| 2026-12-24T16:40+03:00 | Lead | UI FIX | assessment_result_tool.js Dialog primary_label -> primary_action_label + primary_action ("Save Marks" rendered raw JS before) | rebuild assets |
| 2026-12-24T17:00+03:00 | Lead | E2E | Brian created (EDU-STU-2026-00011, 261080); 36 ARs pasted via UI paste dialog + submitted via UI; 84 topic scores; TR-0327/28/29 created/submitted/approved/published via UI | PDFs |
| 2026-12-24T17:20+03:00 | Lead | FIX | Subject availability Check fields + dynamic hidden prior-term columns; DefaultValue company default fixed; Brian avatar added | re-render |
| 2026-12-24T20:10+03:00 | Critic | FAIL rc1 | TR-0327 flags 0 (console rebuild uncommitted); publish rendered before published_by/issued_on | Fix |
| 2026-12-24T20:55+03:00 | Lead | FIX | publish_report sets issued_on/published_by/published_on before render; comments block condition includes approval fields; None guards; TR-0327 backfilled; issued PDFs regenerated; 42 tests OK | Re-audit |
| 2026-12-24T22:40+03:00 | M5 | CRITIC -> PASSED | Round2: 42 site + 31 calc + 9 parse tests OK; 3 issued PDFs verified (logo, photo, columns, summary, metadata, snapshot hashes) | None |
| 2026-12-24T22:42+03:00 | Lead | VISUAL | Inbuilt browser: Junior Report View TR-0327 shows summary 2.61/81.08, rows, no prior columns; deliverables moved to docs/e2e-light-academy/ | Complete |
