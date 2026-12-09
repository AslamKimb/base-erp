## Productive Thinking Compass
For every non-trivial task, invoke `C:\Users\user\.codex\skills\productive-thinking-compass\SKILL.md`; bypass only genuinely trivial, reversible work.
Before substantive action emit the compact Compass receipt and finish with evidence-linked `Compass verification:`.

## Sidebar install rule — never regress this
Frappe 16.63.2+ ignores app-level `workspace_sidebar/*.json`. Apps shipped that way show generated menus instead of their defaults. Before installing or updating **any** app:
1. Run `env/bin/python /workspace/base-erp/dev/prepare_sidebars.py --site base-erp.localhost` inside the bench. It converts reviewed fixtures to native `Sidebar`/`Dock` exports and fails on unknown legacy fixtures or duplicate workspace/sidebar routes. Never bypass that failure; review the app source and add it to `CONVERT`/`REVIEWED_LEGACY` only after checking its menus.
2. After `bench migrate`, run the same command with `--verify`, then `bench --site base-erp.localhost clear-cache`.
3. An app that ships Workspaces but no native `Sidebar` export is not acceptable. Build the export from the shipped Workspace links and groups, not from a flat computed list of module DocTypes. `mark_as_standard` is only a starting point; replace its computed items with the app's curated links. Never accept a computed fallback for a shipped Workspace.
4. Open the app in Desk as Administrator. Confirm its sidebar is not generated (`computed: 0`), has no “more not shown” fallback, and its Apps tile lands in the correct shell.

Image installs use `/opt/frappe/prepare_sidebars.py` with `${SITE_NAME}`. Both bootstrap and both Compose files already call it. Keep `dev/versions.json` patch hashes and `docs/operations.md` in sync when adding apps. This note is the standing reminder: do not install an app until these checks pass.
