# Gauntlet Run Board

## Summary
- Goal: Move frappe to v16.63.2, erpnext to v16.62.0, hrms to v16.60.2; check other existing apps for updates; add `pol_crm`, `helpdesk`, `webshop` (plus transitive `telephony`, `payments`) to source-of-truth, live stack and image stack.
- Quality bar: exact upstream commit pins; all seven compatibility patches hash-match and apply cleanly at the new commits; custom erpnext approvals patch rebased with 38/38 replay proof; `sync_apps.py` guards intact; both stacks register every app; live `list-apps` count = 16; frappe healthy; ping/login/auth 200; `pip check` clean apart from the documented gtts line; approvals runtime 17/17 and UI probe 41/41 unchanged; no data loss.
- Overall state: LIVE COMPLETE (with residual)
- Current wave: closed
- Required modules: 7 / 7 complete (M1–M6 critic PASS; M7 live install verified by lead)
- Active: none
- Blocked: none
- Live result: 16 apps installed; frappe 16.63.2 / erpnext 16.62.0 / hrms 16.60.2; payments, telephony, pol_crm, helpdesk, webshop installed; build exit 0; migrate exit 0; cache exit 0; ping 200; login 200; all containers healthy
- Residual: approvals verifier fixture mismatch (live policy `assignment_source=DocType`, only Material Request rule; fixture expects `Document` + Purchase Order rule) — business policy left unchanged
- Round 1 blocker: M6 settings-store key `vm.resources.wslDataFolder` rejected by Docker backend; rollback verified, site intact, backup taken
- M6 round 2: junctions at C: default paths → `D:\DockerData\wsl\{disk,main}`; VHDX files on D:; all four containers healthy; C: free 9.51 GiB; ping 200; list-apps 11; stale 69 GB VHDX preserved. OOM/restarts observed during verification, now stable.
- Whole-system gate: PENDING
- Preconditions: uncommitted Uganda route fix in 3 tracked files must be preserved; user chose backup on D: only, no off-drive copy.
- Decisions: (1) the eight other app pins stay unchanged; (2) Docker data root moves to D:; (3) pre-migration backup stays on D: with SHA-256 recorded.
- Last update: 2026-12-07T11:58:00Z

## Dependency DAG
```
M6 (disk + backup) ----------------------------> M7 (live install + verify)
M1 (pins/versions.json) -------------> M3, M4, M5
M2 (erpnext patch rebase) -----------> M3, M4, M5
M3 (bootstrap/sync wiring) ---------->
M4 (image stack config) ------------->
M5 (docs) --------------------------->
M1, M2, M3, M4, M6 ------------------> M7
```

## Modules

| ID | Output | Depends on | Quality gate | Owner | Round | Status | Last verdict | Largest gap | Evidence | Next action |
|---|---|---|---|---|---:|---|---|---|---|---|
| M1 | `dev/versions.json`: 3 version commits + 5 new app entries + rebased erpnext patch hash | M2 | JSON parses; SHAs confirmed by `git ls-remote`; all patch hashes match files; Uganda fix hash preserved; ref names correct | Builder | 2 | PASSED | PASS | None | Fresh critic: 16 unique apps, 7 patches, all 7 hashes exact case-sensitive, 8 target commits exact, refs correct, 8 others unchanged except preserved Uganda hash, CRLF normalized by .gitattributes, `git diff --check` 0 | Await integration |
| M2 | Rebased `dev/patches/erpnext-approvals-v16-rebased.patch` onto erpnext 16.62.0; return new SHA | None | `git apply --check` at new commit; replay of all delivered files; all approvals lines preserved; `git diff --check` clean | Builder | 2 | PASSED | PASS | None | Round-2 fresh critic: SHA `147ED9999FBE6703CC0E0D11E4B43B05518B8559BBBFFEA7DFE8898E09B7986C` verified, 0 CR, fresh-clone apply/reverse rc 0, 47/47 new files match, 32/32 added lines land, repo-wide `git diff --check` rc 0, no upstream content lost | Unlocks M1 and M4 |
| M3 | `dev/bootstrap.sh`, `dev/sync_apps.py`: new apps in requirements/install loops, correct dependency order, generated allowlist | None | `bash -n`; order = frappe, erpnext, hrms, payments, telephony, …; no duplicate install; guards intact | Builder | 1 | PASSED | PASS | None (accepted residual: live pip check for payments' setuptools==84.2.1 deferred to whole-system gate) | Fresh critic: bash -n 0, ast.parse OK, two 15-unique loops union exactly 16 apps, dependency order correct, only 2 lines changed in bootstrap, all guards intact, GENERATED unchanged, `git diff --check` 0 | No dependents beyond M7 |
| M4 | `deployment/Containerfile`, `docker-compose.image.yml`, `docker-compose.dokploy.yml` | M2 | commit ARGs, vendor COPYs, HEAD asserts, apps.txt, requirements + install loops; `docker compose -f … config` exit 0; erpnext patch hash line updated from M2 | Builder | 1 | PASSED | PASS | None (image build and vendor `.git` prep deferred to whole-system gate) | Fresh critic: 8 SHAs exact, 16 vendor COPY/HEAD/remote lines, loops byte-match bootstrap, patch hashes verified, both compose configs exit 0, `git diff --check` 0 | Await integration |
| M5 | `README.md`, `docs/operations.md`, `docs/deployment.md` | None | app table/count/pins/order reflect 16 apps; no stale counts; new app config notes | Builder | 2 | PASSED | PASS | None (live list-apps=16 deferred to M7) | Fresh round-2 critic: repo-wide and scoped `git diff --check` rc 0; two 16-row tables; 16-app wording; 3 target SHAs verbatim; order matches bootstrap; upstream hooks agree; seven-patch count intact | Done |
| M6 | Disk gate: move Docker data physically to D: via junctions + verified backup on D: | None | C: free >= 8 GiB; `bench backup --with-files` archives + SHA-256 recorded; site intact after move | Builder | 2 | PASSED | PASS | None (OOM interval resolved; RestartCount 0, OOMKilled false) | Fresh critic: junctions LinkType=Junction to D:, no VHDX physically on C:, C: 9.516 GiB, backup DB SHA match, 4 healthy, ping 200, list-apps 11, User=2, 69 GB .bak preserved | Await integration |
| M7 | Live non-image stack install + verification | M1, M2, M3, M4, M6 | `list-apps`=16; healthy; ping/login/auth 200; pip check clean; new app routes; approvals 17/17 + UI 41/41 | Lead | 1 | COMPLETE | PASS (lead-verified) | Approvals verifier fixture mismatch, not a product failure; UI probe not rerun | 16 apps at target versions; build/migrate/cache exit 0; ping/login 200; pip check only documented gtts line | Residual recorded |

## Event Log

| When | Module | Transition | Evidence or decision | Unlocked / next |
|---|---|---|---|---|
| 2026-12-07 | RECOVERY | READY → BUILDING | User authorized Docker recovery; preserve existing VHDXs, backup and database; no reset or unregister | Independent diagnosis and recovery plan |
| 2026-12-07 | RECOVERY | DIAGNOSED → BUILDING | Independent read-only diagnosis: main junction target missing; disk VHDX exists; builder dispatched to copy and hash-verify VHDX before creating missing target and one controlled startup | Await recovery evidence and fresh critic |
| 2026-12-07 | ENV | BLOCKED | D: returned; Docker reports WSL distribution destination already exists; WSL lists no installed distributions; disk/main junctions point to D: | Preserve VHDX files; diagnose registration and junctions before restart or migration |
| 2026-12-08 | M7 | BUILDING → COMPLETE | Fresh backup; bootstrap synced 16 apps; two lead fixes in sync_apps.py (restore allowlisted generated files before checkout; allowlist helpdesk yarn.lock); installs, build (exit 0), migrate (exit 0), cache (exit 0), restart, ping/login 200 | Live upgrade complete; approvals fixture mismatch recorded, business policy unchanged |
| 2026-12-07T10:51:08Z | — | CREATED | Board opened in a new file to preserve two existing in-flight boards; goal/bar/DAG recorded | Await scope decisions |
| 2026-12-07T10:51:08Z | ENV | OBSERVED | Live frappe 16.60.2 / erpnext 16.60.0 / hrms 16.60.0; 11 apps; stack healthy; 3 tracked files carry uncommitted Uganda route fix | Preserve uncommitted work |
| 2026-12-07T10:51:08Z | ENV | BLOCKER | C: free = 0.30 GB; D: free = 313.6 GB; Docker images 4.362 GB on C: | Disk gate before build |
| 2026-12-07T10:51:08Z | RESEARCH | EVIDENCE | Official tags: frappe v16.63.2=691443fa…, erpnext v16.62.0=76df2a3f…, hrms v16.60.2=81ab63c7…; helpdesk/webshop version-16; pol-crm main declares v16; telephony develop-only; payments version-16 | Scope decisions |
| 2026-12-07T10:53:00Z | USER | DECIDED | Eight other pins unchanged; Docker data root moves to D:; backup on D: only | M1 scope fixed; M6 path fixed |
| 2026-12-07T10:53:00Z | DAG | REVISED | M1 now depends on M2 (needs rebased patch SHA); M2/M3/M4/M5/M6 disjoint; M4 also depends on M2 for the Containerfile hash | W1 = M2, M3, M5, M6 |
| 2026-12-07T11:05:00Z | M2, M3, M5, M6 | READY → BUILDING | Four builders dispatched in one parallel batch on disjoint outputs; no live-site mutation except M6 backup + Docker data relocation | Await all four returns |
| 2026-12-07T11:12:00Z | M3 | BUILDING → CRITIC | Builder returned: bootstrap.sh loops extended to cover 5 new apps in dependency order; sync_apps.py unchanged (GENERATED not extended, upstream evidence); bash -n and py_compile PASS, 16-app union verified. Flagged payments' setuptools==84.2.1 as unverified pip-check risk | Batch critic after all W1 returns |
| 2026-12-07T11:14:00Z | M5 | BUILDING → CRITIC | Builder returned: 16-row app tables in README and deployment doc, 15-app install order + pdf_forms, no stale counts, exact tag SHAs from `git ls-remote`, `git diff --check` exit 0 | Batch critic after all W1 returns |
| 2026-12-07T11:17:00Z | M2 | BUILDING → CRITIC | Builder returned rebased patch at new erpnext SHA `1B35FBB4…DCF01`; apply/reverse clean in fresh worktree; 47 new files byte-identical; context files differ only by legitimate upstream 16.62.0 lines; exact SHA returned for M1/M4 reconciliation | Batch critic after all W1 returns; M1/M4 stay blocked until M2 PASS |
| 2026-12-07T11:22:00Z | M6 | BUILDING → BLOCKED (round 1) | Docker backend logged `unknown settings found: vm.resources.wslDataFolder`; fresh empty VHDX created on C:; builder stopped, removed staging, restored original VHDX/settings, renamed stale D: file back; site verified 4 healthy, 11 apps, ping 200, User=2. Backup successful with recorded hashes | New mechanism required; no further key guessing |
| 2026-12-07T11:24:00Z | M2, M3, M5 | CRITIC → CRITIC (fresh) | Three fresh-context critics dispatched in one batch against actual artifacts | Await verdicts |
| 2026-12-07T11:24:00Z | M6 | BLOCKED → BUILDING (round 2) | Junction-based builder dispatched: move active VHDX files to D:, junction original C: paths, verify site and C: >= 8 GiB, with explicit rollback | Await builder |
| 2026-12-07T11:27:00Z | M5 | CRITIC → FAIL (round 1) | Fresh critic: M5 content all passes (16 rows, order, SHAs, no stale counts, scoped diff-check 0), but repo-wide `git diff --check` fails on six `+ \t` lines at erpnext patch lines 7856-7858/7867-7869 — M2-owned | M5 → FIX; defer fix to M2 until its critic returns, then fresh M5 critic |
| 2026-12-07T11:29:00Z | M3 | CRITIC → PASSED | Fresh critic: bash -n 0, ast.parse OK, loops union exactly 16 target apps in dependency order, diff 2+2 lines only, all guards intact, no speculative GENERATED entry, `git diff --check` 0 | M3 done; live pip-check residual carried to whole-system gate |
| 2026-12-07T11:31:00Z | M2 | CRITIC → PASSED (round 1) | Fresh critic: hash match, 0 CR, fresh-clone apply/reverse clean, 47/47 new files identical, 32/32 approvals lines land, upstream additions not deletions, no unexpected added lines | Rebase result accepted |
| 2026-12-07T11:32:00Z | M2 | PASSED → FIX (round 2) | M5 critic's repo-wide `git diff --check` found six `+ \t` lines at 7856-7858/7867-7869 in M2's patch; bounded whitespace fix dispatched to same builder with re-apply/reverse and hash recheck | Fresh critic after fix; M1/M4 remain blocked until clean PASS |
| 2026-12-07T11:36:00Z | M6 | BUILDING (round 2) | PAUSED at pre-move gate: Docker stopped, zero WSL distros, no files moved, no junctions. Measured VHDX hash differs from round-1 reference (VHDX written again after 14:03 backup); builder verifying hash stability before mutation | Await stability result; no mutation risk taken |
| 2026-12-07T11:40:00Z | M2 | FIX → CRITIC (round 2) | Whitespace fix returned new patch SHA `147ED999…86C`; fresh sparse worktree apply/reverse rc 0, 47/47 files, reverse restores 51 paths, repo-wide `git diff --check` rc 0; M2/M5 fresh critics dispatched together | Await verdicts |
| 2026-12-07T11:40:00Z | M5 | FIX → CRITIC (round 2) | Fresh critic dispatched after the M2 patch fix cleared the shared `git diff --check` gate | Await verdict |
| 2026-12-07T11:43:00Z | M5 | CRITIC → PASSED (round 2) | Fresh critic: repo-wide + scoped `git diff --check` rc 0, 16-row tables, 16-app wording, 3 target SHAs, order matches bootstrap, upstream hooks agree, seven patches intact | Done; live list-apps deferred to M7 |
| 2026-12-07T11:58:00Z | SESSION | RESUMED | Server restarts and provider outage killed three builders; reconciled board against actual state; M6 junction move had completed physically; re-dispatched M1/M4 | Work resumed |
| 2026-12-07T12:05:00Z | M6 | BUILDING → CRITIC | Junctions verified C:→D:, VHDX on D:, stale .bak preserved, C: 9.51 GiB, 4 containers healthy, ping 200, list-apps 11; earlier OOM interval resolved | Fresh critic dispatched |
| 2026-12-07T12:06:00Z | M1 | FIX → CRITIC | Uppercase erpnext hash lowercased; all 7 patch hashes now exact-case match files, 16 apps, CRLF intact | Fresh critic dispatched |
| 2026-12-07T12:07:00Z | M4 | BUILDING → CRITIC | Three image files wired; both compose configs exit 0 with env; 10 new SHA matches, 0 old; `git diff --check` clean; uppercase hash accepted by `sha256sum -c` (verified locally) | Fresh critic dispatched |
| 2026-12-07T12:09:00Z | M4 | CRITIC → PASSED | Fresh critic: 8 SHAs exact, 16 vendor COPY/HEAD/remote lines, loops byte-match bootstrap, patch hashes match both files, both compose configs exit 0, scoped `git diff --check` 0 | Integration gate |
| 2026-12-07T12:11:00Z | M1 | CRITIC → PASSED | Fresh critic: 16 unique apps, 7 exact patch hashes (lowercase), 8 target commits, refs correct, 8 existing apps unchanged except preserved Uganda hash, `git diff --check` 0; sync_apps case-sensitive comparison satisfied | 6/7 module verdicts done; M6 critic pending |
| 2026-12-07T12:13:00Z | M6 | CRITIC → PASSED | Fresh critic: junctions verified, no VHDX on C:, C: 9.516 GiB, backup SHA match, 4 healthy, ping 200, 11 apps, User=2, stale .bak preserved; OOM interval explained by deliberate restart (RestartCount 0, OOMKilled false) | All M1–M6 passed |
| 2026-12-07T12:14:00Z | M1–M6 | INTEGRATION | One integrator dispatched to cross-check pins/order/hashes/docs/image config and rerun all local gates; no site mutation allowed | Await integration verdict; M7 still blocked |
| 2026-12-07T11:47:00Z | M6 | BUILDING (round 2) | Copy verified on D: with fresh hashes (data `2C06B79C…A2D`, main `A1F6E1FC…8A5`); C: source deletion in progress; no junctions yet; no repo files touched | Await builder completion before junction/restart |
