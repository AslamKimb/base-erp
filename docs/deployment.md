# Base ERP image deployment

This directory owns the image-based deployment. It builds one immutable image
containing all twenty-three apps (Frappe, ERPNext, HRMS, Uganda Compliance, Visitor
Management, Ask ALYF, QMS, PDF Forms, nest_qms, posawesome, Expense Claudion,
Payments, Telephony, POL CRM, Helpdesk, Webshop, Healthcare, Lending, Churchit, Poultry, Education, Scholarship Management) plus the seven v16 compatibility patches,
and deploys it with Docker Compose. The bind-mounted development stack in
`compose.yaml` is unchanged and can coexist with this one.

## Prepare build sources

The twenty-three app sources come from shallow clones under `.local/build-context`,
kept out of Git. Recreate them from the local bench if the directory is absent:

```powershell
$base = '.local\build-context\vendor'
foreach ($app in 'frappe','erpnext','hrms','uganda_compliance','visitormanagement','ask_alyf','qms','pdf_forms','nest_qms','posawesome','expense_claudion','payments','telephony','pol_crm','helpdesk','webshop','healthcare','lending','churchit','poultry','education','nl_school') {
  git clone --depth 1 --no-local ".local\bench\frappe-bench\apps\$app" "$base\$app"
}
```

Each clone's `HEAD` must match the commit in `dev/versions.json`. Shallow clones
keep the Docker build context around 170 MB instead of roughly 3 GB.

## Build the image

Run from the repository root with Docker Desktop running. Build only from the
intended committed source; use the new immutable short SHA as the tag and never
overwrite a previous tag or use `latest`.

```powershell
$tag = "dev-$(git rev-parse --short HEAD)"
docker build --pull=false --progress=plain --tag "base-erp:$tag" --file deployment/Containerfile .
```

The build extends the pinned `base-erp/bench` image from `dev/versions.json`
(Python 3.14, Node 24, bench). It copies only the shallow Git clones of the
twenty-three apps from `.local/build-context/vendor`, checks out the pinned commits,
verifies each patch's SHA-256, applies the seven patches, then bakes the bench,
Python env, Node and built assets into the image. It also installs nginx,
ripgrep and Poppler for the frontend and app runtime dependencies. It does not
clone from GitHub or copy local working-tree edits. The pinned app commits are:

| App | Commit |
| --- | --- |
| frappe | `691443faab06a0f8743487fc80386f1755eb7cad` |
| erpnext | `76df2a3f07707d8741862b28f2dfa18078763580` |
| hrms | `81ab63c79fcbc8e0129dd24b9d25c75d9302bafd` |
| uganda_compliance | `97f4bf0f09a178d959bba66357a08637ea1e7a70` |
| visitormanagement | `ce8f7479789c97609f819b9b502bc8eb117bb46d` |
| ask_alyf | `8cc9db0d53a0fa4975af250c2310b93846798e9f` |
| qms | `353b7f363095c1f96247c953151507c2a0d3bf38` |
| pdf_forms | `81c584ed74f7006f5e3f97828089b987ed3cf915` |
| nest_qms | `60475bd43f7b493459ca2633855cdba0610c1a23` |
| posawesome | `caba6f842d0fda911625bdcc04976e642212fe00` |
| expense_claudion | `512179585ca8e4baa54ed0d272b2f00d63c5973d` |
| payments | `b51f7a9887e1182d114598f0b8ab3ff06150ca0e` |
| telephony | `99c0c3b2cbd70246ed33295ebe8548e2ddded17d` |
| pol_crm | `f794212aefbf3d380da4c0cf0394a0452b0f7c10` |
| helpdesk | `937f42f453c59e0ab4267360a50b687f6d5b3f45` |
| webshop | 5d14c61f4a771587ebdc0b6a1fec2c8921cf60bf |
| healthcare | ce70167bd1d89be22a149258729e55119a608917 |
| lending | c3135b9d3df27dbe889e5d78c2eeabdd1ef594ab |
| churchit | 6238c37085bab2c030cb9d7e2b060e3404c0b60 |
| poultry | 8054aaffe1cf0f5543f67f6adb97b9a77cb9578b |

If a local repository is missing or its `HEAD` has moved, refresh the bench and
update the matching `ARG ..._COMMIT` in `deployment/Containerfile` before
building. The image is local-only by default; no registry push is performed.

## Deploy locally

Copy `deployment/image.env.example` to `.env.image` and set the four values.
`CUSTOM_IMAGE` is the only image selector for every service:

```dotenv
DB_ROOT_PASSWORD=<unique-password>
ADMIN_PASSWORD=<unique-password>
SITE_NAME=base-erp.localhost
CUSTOM_IMAGE=base-erp:dev-<short-sha>
FRONTEND_PORT=18080
```

```powershell
docker compose --env-file .env.image -f docker-compose.image.yml config --quiet
docker compose --env-file .env.image -f docker-compose.image.yml up -d
docker compose -f docker-compose.image.yml ps
```

Open `http://localhost:18080`, user `Administrator`, password `ADMIN_PASSWORD`.
`FRONTEND_PORT` is the only host port published. The stack creates fresh named
volumes; it does not reuse the `.local/bench` site data.

## Deploy on Dokploy

Use `deployment/docker-compose.dokploy.yml` as the Compose path. Set
`DB_ROOT_PASSWORD`, `ADMIN_PASSWORD`, `SITE_NAME` and `CUSTOM_IMAGE` in Dokploy
Environment, never in a committed `.env`. Route the domain to `frontend` on
container port `8080` over HTTP; Dokploy terminates TLS. The frontend joins the
external `dokploy-network` and publishes no host port.

## Verify

After `up -d`, watch `assets-sync`, `configurator`, `create-site` and
`install-apps` to completion, then check:

```powershell
docker compose -f docker-compose.image.yml exec backend bench --site base-erp.localhost list-apps
docker compose -f docker-compose.image.yml exec backend bench --site base-erp.localhost show-config | Select-String developer_mode
```

The app list must contain all twenty-three apps. `backend`, `websocket` and `frontend`
must report `healthy` in `docker compose ps`. A repeat deployment must preserve
site data and complete without duplicate app installs. Never run
`docker compose down -v` for an upgrade or rollback.

## Upgrade

1. Update the pinned commits or patches in `dev/versions.json` / `deployment/Containerfile`.
2. Take a backup of the site (see `docs/operations.md`).
3. Build a new immutable tag, point `CUSTOM_IMAGE` at it, and `up -d` again.
