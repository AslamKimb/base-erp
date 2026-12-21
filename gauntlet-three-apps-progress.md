# Gauntlet Run Board

## Summary
- Goal: add vuna_transport, frappe_social and library_management to the locked Base ERP app set.
- Quality bar: pinned sources; each app installed and migrated; native sidebar per app (or documented review); existing apps unaffected.
- Overall state: RUNNING
- Required modules: 0 / 3
- Whole-system gate: PENDING

## Modules

| ID | Output | Depends on | Status | Evidence |
|---|---|---|---|---|
| M1 | Pins in `dev/versions.json` + bootstrap order (`dev/bootstrap.sh`) | None | PASSED | vuna `a7af6c4` (version-16), frappe_social `4cb04b2` (main), library_management `8ffe3a8` (library-revamp); sync completed for all 40+3 apps |
| M2 | Installed on site | M1 | PASSED | All three installed: vuna_transport, frappe_social ("Frappe Social installed successfully!"), library_management |
| M3 | Sidebar + browser verification | M2 | PASSED | Guard passes without override after `mark_as_standard` + locked `frappe-social-sidebar-v16.patch`; final migrate + `prepare_sidebars --verify` + clear-cache completed (`ALL DONE`); DB audit: 3 standard frappe_social sidebars, 8/9/1 items, no overflow placeholders. Browser visual pass pending browser tool availability. |

## Event Log

- 2026-12-21 committed pending website-routes work first (`base_routes` etc.).
- 2026-12-21 pinned and cloned the three apps; guard: `Checked legacy sidebar coverage and prepared 17 native navigation exports` (with frappe_social override).
- 2026-12-21 vuna_transport install 1: unique index on `Vehicle Model.model_name` failed (two `Ranger` rows, Ford + Hino). Renamed Hino row's model_name to `Ranger (Hino)`; both rows kept.
- 2026-12-21 vuna_transport install 2: Sales Invoice row-size 65535. Patched `vuna_transport/install.py` (3 hidden bookkeeping fields Select/Dynamic Link → Text), locked as `dev/patches/vuna-sales-invoice-row-size-v16.patch`.
- 2026-12-21 installs retried for all three apps.
- 2026-12-21 vuna_transport install 3: DocTypes synced, then after_install crashed on `load_suggestion_option_count` None (residue single from the failed attempt; field default is 3). Repaired with `set_single_value(..., 3)`; install retried.
- 2026-12-21 vuna_transport install 4: MandatoryError for `vehicle_allocation_timing`, `routing_provider` (residue stored empty strings, hiding their JSON defaults). Filled missing settings from declared defaults (`After Delivery Notes`, `Geographic Estimate`, plus `default_source_document_type`, `mobile_map_provider`); install retried.
- 2026-12-21 install 5: ALL THREE INSTALLED (vuna_transport, frappe_social, library_management).
- 2026-12-21 frappe_social sidebar promotion started with `mark_as_standard` for modules Frappe Social, Ads Manager, Workspace (required before dropping the computed-navigation override).
- 2026-12-21 frappe_social native exports written (3 sidebars), locked as `frappe-social-sidebar-v16.patch`; sidebar guard passes WITHOUT the computed override.
- 2026-12-21 migrate failed again on posawesome's `pos_invoice` fixture: `patch_applied()` treats a deletion-only patch as applied whenever it can reverse (always), so sync left it reversed after a checkout. Fixed the detector (forward check for deletion-only patches) and re-applied the patch.
- 2026-12-21 migrate rerun: full migrate ran through DocType sync, fixtures, and the ~2 h orphan-reaper phase; it died at the end of the `after_migrate` hooks when Docker Desktop dropped again (the ury `tabAgent` error in the log is caught by ury's own code and is pre-existing). Engine restarted; migrate rerun to completion.
- 2026-12-21 final migrate PASSED (`ALL DONE`), sidebar verify passed, cache cleared, site 200.
- 2026-12-21 desk presence for the two apps: custom SVG logos; `add_to_apps_screen` + `app_logo_url` hooks; Unity Library workspace/sidebar/dock/desktop icon; Frappe Social sidebar icons + dock + desktop icon. Locked as `library-management-desk-v16.patch` and a regenerated `frappe-social-sidebar-v16.patch`; imported into the live site: 4 sidebars, 2 docks, Unity Library workspace, 2 desktop icons (verified in DB), both logos served 200 after restoring the missing `sites/assets/library_management` symlink. Browser visual pass blocked by the browser's fixed 15 s navigation timeout against cold responses.
