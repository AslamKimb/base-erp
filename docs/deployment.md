# Base ERP image deployment

This directory owns the image-based deployment. It builds one immutable image
containing all 41 apps (Frappe, ERPNext, HRMS, Uganda Compliance, Visitor
Management, Ask ALYF, QMS, PDF Forms, nest_qms, posawesome, Expense Claudion,
Payments, Telephony, POL CRM, CRM, Utility Billing, Kamra, Helpdesk, Webshop,
Healthcare, Lending, Churchit, Poultry, Livestock Management, Agriculture,
Forecourt, Education, Frappe NPO, Junior School, Frappoint, VSD Fleet MS,
Cargo Management, Tailoring Management, URY, Digital Jamath, Builder, Commera,
Raven, Insights, Auto Service Management, Frappe Sign) plus the v16
compatibility patches, and deploys it with Docker Compose. The bind-mounted
development stack in `compose.yaml` is unchanged and can coexist with this one.

## Prepare build sources

The 41 app sources come from shallow clones under `.local/build-context`, kept
out of Git. Recreate them from the local bench if the directory is absent:

```powershell
$lock = Get-Content dev/versions.json | ConvertFrom-Json
foreach ($app in $lock.apps) {
  git clone --depth 1 --no-local ".local\bench\frappe-bench\apps\$($app.name)" ".local\build-context\vendor\$($app.name)"
}
```

Each clone's `HEAD` must match the commit in `dev/versions.json`; the
`Containerfile` asserts this for every app and fails the build on a mismatch.

## Build the image

Run from the repository root with Docker Desktop running. If the local base
tags do not exist yet, run `dev/prepare.ps1` once: it verifies the pinned images
from `dev/versions.json` and creates the `base-erp/bench:*` tag this build
extends. Build only from the intended committed source; use the immutable short
SHA as the tag and never overwrite a previous tag or use `latest`.

```powershell
$tag = "dev-$(git rev-parse --short HEAD)"
docker build --pull=false --progress=plain --tag "base-erp:$tag" --file deployment/Containerfile .
```

The build copies only shallow Git clones of the apps from
`.local/build-context/vendor`, checks out the pinned commits, verifies each
patch's SHA-256, applies every patch, then bakes the bench, Python env, Node and
built assets into the image. It also installs nginx, ripgrep and Poppler and the
app-selection helper (`deployment/select_apps.py`). It does not clone from
GitHub or copy local working-tree edits.

Pinned commits and patch hashes live in `dev/versions.json`. The
`Containerfile` duplicates them as `ARG ..._COMMIT` defaults and
`sha256sum -c` lines, so update both together. If a local repository is missing
or its `HEAD` has moved, refresh the bench and update the matching ARG before
building. The image is local-only by default; no registry push is performed.

## Deploy locally

Copy `deployment/image.env.example` to `.env.image` and set the values.
`CUSTOM_IMAGE` is the only image selector for every service:

```dotenv
DB_ROOT_PASSWORD=<unique-password>
ADMIN_PASSWORD=<unique-password>
SITE_NAME=base-erp.localhost
CUSTOM_IMAGE=base-erp:dev-<short-sha>
FRONTEND_PORT=18080
INSTALL_APPS=erpnext
```

`INSTALL_APPS` decides which apps a newly created site installs. It is a comma
or whitespace separated list, installed in the given order; only those apps are
installed even though the image contains 41. `frappe` is implicit, and each
app's declared `required_apps` must also be listed or the deploy stops before
creating a site. Unset, it defaults to `erpnext`. The list is additive: adding
apps to an existing site works on the next `up -d`, but removing one never
uninstalls it. See `deployment/image.env.example` for the full 41-app example.

```powershell
docker compose --env-file .env.image -f docker-compose.image.yml config --quiet
docker compose --env-file .env.image -f docker-compose.image.yml up -d
docker compose --env-file .env.image -f docker-compose.image.yml ps
```

Open `http://localhost:18080`, user `Administrator`, password `ADMIN_PASSWORD`.
`FRONTEND_PORT` is the only host port published. The stack creates fresh named
volumes; it does not reuse the `.local/bench` site data.

## Deploy on Dokploy

Use `deployment/docker-compose.dokploy.yml` as the Compose path. Set
`DB_ROOT_PASSWORD`, `ADMIN_PASSWORD`, `SITE_NAME`, `CUSTOM_IMAGE` and
`INSTALL_APPS` in Dokploy Environment, never in a committed `.env`. Route the
domain to `frontend` on container port `8080` over HTTP; Dokploy terminates TLS.
The frontend joins the external `dokploy-network` and publishes no host port.

## Verify

After `up -d`, watch `assets-sync`, `configurator`, `create-site` and
`install-apps` to completion, then check:

```powershell
docker compose --env-file .env.image -f docker-compose.image.yml exec backend bench --site base-erp.localhost list-apps
docker compose --env-file .env.image -f docker-compose.image.yml exec backend bench --site base-erp.localhost show-config | Select-String developer_mode
```

`list-apps` must be exactly `frappe` plus the apps in `INSTALL_APPS` (default:
`frappe`, `erpnext`), never the whole image. `backend`, `websocket` and
`frontend` must report `healthy` in `docker compose ps`. A repeat deployment
must preserve site data and complete without duplicate app installs. Never run
`docker compose down -v` for an upgrade or rollback.

## Backup and restore on the image stack

Backups run inside a container and land in the `sites` volume; copy them off it:

```powershell
docker compose --env-file .env.image -f docker-compose.image.yml exec -T backend bench --site base-erp.localhost backup --with-files
docker compose --env-file .env.image -f docker-compose.image.yml exec -T backend ls base-erp.localhost/private/backups
```

Restore into a fresh stack, never over a live site you still need:

1. Start a fresh stack (separate project name or fresh volumes) and let
   `install-apps` finish so the site exists.
2. Copy the dump and file archives into the backend container:
   `docker compose ... cp <dump>.sql.gz backend:/tmp/`.
3. Restore:
   `docker compose ... exec -T backend bench --site base-erp.localhost --force restore /tmp/<dump>.sql.gz --db-root-username root --db-root-password "$DB_ROOT_PASSWORD"` and add `--with-public-files /tmp/<public>.tar --with-private-files /tmp/<private>.tar` when those archives exist.
4. Merge the keys of the saved `site_config_backup.json` that are not database
   settings (at least `encryption_key`) into
   `sites/base-erp.localhost/site_config.json`.
5. `docker compose ... exec -T backend bench --site base-erp.localhost migrate`,
   then restart `backend websocket queue-short queue-default queue-long scheduler`.

After a restore, `list-apps` shows the backup's app set; every app in it must
exist in the image.

## Upgrade

1. Update the pinned commits or patches in `dev/versions.json` /
   `deployment/Containerfile`.
2. Take a backup of the site (see above).
3. Build a new immutable tag, point `CUSTOM_IMAGE` at it, and `up -d` again.
