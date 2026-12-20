# Base Routes

Serve every installed app's own website pages under a namespace, so a page
never disappears because another app ships the same route.

Frappe resolves `www` pages by searching installed apps in reverse order: when
`churchit` and `frappe` both ship `/about`, only one of them is reachable. This
app adds a page renderer that recognises:

```
/apps/<app>/<original path>
```

and renders `<original path>` from `<app>` only. The default prefix is `apps`;
`routes.json` can override it and give an app a different namespace (churchit
uses `church`, so its site is at `/apps/church/...`).

Examples:

| URL | Renders |
|---|---|
| `/apps/church/about` | `churchit/www/about.html` |
| `/apps/church/portal` | `churchit/www/portal.html` |
| `/apps/posawesome/offline` | `posawesome/www/offline.html` |
| `/apps/commera/account/dashboard` | `commera/www/account/dashboard.html` |

## Scope

- File-based pages only: `www/` and `templates/pages/`.
- Dynamic route rules, Web Forms and Web Pages are Frappe data pages, not app
  website pages. Preserve them with a redirect or a manifest entry if needed.
- Internal links inside a rendered page still point at root paths. Link
  rewriting is a later phase and must be tested per app.

## routes.json

- `prefix`: namespace prefix (default `apps`).
- `namespaces`: per-app namespace overrides.
- `app_order`: installed app order this contract was recorded against, because
  precedence depends on it.
- `root_routes`: contested root paths with the expected outcome per persona.
- `shared_segments`: top-level URL segments claimed by more than one app.
- `allowed_duplicates`: duplicate routes accepted without further action.

## Test

From the bench:

```bash
cd .local/bench/frappe-bench
env/bin/python /workspace/base-erp/dev/test_website_routes.py
```

`--full` resolves every page instead of only contested routes (slow).

## Install (not wired into the deployment yet)

Add the app to `dev/versions.json`, the bench app list and `INSTALL_APPS`, then
`bench --site <site> install-app base_routes` and restart. Install it early in
the app order so its renderer runs before app-specific renderers.
