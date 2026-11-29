# Gauntlet — add expense_claudion

Goal: add `ERPGulf/expense_claudion` (main @ 512179585ca8e4baa54ed0d272b2f00d63c5973d) as the 11th app in both deployment stacks, with a SHA-256-locked Desk patch (tile, logo, workspace, sidebar), installed on the live non-image site and verified in a real browser.

Bar:
- C1 patch applies cleanly to the pinned upstream commit; hash locked in versions.json and Containerfile.
- C2 both deployment configs install the app; counts 11 apps / 7 patches; docs accurate.
- C3 live site: 11 apps, app tile with real logo, workspace + sidebar with semantic icons, health 200.
- C4 rendered Chromium verification and independent whole-system critic PASS.

| Task | Prereq | Owner / round | State | Criterion | Next |
|---|---|---|---|---|---|
| M1 Desk patch | none | lead / 1 | BUILDING | C1 | hash + apply check |
| M2 Config + docs | M1 hash | builder / 1 | READY | C2 | dispatch after M1 |
| M3 Live deploy | M1 + M2 | lead / 2 | READY | C3 | backup first |
| M4 Visual + critic | M3 | critic / 3 | READY | C4 | final gate |

Overall: COMPLETE
- Gate: whole-system PASS
- Apps: 11 installed / 11 sources pinned
- Patches: 7 locked / 7 applied / 7 checksums
- Visual: PASS (app launcher tile + Expenses workspace sidebar)
- Image build: not run (config only; 3 vendor clones still required)
| Timestamp | Event | State | Evidence | Next |
|---|---|---|---|---|
| 2026-11-29T12:20:00Z | Goal locked | SETUP | upstream SHA + MIT + single branch verified | build patch |
| 2026-11-29T12:32:00Z | M1 | PASSED | patch applies cleanly to pinned SHA; 4 paths, 214 insertions; sha256 00e4a1fd… | config builder |
| 2026-11-29T17:25:00Z | M2 | BUILDING → PROOF | 8 files, valid JSON, 11 apps / 7 patches; lead fixed 3 wording/style issues | independent critic |
| 2026-11-29T17:25:27Z | BACKUP | PASSED | 20261129_172520 with files: db 1.4 MiB, config 464 B, files 10 KiB each | live deploy |
| 2026-11-29T17:32:00Z | M2 | CRITIC FAIL → FIX → CRITIC | operations.md omitted app name; added bounded paragraph; diff-check 0, no stale wording | fresh critic |
| 2026-11-29T18:10:00Z | M3 | PASSED | backup; sync fix (reset index + posawesome yarn.lock); SHA pinned; patch applied; install-app; build; migrate; 11 apps; logo 200; Sidebar 7 items; browser tile + icons | integration |
| 2026-11-29T18:15:00Z | M4 | VISUAL PASSED | CDP: Apps menu tile 128px logo, /desk/expenses sidebar use hrefs house/receipt-text/list/badge-check/settings-2/settings; screenshots clean | whole-system critic |
| 2026-11-29T18:25:00Z | M2 | INTEGRATION PASS | hashes/counts/loops coherent, 11 apps, 7/7 reverse-clean, DB/logo/HTTP good; trailing scan shell killed | whole-system critic |
| 2026-11-29T18:35:00Z | WHOLE | CRITIC → PASSED | independent hash + compose + DB + browser check: 9 tiles incl. Expenses with 128px logo, 7 sidebar icons, 11 apps, no logic edits | Run complete |
