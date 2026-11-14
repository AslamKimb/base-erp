# Gauntlet Run Board

## Summary
- Goal: `D:\Base ERP` is a Docker-Compose stack that, from a fresh checkout, builds a Frappe v16 bench inside a bind-mounted directory and serves site `base-erp.localhost` with frappe, erpnext, hrms, uganda_compliance, visitormanagement, ask_alyf and qms installed, including the QMS queue dashboard.
- Quality bar:
  - C1 Static: every tracked file is consistent (`docker compose config -q`, JSON parses, `bash -n` clean, LF endings, no secrets committed).
  - C2 Images: `dev/prepare.ps1` verifies the three pinned digests, tags them, and proves the bench image provides Python 3.14 + Node 24 + bench.
  - C3 Stack: `docker compose up -d` reaches healthy mariadb/redis and a `frappe` container that idles with "bootstrap pending".
  - C4 Bootstrap: `dev/bootstrap.sh` completes: bench init, locked commits, both patches, `pip check`, site creation, 7 apps installed, build + migrate, `.foundation-ready` marker.
  - C5 Runtime: after `restart frappe`, `http://base-erp.localhost:8000/` returns 200 login page, Socket.IO on 9000 answers, `bench --site base-erp.localhost list-apps` lists all 7.
  - C6 Idempotency: a second `bootstrap.sh` run succeeds with no dirty-path refusal and no duplicate install.
  - C7 Docs: README + docs/operations.md commands match the verified reality; backup command produces a restorable archive.
- Overall state: BUILDING
- Current wave: W4 (bootstrap)
- Required modules: 3 / 5
- Active: M4, M5
- Blocked: none
- Whole-system gate: PENDING
- Last update: 2026-11-14T21:20:00Z

## Modules

| ID | Output | Depends on | Quality gate | Owner | Round | Status | Last verdict | Largest gap | Evidence | Next action |
|---|---|---|---|---|---|---:|---|---|---|---|---|
| M1 | `compose.yaml`, `dev/*`, `.env.example`, `.gitignore` | None | C1 | Builder | 1 | CRITIC | Pending independent critic | None yet | `bash -n` OK on both scripts; `versions.json` parses; `sync_apps.py` compiles; `docker compose config -q` exit 0; LF-only verified | Fixed port collision 8000→8001 / 9001 |
| M2 | Pinned images + `.env` | M1 | C2 | Builder | 1 | CRITIC | Pending independent critic | None yet | `prepare.ps1` exit 0: bench image reports Python 3.14.7, Node v24.21.0, bench 5.31.0; 3 digests verified+tagged; `.env` written | Await critic |
| M3 | Running idle stack | M2 | C3 | Builder | 1 | CRITIC | Pending independent critic | None yet | first `up` failed on `127.0.0.1:8000` held by live `educa-frappe-1`; after remap, all 4 containers up, 3 healthy, frappe log: `Base ERP bootstrap pending` | Await critic |
| M4 | Bootstrapped site | M3 | C4, C6 | Builder | 2 | CRITIC | PASS runtime, C6 unproven | No bootstrap idempotency rerun | `list-apps`: frappe 16.56.0, erpnext 16.55.0, hrms 16.53.2, uganda 0.0.1, visitor 2.0.0, ask_alyf 16.7.0; marker present; login API returns `Logged In` / `Administrator` | Rerun bootstrap in a quiet window |
| M5 | Verified runtime + docs | M4 | C5, C7 | Builder | 1 | BUILDING | None | Backup unverified; no bootstrap idempotency rerun | `/` 200; `/login` 200 (title Login); `/assets/frappe/dist/js/frappe-web.bundle...js` 200 1.37 MB; Socket.IO 9001 handshake `sid`; login API `Logged In`, logged user `Administrator`; `/app` → login; `docs/operations.md` written | Backup + rerun |
| M6 | QMS app + queue dashboard | M4 | C4, C5 | Builder | 1 | PASS | PASS (independent critic) | gTTS kept out of pyproject on purpose: 2.3.2 caps click<8.2 vs Frappe Click~=8.4.1; `bootstrap.sh` installs it `--no-deps` | `list-apps` = 7 (qms 0.0.1 main); apps data has qms route; Chrome: 6 tiles, QMS tile click lands on titled *Queue List* page; one private *File* per call (`attached_to_field=audio_file`), auth 200 / guest 403, audio `readyState` 4; free text transfer raises `ValidationError`; empty state renders; patch `51df57bd` applies to the pinned commit, `sync_apps.py` twice → identical status hash `0a3c2abc` | Commit |

## Event Log

| When | Module | Transition | Evidence or decision | Unlocked / next |
|---|---|---|---|---|
| 2026-11-12T21:50Z | — | RESET | Old image-build plan abandoned per user: no custom image, no `frappe_docker` layered build. Deployment = Educa's pattern: digest-pinned `frappe/bench`, bench built at runtime in a bind mount on `D:`. | M1 |
| 2026-11-12T21:50Z | M1 | READY → BUILDING | Board rewritten for new architecture | Static checks |


| 2026-11-12T21:55Z | M1 | BUILDING -> CRITIC | bash -n clean, JSON/py compile clean, docker compose config -q exit 0, LF-only confirmed | Critic queued |
| 2026-11-12T21:56Z | - | DECISION | Host 8000/9000 held by live educa-frappe-1; Base ERP moved to 8001->8000 and 9001->9001 with global socketio_port=9001 | M1 fixed |
| 2026-11-12T21:57Z | M2 | BUILDING -> CRITIC | dev/prepare.ps1 exit 0; digest checks, tags, runtime probe Python 3.14.7 / Node v24.21.0 / bench 5.31.0, .env written | M3 unlocked |
| 2026-11-12T21:58Z | M3 | BUILDING -> CRITIC | 4/4 containers up, mariadb and both redis healthy, frappe idle log Base ERP bootstrap pending | M4 unlocked |
| 2026-11-12T22:00Z | M4 | READY -> BUILDING | bootstrap.sh launched as frappe user, log at D:\Base ERP\bootstrap.log | Await completion |
| 2026-11-13T00:45Z | M4 | BUILDING -> FIX | round 1 exit 1 at `pip check`: frappe 16.56.0 has requirement google-auth~=2.48.0, env had 2.62.2 | Diagnose |
| 2026-11-13T00:55Z | M4 | FIX | Root cause: ask_alyf langchain-google-genai 4.5.0 -> google-genai 3.3.0 -> google-auth>=2.56, unsatisfiable against Frappe's <2.49. Chose versions that keep the Google provider: langchain-google-genai 4.3.7 + google-genai 1.68.0 + google-auth 2.48.0; `uv pip install --dry-run` confirms | Round 2 |
| 2026-11-13T01:00Z | M4 | FIX -> BUILDING | `dev/constraints.txt` + `UV_CONSTRAINT` in bootstrap; `.local/resume.sh` replays the remaining steps (constrained install, pip check, new-site, apps, build, migrate) | Await completion |
| 2026-11-13T06:31Z | — | NOTE | Harness restart cancelled the exec client but the in-container job had already printed `RESUME_OK`; container restart then found the marker and started `bench start` | Verify |
| 2026-11-13T06:42Z | M4 | BUILDING -> PASS | 6 apps listed; `/` 200 after 20.8 s first-hit warmup, `/login` 200 2.0 s; login API `{"message":"Logged In"}` then `get_logged_user` = `Administrator` | M5 |
| 2026-11-13T06:45Z | M5 | BLOCKED -> BUILDING | Assets 200 (1.37 MB bundle), Socket.IO on 9001 answers `sid`, `127.0.0.1:8001` also serves default site; docs note added | Backup + idempotency |
| 2026-11-13T09:13Z | M5 | BUILDING | `bench backup --with-files` succeeded: database 1.2 MiB + config + public/private file tars under `sites/base-erp.localhost/private/backups/` | Idempotency + critic |
| 2026-11-13T12:40Z | M5 | FIX | User hit `(1020, "Record has changed since last read in table 'tabSessions'")` after login. Cause: MariaDB 11.8 defaults `innodb_snapshot_isolation=ON`, so overlapping session updates raise ER_CHECKREAD. Fix: `--innodb-snapshot-isolation=OFF` in compose command; mariadb recreated, frappe restarted, `@@innodb_snapshot_isolation` = 0 | Verify |
| 2026-11-13T12:48Z | M5 | FIX -> BUILDING | 24 concurrent `/desk` requests on one session: 24× 200; fresh login + `/desk` 200; no 1020 in container logs | Idempotency + critic |
| 2026-11-13T15:25Z | M5 | FIX | Host-reboot symptom: `Up` while site answered only after ~4 min. Causes: Compose health conditions do not re-apply on engine restart, and the dev reloader imported the app twice on a slow bind mount. Fixes: `start.sh` waits for mariadb/redis and exits for Docker retry; frappe healthcheck probes `/api/method/ping`; Procfile web runs `bench serve --noreload` | Verify |
| 2026-11-13T15:32Z | M5 | FIX -> BUILDING | Healthy 73 s after recreate. Simulated late deps: stopped mariadb+redis, restarted frappe (status `starting`, no web), started deps -> healthy 42 s later, `/` 200. Docker Desktop AutoStart is off on this machine, documented | Idempotency + critic |
| 2026-11-13T16:05Z | M5 | DIAG | "Site not loading" reproduced from a clean Chrome profile and NOT reproduced: `--dump-dom` at `http://base-erp.localhost:8001/login` yields `<title>Login</title>`, screenshot renders the full sign-in form. Server `/` = 200 from `127.0.0.1:8001` and `base-erp.localhost:8001` (remote_ip 127.0.0.1), no proxy configured, no hosts override, nothing on :80 | Need user's exact URL/error |
| 2026-11-13T16:12Z | M5 | FIX | Likely user error: bare `http://base-erp.localhost` had no listener on port 80. Port 80 was free, so added `127.0.0.1:80:8000`. Verified: compose recreated, frappe healthy 52 s, `curl http://base-erp.localhost/` = 200, clean-Chrome screenshot of bare URL renders login page | Critic |
| 2026-11-14T07:45Z | M5 | REPRO | Real `docker desktop restart`: engine up 9 s, frappe healthy 81 s, **host** 200 only at 117 s. `bench execute frappe.ping` warm takes 14 s over the bind mount (2.6 s CPU) — app import, not the database, is the boot cost. Health turns green 36 s before the host port serves | Optimise boot |
| 2026-11-14T10:30Z | M5 | FIX | Removed `watch` from Procfile (bootstrap + live): esbuild watcher competed with the web import on the same mount. Same test now: healthy 61 s, host 200 at **70 s**; container restart 51 s | Verify autostart |
| 2026-11-14T10:52Z | M5 | FIX | Added `dev/autostart.ps1` + `dev/register-autostart.ps1` + scheduled task `BaseERP Autostart` (AtLogOn): starts Docker Desktop when absent, waits for engine, `compose up -d`, polls the host URL, logs to `.local\autostart.log`. Task exit code 0, "site ready after 10s" on an already-up stack | Reboot test |
| 2026-11-14T10:54Z | M5 | VERIFY | `docker desktop restart` then task run: engine up 10:53:34, host 200 10:54:16 (42 s). Logon auto-start replaces Docker Desktop's AutoStart=False | Critic |
| 2026-11-14T13:20Z | M6 | SCOPE | User added `lijsamuael/qms` (main only) as the seventh app. Lock pins commit 353b7f3 + `dev/patches/qms-v16.patch`; no custom image, same pattern as the rest | Patch |
| 2026-11-14T15:10Z | M6 | FIX | qms pins `gTTS==2.3.2`, whose `click<8.2` cap contradicts Frappe's `Click~=8.4.1`; patch drops the dep, bootstrap installs gTTS `--no-deps`, `pip check` tolerates only that line. Also `order_by="FIELD(...)"` rejected by v16 → plain order + Python rank | Install |
| 2026-11-14T18:40Z | M6 | FIX | `install-app qms` OK but dashboard blank: v16 evals `<page>.js` itself and the `page_js` hook appended a second copy after it, breaking page construction. Disabled hook, moved the logic into the page script, shipped page html/css, dropped the full-screen website stylesheet | Render |
| 2026-11-14T20:00Z | M6 | FIX | Workspace *Queue List* shortcut pointed at the *Queue Call* list (and qms has no app tile); changed to `type: Page`, `link_to: queue_dashboard`, `migrate` applied | Click test |
| 2026-11-14T21:20Z | M6 | PASS | Clicked the workspace shortcut: route `queue_dashboard`, page rendered with 3 ticket rows and styles; test data removed, empty state renders; `sync_apps.py` twice → identical qms status hash; `list-apps` = 7; `bash -n` clean | Docs + commit |
| 2026-11-14T21:05Z | M6 | REPRO | Probe on the pinned tree: `frappe.apps.get_apps()` omitted qms; a valid transfer moved the ticket but free text raised `LinkValidationError`; `call()` wrote `/private/files/001.mp3` with zero `File` rows | Three defects confirmed |
| 2026-11-14T21:10Z | M6 | FIX | Added `add_to_apps_screen` + `qms/api/permission.py`; `transfer()` validates *Departmennt* and takes explicit `department`; `queue.py` and `office.py` now use `save_file(..., df="audio_file", is_private=1)` | Build + migrate |
| 2026-11-14T21:20Z | M6 | VERIFY | Apps data: qms route `/desk/queue-management-system/queue_dashboard`; Chrome: 6 tiles, QMS tile visible and click lands on titled *Queue List* page; private mp3 200 / guest 403, audio `readyState` 4; one attached *File*; empty state renders; patch hash `51df57bd`, `sync_apps.py` twice → identical status hash | Independent critic |
| 2026-11-15T00:45Z | M6 | CRITIC | Independent `code-reviewer` verdict PASS on patch `51df57bd` (11 files, `git apply --check` exit 0 on the pinned clone). Largest gap was gTTS missing from pyproject; that is deliberate — gTTS 2.3.2 caps click<8.2 against Frappe Click~=8.4.1, and `bootstrap.sh` installs it `--no-deps` (README documents it), so the suggested restore is rejected. Final browser recheck: tile → dashboard, auth audio 200 / guest 403, `readyState` 4, one attached private *File*; test rows removed (0 queues, 0 calls, 0 departments, 0 qms Files) | Commit |
