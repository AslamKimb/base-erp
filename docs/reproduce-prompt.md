# Reproduce prompt

Copy everything inside the block below into a fresh agent session.

```text
# Build the Base ERP stack (Frappe v16, Docker Compose, Windows)

Reproduce the verified stack at D:\Base ERP into <TARGET> (default D:\Base ERP).
Work only in PowerShell + Docker Desktop. Do not ask questions that this brief answers.

## Source of truth
Clone https://github.com/AslamKimb/base-erp (private; gh auth must be active) into
<TARGET>, default D:\Base ERP. Never copy or commit .env, .local/, *.log.
Do not rebuild images, rename the site/project, bump versions, or "simplify" the scripts.
The scripts hardcode /workspace/base-erp; if <TARGET> is not D:\Base ERP, update that path
everywhere first. If the clone is unavailable, stop and ask for the archive instead of
improvising the files.

## Fixed facts (do not change without a written reason)
- Apps: frappe 2df0425 (version-16), erpnext 886ab6a (version-16; + rebased patch sha256
  901ab352), hrms 1b2d7e0 (version-16), uganda_compliance 97f4bf0 (+ patch sha256
  5044eb6d), visitormanagement ce8f747 (+ patch sha256 01f1c042), ask_alyf 8cc9db0,
  pdf_forms 81c584e (develop; upstream, no local patch), qms 353b7f3 (main only; + patch
  sha256 38c8dc84). dev/versions.json is the lock; it fails closed when an upstream branch
  tip moved. If that happens, review the new commits, update the lock, re-check that all
  patches still apply, then rerun. Never bypass the lock.
- Images by digest only: frappe/bench 8fbe4c1c..., mariadb de4cf325..., redis ca0acbb1...
  No Dockerfile, no image build, no :latest.
- Bench lives in <TARGET>\.local\bench, bind-mounted to /home/frappe/benches. Docker
  volumes database/queue stay on C:. Never move Docker's data root.
- Site base-erp.localhost. Host ports 80->8000, 8001->8000 and 9001->9001, because
  8000/9000 belong to the Educa stack on this machine. Port 80 exists so the bare name
  http://base-erp.localhost works without a port; nothing else may claim port 80.
  Bench global socketio_port=9001.
- MariaDB runs with --innodb-snapshot-isolation=OFF. MariaDB 11.8 defaults it ON,
  which turns overlapping writes into (1020) "Record has changed since last read"
  on tabSessions after login.
- dev/bootstrap.sh exports UV_CONSTRAINT=<TARGET>/dev/constraints.txt. It pins
  google-auth~=2.48.0, google-genai<1.69, langchain-google-genai<4.4. Without it,
  pip check dies on frappe's google-auth pin vs ask_alyf's google-genai floor.
- The Uganda patch must be applied before requirements: Pillow>=13,<14,
  numpy>=2.3,<3, pyopenssl>=26.4,<27, plus an EFRIS scheduler guard.
- The QMS patch must be applied before requirements, and gTTS installed separately:
  `uv pip install --no-deps gTTS==2.3.2` (its `click<8.2` cap contradicts Frappe's
  `Click~=8.4.1` and is unused). `pip check` must tolerate only that one gtts/click line.
- The Visitor Management patch ships one `Sidebar` JSON for each of the app's modules
  (Visitor Management, Conference Room) and changes nothing else: no requirements, no code.
- Install order: erpnext -> hrms -> uganda_compliance -> visitormanagement -> ask_alyf -> qms.
- .sh and patch files must have LF endings. Run bench commands as the frappe user.
- dev/start.sh waits for mariadb:3306, redis-cache:6379 and redis-queue:6379 before
  bench start, and exits so Docker retries if they never arrive. The frappe healthcheck
  probes /api/method/ping with the site Host header. Do not remove either: after a host
  reboot, Compose health conditions do not re-apply on their own.

## Run, in order
1. .\dev\prepare.ps1
   Verifies the three digests, tags them, probes the bench image (Python 3.14, Node 24,
   bench 5.31), writes .env. Needs >=12 GiB on the target drive; >=6 GiB on C: only if
   images are not cached.
2. docker compose up -d
   Wait for mariadb and both redis services to be healthy. The frappe log must say
   "bootstrap pending"; it intentionally idles.
3. docker compose exec -T --user frappe frappe bash /workspace/base-erp/dev/bootstrap.sh
   Long (20-120 min). Run it with output to a log, never interrupt it, never edit a
   script while it runs. Re-running is supported; on failure fix the cause and rerun.
4. docker compose restart frappe
   Only after the script prints "Bootstrap complete".
5. Register the sign-in task (Docker Desktop's own auto-start is off on this machine):
   powershell -NoProfile -ExecutionPolicy Bypass -File dev\register-autostart.ps1
   It creates "BaseERP Autostart", which starts Docker Desktop, runs docker compose up -d,
   and polls http://base-erp.localhost/ until it answers. Nothing else starts the stack.

## Do not
- Touch the Educa containers, volumes, images, or any other Compose project.
- Recreate an existing site, delete .local/bench, or delete volumes.
- Serve this stack on 8000/9000.
- Claim success without command output.

## Done means all true
- docker compose ps: mariadb, redis-cache, redis-queue healthy; frappe Up (healthy).
- bench --site base-erp.localhost list-apps lists exactly 7 apps.
- GET /desk as a logged-in user shows the **Queue Management System** tile, and its link
  goes to /desk/queue-management-system/queue_dashboard.
- GET /desk/queue-management-system/queue_dashboard as a logged-in user returns 200 and a
  Desk page titled "Queue List"; its HTML/CSS/JS assets return 200.
- Boot reports the three module sidebars as shipped (`computed: 0`), and the Queue Management
  System tile on the apps screen draws /assets/qms/images/qms-logo.svg.
- A Queue Call's audio_file is a private File attached to that Queue Call: one File row,
  GET of its URL returns 200 for a logged-in user and 403 for a guest.
- Free text passed to the QMS transfer action raises ValidationError; a real Department name
  moves the ticket.
- curl --resolve 'base-erp.localhost:80:127.0.0.1' returns 200 for / and /login;
  one /assets/frappe/dist/js/*.js returns 200.
- POST /api/method/login (Administrator, ERP_ADMIN_PASSWORD) returns "Logged In";
  get_logged_user returns Administrator.
- 24 parallel GET /desk on one session return 24x 200 and the logs show no (1020).
- GET http://127.0.0.1:9001/socket.io/?EIO=4&transport=polling returns a sid.
- bench backup --with-files creates database, config and file archives.
- No CRLF in dev/*.sh or dev/patches/*.patch.

Report every check with the command and its result. On failure, fix the root cause and
rerun from the failed step; do not skip verification or disable a check.
```
