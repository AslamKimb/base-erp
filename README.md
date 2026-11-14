# Base ERP

A single-machine Frappe v16 stack with the apps this business runs, pinned to exact
upstream commits and started with Docker Compose. Nothing is baked into an image: the
bench is built once inside a mounted directory, then `bench start` runs the web server,
Socket.IO, workers and scheduler in one container.

| App | Source | Branch | Why |
|---|---|---|---|
| frappe | frappe/frappe | version-16 | framework |
| erpnext | frappe/erpnext | version-16 | accounting, stock, selling, buying |
| hrms | frappe/hrms | version-16 | HR and payroll (requires erpnext) |
| uganda_compliance | erpchampions/uganda_compliance | version-16 | URA EFRIS e-invoicing |
| visitormanagement | Yuvaraj4-S/Visitor_Management_System | version-16 | front-desk visitor register (requires erpnext + hrms) |
| ask_alyf | alyf-de/ask_alyf | version-16 | in-Desk AI assistant |

Exact commits, image digests and the one compatibility patch are in
[`dev/versions.json`](dev/versions.json). Install order is fixed by each app's
`required_apps`: erpnext → hrms → uganda_compliance → visitormanagement → ask_alyf.

## What runs

| Service | Role |
|---|---|
| `frappe` | one container: web on `127.0.0.1:80` and `127.0.0.1:8001`, Socket.IO on `127.0.0.1:9001`, workers, scheduler |
| `mariadb` | database, named volume `database` |
| `redis-cache` | cache |
| `redis-queue` | background jobs, named volume `queue` |

The bench itself (framework, app checkouts, Python env, sites, `node_modules`) lives in
`.local/bench`, bind-mounted at `/home/frappe/benches`. It is on the project drive, not the
Docker system drive, because it needs roughly 7 GB. The repository is mounted read-only-ish
at `/workspace/base-erp` so `dev/` scripts are available inside the container.

## First setup

Run PowerShell from this repository with Docker Desktop running.

```powershell
.\dev\prepare.ps1
docker compose up -d
docker compose exec -T --user frappe frappe bash /workspace/base-erp/dev/bootstrap.sh
docker compose restart frappe
```

Run each command only after the previous one succeeds.

1. `prepare.ps1` verifies the three pinned images by digest, tags them locally, checks the
   bench image really provides Python 3.14 + Node 24 + bench, and writes credentials to
   `.env`. It needs 12 GiB free on this drive (bench) and 6 GiB on the system drive if the
   images are not cached.
2. `up -d` starts MariaDB, Redis and a `frappe` container that idles until the bench exists.
3. `bootstrap.sh` creates the bench, fetches the locked commits, applies the Uganda patch,
   installs all apps, creates site `base-erp.localhost`, builds assets and migrates. This is
   the long step: expect 20-40 minutes on a first run, mostly `bench build` and app installs
   over the Windows bind mount.
4. `restart frappe` switches the container from idle to `bench start` once
   `sites/base-erp.localhost/.foundation-ready` exists.

Bootstrap is idempotent. If it fails, fix the cause and run it again; it refuses to
force-recreate an existing site or a partially created bench.

## Use it

Open <http://base-erp.localhost>, user `Administrator`, password from `ERP_ADMIN_PASSWORD`
in `.env`. Port 80 is mapped for exactly this reason: no port to type or forget.
Chromium and Firefox resolve `*.localhost` to loopback; if `curl` cannot, keep the host
header explicit:

```powershell
curl.exe --resolve 'base-erp.localhost:80:127.0.0.1' --silent --show-error --output NUL --write-out '%{http_code}' 'http://base-erp.localhost/'
```

`http://127.0.0.1` and `http://127.0.0.1:8001` serve the same default site. Never use
`:8000` — that is the Educa stack.

Configure the apps in Desk:

- **Uganda Compliance** → *E Invoicing Settings*: TIN, device details, EFRIS credentials. EFRIS
  stays disabled until credentials exist.
- **Visitor Management** → *Visitor Management Settings*: badge and approval defaults.
- **Ask ALYF** → *Ask ALYF Settings*: enable it, set the LLM provider, base URL, API key and
  chat model. Chat requires a provider that implements the OpenAI **Responses API**
  (`POST /v1/responses`); chat-completions-only providers do not work. Leave tracing off
  unless you accept prompts being sent to LangSmith.

`ask_alyf` declares `ripgrep` as an apt dependency for its code-search tool; `dev/start.sh`
installs it on container start when missing, so recreating the container does not lose it.

## Day to day

```powershell
docker compose up -d
docker compose ps
docker compose logs --tail 100 frappe
docker compose stop
```

After a host reboot Docker restarts the containers, but `Up` is not proof the site is
ready. `frappe` waits for MariaDB and Redis, fails itself if they never arrive, and its
healthcheck only turns `healthy` when `http://127.0.0.1:8000/api/method/ping` answers.
The Python import of six apps over the Windows bind mount is the slow part, not the
database.

A scheduled task, **BaseERP Autostart**, starts Docker Desktop at sign-in, runs
`docker compose up -d`, and writes `.local\autostart.log` once
`http://base-erp.localhost/` returns 200. Docker Desktop's own
*Start Docker Desktop when you sign in* setting is off on this machine, which is why the
task exists. It is registered for the current user only; remove it with
`Unregister-ScheduledTask -TaskName 'BaseERP Autostart'`.

Measured on this machine: 51 s from container start to a 200, 70 s from a Docker Desktop
restart, 42 s from engine ready when the task runs. `docker compose ps` showing
`frappe (healthy)` is the earliest reliable signal; a browser hit before that returns an
empty reply, which looks like a dead site but is only the boot window.

See [operations](docs/operations.md) for migrations, asset builds, backup, restore and the
upgrade procedure.

## Upgrading the app set

1. Update `commit` values (and `patch_sha256` if the patch changed) in `dev/versions.json`.
   The lock fails closed: if an upstream `version-16` branch moved, `sync_apps.py` refuses to
   continue and prints the commit it found, so you review before deploying.
2. Take a backup (operations doc).
3. Run `dev/bootstrap.sh` again, then `docker compose restart frappe`.

There is no code-only downgrade path. Restore the matching database, site configuration and
`.env` together.

## The Uganda patch

`dev/patches/uganda-compliance-v16.patch` is required and applied by `sync_apps.py`. Without it
the app cannot be installed next to Frappe v16:

- it pins `pillow==12.0.0` and `numpy==2.2.4`; Frappe v16 requires `Pillow~=13.0.0`, and
  numpy 2.2.4 has no Python 3.14 wheels (this image is 3.14).
- it also guards the EFRIS synchronisation page so a scheduler run without an enabled
  *E Invoicing Settings* record returns instead of raising.

The patch is checksummed in the lock file; editing it without updating `patch_sha256` stops the
next bootstrap.

## Dependency constraints

`dev/constraints.txt` is exported as `UV_CONSTRAINT` by `dev/bootstrap.sh`, so every Python
install the bench performs honours it. It holds the Google provider stack at versions that
accept Frappe's `google-auth~=2.48.0`: ask_alyf's newest `langchain-google-genai` needs
`google-genai>=3.2`, which needs `google-auth>=2.56`. Without the hold, bootstrap stops at
`pip check`. Do not remove it while Frappe still pins 2.48.

## Layout

```
compose.yaml                     mariadb + redis + one frappe container
dev/prepare.ps1                  image preflight, credentials, .env
dev/bootstrap.sh                 bench init, app sync, site, apps, build, migrate
dev/sync_apps.py                 exact-commit checkout + compatibility patch
dev/constraints.txt              UV_CONSTRAINT applied to every bench install
dev/versions.json                image digests, app commits, patch checksum
dev/start.sh                     container entrypoint: provision, then bench start
dev/patches/                     compatibility patches
docs/operations.md               migrations, backups, recovery, upgrades
.local/                          bench and other ignored runtime state
```
