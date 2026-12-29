# Operations

Run these from the repository root. Keep the Compose project `base-erp` and its volumes
intact; the bench lives in `.local/bench` on this drive.

## Daily

```powershell
docker compose up -d
docker compose ps
docker compose logs --tail 100 frappe
docker compose stop
```

`frappe` runs web, Socket.IO, workers and the scheduler under `bench start`; its logs are
in `.local/bench/frappe-bench/logs/`.

## Code or asset changes

```powershell
docker compose exec -T --user frappe frappe bash -lc 'cd /home/frappe/benches/frappe-bench && bench build'
docker compose exec -T --user frappe frappe bash -lc 'cd /home/frappe/benches/frappe-bench && bench --site base-erp.localhost clear-cache'
```

`bench watch` is not in the Procfile: it competed with the web import for the same slow
bind mount and doubled boot time. Run `bench build` after changing assets. The web server
runs with `--noreload`, so a Python change needs `docker compose restart frappe`.

The QMS dashboard (`/desk/queue-management-system/queue_dashboard`) is a Desk page, not a
DocType: its HTML/CSS/JS live in `apps/qms/qms/queue_management_system/page/queue_dashboard/`,
come through `dev/patches/qms-v16.patch`, and also need `bench build` plus a cache clear.
Its apps-screen tile comes from `add_to_apps_screen`, `qms.api.permission.has_app_permission` and
the `qms/public/images/qms-logo.svg` mark; changing any of them needs a cache clear and a frappe
restart. Call audio is stored as private *File* rows attached to the *Queue Call*, so
`bench backup --with-files` carries it and guests receive 403 for the audio URL.

Helpdesk's agent desk and customer portal are built assets: run `bench build --app helpdesk`
after changing its `desk`, `studio` or `shared` sources, then clear the cache. Telephony is
installed because Helpdesk declares it required.

## Website route namespaces

Every installed app's website pages are also served under `/apps/<app>/...` by the
deployment-owned `base_routes` app (`dev/base_routes/`), so two apps shipping the same path
never make one page disappear. churchit uses `/apps/church/...`; `/` redirects to `/desk`.

Install or refresh it (idempotent):

```powershell
docker compose exec -T frappe bash /workspace/base-erp/dev/install_base_routes.sh
docker compose restart frappe
```

The route contract lives in `dev/base_routes/base_routes/routes.json`. After adding or
updating an app, run the contract test and update the manifest deliberately:

```powershell
docker compose exec -T frappe bash -lc 'cd /home/frappe/benches/frappe-bench && env/bin/python /workspace/base-erp/dev/test_website_routes.py'
```

`--full` resolves every page (slow). The app is installed from this repo, so a bench rebuilt
from scratch gets it from `dev/bootstrap.sh`; the image build still needs it vendored.

`base_routes` also redirects three portal links that resolved to no working page
(`/tasks` → `/tasks/new`, `/certification` → `/certification-application`,
`/admissions` → `/student-applicant`). `dev/fix_portal_pages.py` hides
`Issue.package` from list view: cargo_management adds that Parcel link, and the Issues
Web Form asked for Parcel options it does not include, failing with a permission error.

## Student groups

Student Groups are kept in sync with Program Enrollments by the education app patch
`dev/patches/education-student-group-sync.patch` (sha256 locked in `dev/versions.json`).
`nl-school-student-group-sync.patch` removes the weekly `update_academic_term` job and the
single-row `remove_student_stream` cleanup from `nl_school`, which used to flatten per-term
groups.

The Student Group improvements overlays apply **after** the assessment-lifecycle overlays
(in `dev/versions.json` `patch_overlays` order; hashes locked there):

- `education-student-group-improvements.patch` — 15 files,
  sha256 `d74200c26529903290f05679a88e666aa949399f9199355eab6060e57ee6cf08`. Adds
  `Student Group Membership History`, stream-aware sync (`group_sync_status` on Program
  Enrollment, Class/Class+Stream/Class+Subject/Class+Stream+Subject memberships), the
  Assessment Plan `stream` field link filter, automatic group resolution in the Student
  Attendance Tool, and route-option consumption in the Assessment Result Tool.
- `nl-school-student-group-improvements.patch` — 46 files,
  sha256 `d90cd0cff8e9be2f6691df628e7a175aa70eb06a1410fb5be73aa57a19c2fe30`. Adds the Student
  Group Manager page (`page/junior_student_groups`), Junior Teaching Assignments (including
  Education Manager permissions and automatic instructor painting on group creation), term
  operations, report view, transfer guards, the promotion-tool group sync, attendance and
  timetable group resolution, and report/comment resolution. Regenerate from the pristine
  upstream-plus-prior-overlays baseline trees (education `5172b1c`, nl_school `6c1dc6f`)
  with LF-normalized live files, then update the hashes here and in `dev/versions.json`.
  Replay is verified forward and reverse from those trees.

- **Class** = `Program`. **Stream** = a `Program Stream` row in the new *Streams* child table on
  the Program (`Program.name-stream`, for example `S.1-D`). **Subject** = the enrollment's
  `courses` rows.
- `Program Enrollment.student_batch_name`, `Student Group.batch` and the other stream fields
  now link to `Program Stream`, labelled "Stream", and their dropdowns are filtered by the
  selected class. The `Student Group` and `Program Enrollment` fieldnames did not change.
  The old `nl_school` `custom_stream` Student Group links are labelled "Stream Group" so the
  two fields are not confused.
- After applying the patches, run the sidebar guard before migration and verify after
  (see **Upgrading the app set**): `prepare_sidebars.py --site base-erp.localhost`, then
  `bench --site base-erp.localhost migrate`, then the guard with `--verify`, then
  `bench --site base-erp.localhost clear-cache`. The new `Program Stream` DocType and the
  relabel patch `nl_school.junior_school_customization.patches.relabel_stream_group` are applied
  by migration. Note: on the dev stack a full migrate previously reached 100% DocType sync
  for every app and was then killed during the post-sync *Syncing jobs* wait; the M7
  integration therefore used targeted DocType imports for the changed doctypes plus the
  rollback suites below instead of a clean full migrate. Re-run a full migrate only when
  it completes, and always `bench build --app nl_school` (and `--app education` when its
  JS changes) afterwards so Desk assets include the term-operations and manager JS.
- Submitting a Program Enrollment creates (if missing) and fills four kinds of groups for its
  academic year and term: class only, class + stream, class + subject, class + stream + subject.
  Cancelling removes the student. Editing courses or stream after submit re-syncs. Groups are
  created only from an enrollment, so no empty groups appear.
- Group names follow the Student Group Creation Tool convention:
  `[course/]program[/stream]/[academic_term or academic_year]`.
- `education.education.student_group_sync.sync_student_groups` is enqueued after commit on
  `on_submit`, `on_cancel` and `on_update_after_submit`; the nightly
  `reconcile_student_groups` job is add-only.
- The `Program Stream` link dropdown uses the `standard_queries` hook in the education app
  (`get_program_streams`) because child-table link search needs the parent class context.

Before enrolling, fill the class's *Streams* and *Program Courses* (required courses become the
enrollment's default subjects).

### Student Group Manager, teaching assignments, term operations

- **Student Group Manager** (`Page: junior-student-groups`, linked from the Junior School
  sidebar) defaults the academic year/term from
  `student_group_manager.get_current_defaults`, lists groups with Open / Students /
  Register / Export actions, and runs a membership health check. Quick actions on the
  Student Group form include *Check Memberships*; the Student form hub (Junior Student
  Report JS) offers the same check per student.
- **Junior Teaching Assignment** rows are the source for instructors of the Automatic
  Student Groups they cover (`teaching_assignments.apply_teaching_assignments` paints
  existing Automatic groups only — it never creates groups and never touches Manual
  groups). Lists are scoped by permission query conditions and records by the
  `has_permission` hook: an *Instructor* sees/reads only assignments naming them (via
  `Employee.user_id`); *Academics User* / *System Manager* are unrestricted. Note bare
  `frappe.get_doc` does not check permissions in Frappe 16 — the Desk/API gate is
  `check_permission`, which the hook serves.
- **Term operations** (`frappe.term_operations.open_prepare_next_term`, Preview then
  Proceed) carries active enrollments into a target term idempotently (existing target
  enrollments are skipped, never duplicated). The dialog sends `program_map`,
  `stream_map`, and `promotion_rules` as JSON text fields plus a per-line
  `exclude_students` list; cross-year targets require `confirm_cross_year`. Bulk Stream
  Transfer is in the same JS (`nl_school/public/js/term_operations.js`, backend
  `controllers/term_operations.py`).

### Worker requirement

Enrollment sync is enqueued **after commit** on submit/cancel/update-after-submit, so a
running worker is required — without one, `group_sync_status` stays `Pending` and groups
do not change. The nightly `reconcile_student_groups` job is add-only and is not a
substitute. For the isolated sg bench the proven worker form is:

```powershell
docker compose exec -d --user frappe frappe bash -lc 'cd /tmp/sg-bench/sites && PYTHONPATH=/tmp/sg-bench/apps nohup ../env/bin/python -m frappe.utils.bench_helper frappe worker --queue short,default,long > /tmp/sg-worker.log 2>&1 &'
```

(Submitted enrollment → `Pending` → worker runs
`education.education.student_group_sync.sync_student_groups` → `Completed` with the four
group types; verified on `sg-test.localhost`, redis db 15.)

Tests (rollback-only on the live site; commits blocked by `/tmp/run_jr.py`):

```powershell
docker compose exec -T --user frappe frappe bash -lc 'cd /home/frappe/benches/frappe-bench && env/bin/python /tmp/run_jr.py education.education.test_student_group_sync'
```

Suites run green: `test_student_group_sync` (21),
`program_enrollment_tool.test_program_enrollment_tool` (3), `test_enrollment_moves` (10,
including Automated + Enhanced `enroll_students` e2e and Student Transfer
`create_new_student_id` e2e), `test_teaching_assignments` (33),
`test_student_group_manager` (13), `test_report_view` (8), `test_term_operations` (12),
and the assessment regression suites (`test_assessment_entry` 7,
`test_assessment_entry_parse` 9, `test_term_report_builder` 10,
`test_term_report_workflow` 11, `test_term_report_search` 7,
`test_term_report_calculator` 31). Known residual: the legacy
`enhanced_program_enrollment_tool.test_enhanced_program_enrollment_tool` suite hardcodes
`Test Program` / `2025-2026` fixture links that do not exist on the live site (setUp fails
link validation before app code runs); the Enhanced invocation path is covered by
`test_enrollment_moves` instead. Desk UI was verified in the inbuilt browser:
the Student Group Manager page folder rename (hyphens to underscores), filter labels and
default-term loading were fixed from live screenshots in `docs/e2e-student-groups/`
(before-fix error, defaults, and data views). Note: full `bench migrate` on the dev site
currently fails in the fixtures phase on a pre-existing unrelated Sales Invoice
custom-field row-size error; the DocTypes phase completes.

### Isolated sg bench cleanup

The M7 isolated site `sg-test.localhost` lives in container `/tmp/sg-bench`
(redis db 15, MariaDB database `_2d9e5a8b30215d79`). Its `apps/education` and
`apps/nl_school` are symlinks to the live bench apps (the original 0-byte stub copies are
kept as `*.stub-bak`); deleting `/tmp/sg-bench` removes only the symlinks. To clean up:
stop any sg worker (`pkill -f 'sg-bench.*bench_helper frappe worker'` — never the live
bench serve/worker), drop the database and user, flush redis db 15, then
`rm -rf /tmp/sg-bench /tmp/sg-revtest /tmp/sg-worker.log /tmp/sg-suites` inside the
container. Host-side scratch clones under `%LOCALAPPDATA%\Temp\opencode\sg-baseline`
and `sg-replay` can be deleted the same way.

`dev/wipe_education_data.py` removes all education and junior school data (keeping Academic
Year and Academic Term) and is the script used to reset the dev site.

## Secondary school assessment

Apply the assessment overlays in `dev/versions.json` order:

- `education-assessment-lifecycle.patch` adds curriculum, typed assessment planning and
  marks entry after the Education navigation and Student Group overlays.
- `nl-school-assessment-lifecycle.patch` adds Junior School policy, competency and project
  assessment, term report workflow, analytics, and report cards after its Student Group overlay.
- `frappe-assessment-sharing-guard.patch` supplies the framework sharing guard used by the
  assessment access rules. Keep it with the two app overlays.

The app overlays use Git binary hunks for files with installed CRLF bytes. This preserves
their tested hashes through the repository's LF checkout rules.

For an authorized upgrade, follow **Upgrading the app set** below, including the backup and
sidebar guard before migration, sidebar verification after migration, and cache clear.
Run regression and browser checks against an isolated copy before upgrading a shared site.
Check Student Group sync, assessment planning, marks and corrections, analytics permissions,
and O-Level/A-Level report issuance and revision. Confirm the learner portal only offers the
current report and that a revision leaves the earlier issued PDF intact. Use the pre-upgrade
database and file backup if schema or issued-report data needs to be rolled back.

## Document approvals

`dev/patches/erpnext-approvals-v16-rebased.patch` (sha256 locked in `dev/versions.json`) adds the
`Approvals` module, its eight DocTypes, the Pending Approvals page, workspace and sidebar,
and the wildcard reference-form handler. `bench migrate` seeds Material Request as the first
governed type, installs the four read-only projection fields, and adds the uniqueness and
queue indexes. `bench build` is required after pulling the patch because the page and form
handler are bundled assets.

Add a doctype to *Approval Settings* to govern it. Saving an enabled rule installs the
projection fields and creates them read-only; the doctype must be submittable and must not
already own an `approval_*` field. The seeded Material Request rule can be disabled but never
deleted, and disabling it does not release drafts already in a cycle. Request Approval is
explicit: a draft has no cycle until the requester asks. A manager then assigns one approver
(sequential or parallel, at most 100); approvers act from the document or from
`/desk/pending-approvals`. Rejection needs remarks; the same rejector can withdraw it and
approve, and submission stays blocked until the cycle is Approved. Editing the reference (or
its approver list) invalidates the cycle and requires a new request. Manager force-approve
requires a reason and records an override event instead of inventing an approver decision.

Notifications are written to *Approval Notification Delivery* after commit, deduplicated by
event and recipient, and retried by the scheduler. In-app logs work without mail; email needs
a default outgoing *Email Account*, otherwise the delivery rows record the failure and the
decision stands. The audit rows in *Approval Log* are append-only, including across cycles,
amend and cancel; renaming or deleting a reference with history is blocked.

### Approvals tests and probes

The shipped test layer lives in `erpnext/approvals/tests/` — unit (13), DB integration (13)
and API/security (2, skipped unless `APPROVALS_TEST_BASE_URL` is set). Run one layer with the
bench wrapper:

```powershell
docker compose exec -T -e APPROVALS_TEST_BASE_URL=http://127.0.0.1:8000 `
	-e APPROVALS_TEST_HOST=base-erp.localhost frappe `
	bash /workspace/base-erp/dev/_bench.sh run-tests --app erpnext `
	--module erpnext.approvals.tests.test_unit
```

(`test_integration` and `test_api` likewise. The API tests create their own web users; take a
`bench backup` first.) Outside tests, three read-only checks cover the running site:
`dev/verify_approvals.py` (17 runtime checks via bench execute), `dev/_ui_probe.py` (real-Desk
Playwright probe, screenshots + `report.json` under `.local/ui-proof/`), and the patch replay
proof `dev/_replay_check.py` (applies the locked patch to a pristine worktree at the pinned
commit and byte-compares all 38 files). The UI probe reads credentials from the environment:
`APPROVALS_UI_ADMIN_PASSWORD`, `APPROVALS_UI_APPROVER_PASSWORD`, and the fixture
`.local/ui-fixture.json`. After editing any page/form JS, run `bench build --app erpnext`
before probing.

The three module sidebars (*Queue Management System*, *Visitor Management*, *Conference Room*)
are v16 `Sidebar` rows shipped as JSON under each app's module folder, and `bench migrate`
imports them. `reload-doc` skips a sidebar whose file `modified` is not newer than the stored
row, so after a hand edit either bump that timestamp or pass the bench-level flag before the
command (`bench --site base-erp.localhost --force reload-doc "Visitor Management" sidebar
"Visitor Management"`), then clear the cache. Icons are lucide names shipped with the
framework (`house`, not `home`).

The *Expenses* apps-screen tile and the sidebar for module `expense_claudion` come from
`dev/patches/expense-claudion-apps-screen-v16.patch` (workspace `expense-claudion`, logo
`expense-claudion-logo.svg`). After editing either shipped JSON, bump its `modified`
timestamp before `bench migrate`, then clear the cache; upstream application logic is
untouched by that patch.

## Startup at sign-in

**BaseERP Autostart** (Task Scheduler, current user) runs `dev/autostart.ps1`: it starts
Docker Desktop when it is not running, waits for the engine, runs `docker compose up -d`,
then polls `http://base-erp.localhost/` and logs the result to `.local\autostart.log`.
Docker Desktop's own auto-start setting is off on this machine; the task replaces it.

```powershell
Start-ScheduledTask -TaskName 'BaseERP Autostart'
Get-Content .local\autostart.log -Tail 10
Unregister-ScheduledTask -TaskName 'BaseERP Autostart'
```

The site needs roughly a minute of Python imports on the bind mount before it answers.
`docker compose ps` showing `frappe (healthy)` is the earliest reliable signal.

## Migration

Frappe 16.63.2 imports native `Sidebar` exports and ignores old app-level `workspace_sidebar`
fixtures. Bootstrap and image installs prepare native exports before install and verify the
import after migration. Education, Lending, Junior School and Poultry retain their curated menus;
Poultry keeps a separate sidebar for each workspace. `nl_school` ships a native `Scholarship`
workspace and sidebar, so its desk tile opens `/desk/scholarship` with the Junior School menu.
Tailoring Management, Frappoint, VSD Fleet MS and Cargo Management were added with native
sidebar exports generated from their modules/workspaces. Cargo Management needs
`easypost==10.6.0`, which bootstrap and image installs pin.

Vuna Livestock ships its own curated native sidebar and dock, so its desk tile opens
`/desk/livestock` with grouped menus instead of a computed list. It is installed after Poultry;
`dev/patches/livestock-management-compat-v16.patch` renames its `Mortality Reason` DocType to
`Livestock Mortality Reason` (and rewrites its Stock Entry link and Daily Farm Entry references)
so Poultry keeps its own active `Mortality Reason` DocType and its twelve records. Verify both
reason lists and the Stock Entry link after install.

Agriculture and Forecourt (`niiniyare/Afms`) use separate compatibility patches. Agriculture's
`Linked Location` child table becomes `Agriculture Linked Location` so Assets keeps its DocType;
its setup adds Agriculture roles to ERPNext `Location` without discarding existing permissions,
and uninstall no longer deletes Roles or Custom DocPerms. Forecourt's `Expense Type` becomes `Forecourt Expense Type` so
`expense_claudion` keeps its master. Both patches rename only the incoming app's DocType and
references; verify existing Assets and expense_claudion records and permissions after install.

Frappe NPO keeps its shipped curated `Frappe NPO` and `Beneficiaries` sidebars. The
`frappe_npo-designation-v16.patch` removes its duplicate `Designation` DocType so the install
cannot overwrite ERPNext's Setup DocType and its records, and drops its site-wide password-reset
rewrite and India-only district import. Its `after_install` still adds Non Profit domain data and
Party Types, and its `after_migrate` hook adds programme fields to Education/Beneficiary records
when Education is installed. NPO needs `erpnext` and is installed after `education`.
The `frappe-npo-dimension-targets-v16.patch` removes its stale `Donation Allocation Item`
accounting-dimension target, which is not shipped by the pinned NPO app. Without it, ERPNext
cannot create new accounting dimensions, including Forecourt's Station dimension.

When adding an app, review any legacy fixtures the install check flags. Prefer the app's native
exports. If none exist, port the legacy menus and verify the app's landing page and sidebar in
Desk before accepting the pin. An app with Workspaces but no native `Sidebar` export must be
promoted with `bench --site base-erp.localhost execute frappe.desk.doctype.sidebar.sidebar.mark_as_standard --kwargs '{"module":"<Module>"}'`;
then replace its computed items with the app's curated Workspace links and groups before
committing the exported JSON as a compatibility patch. A flat list of module DocTypes is not the
app's default navigation. Computed fallbacks and display-limit placeholders are not acceptable;
install checks reject those rows.
Install checks also reject duplicate workspace and sidebar routes across apps.

```powershell
docker compose exec -T --user frappe frappe bash -lc 'cd /home/frappe/benches/frappe-bench && bench --site base-erp.localhost migrate'
```

Back up before migrating. A failed migration is recovered by restoring that backup; there is
no automatic rollback.

On this `D:` bind mount a full run takes ~13 minutes, and most of it is silent: the orphan reaper
builds its file map with a recursive `**` glob per entity per app, so expect ~10 quiet minutes after
`Removing orphan doctypes...`. That phase is slow, not stuck — confirm the process is still reading
before killing it.

## Backup

```powershell
docker compose exec -T --user frappe frappe bash -lc 'cd /home/frappe/benches/frappe-bench && bench --site base-erp.localhost backup --with-files'
```

Archives land in `.local/bench/frappe-bench/sites/base-erp.localhost/private/backups/` as a
database dump plus a public/private files archive. Copy them off this drive. `bench backup`
alone skips files.

## Restore

Restore into a rebuilt stack, never over a live site you still need:

```powershell
.\dev\prepare.ps1
docker compose up -d
docker compose exec -T --user frappe frappe bash /workspace/base-erp/dev/bootstrap.sh
docker compose exec -T --user frappe frappe bash -lc 'cd /home/frappe/benches/frappe-bench && bench --site base-erp.localhost --force restore <database-dump>.sql.gz && bench --site base-erp.localhost migrate'
docker compose restart frappe
```

Then restore the files archive with `bench --site base-erp.localhost restore --help`
(`--with-public-files`, `--with-private-files`) or by unpacking it next to
`sites/base-erp.localhost/`. After a restore, run `bench --site base-erp.localhost migrate` and
`bench --site base-erp.localhost clear-cache`.

## Credentials

`.env` holds the MariaDB root password and the Administrator password. It is generated by
`dev/prepare.ps1` on first run and preserved afterwards. Lose the MariaDB root password and
`bench new-site`/restore stop working; the recovery path is the MariaDB documentation's
`--skip-grant-tables` procedure on a stopped container. Change the Administrator password in
Desk, not in `.env`.

## Upgrading the app set

1. Edit `dev/versions.json`: update each affected `commit`, `patch_sha256` and overlay
   `sha256`. `sync_apps.py` fetches the exact commit and checks patch hashes. Replay
   the base patch first, then overlays in listed order. Keep image pins and checksums
   in `deployment/Containerfile` aligned before building an image.
2. Back up as above and copy the archive off this drive.
3. Re-run `dev/bootstrap.sh`, then `docker compose restart frappe`.
4. Verify: `list-apps` shows the full locked app set (43 apps, see `dev/versions.json`), the login page renders, and an existing record opens.

Framework and app commits move together. Do not move one app's `version-16` pin while leaving
Frappe behind: the patch and the app requirements are written against the pinned set.

### December 2026 source lock

The 18 revised pins cover Frappe 16.67.1, ERPNext 16.64.0, HRMS 16.61.0,
Kamra 2.8.11 (`develop`, `482fb657`), `pdf_forms`, `posawesome`, `xpos`, `crm`,
`utility_billing`, `telephony`, `healthcare`, `lending`, `churchit`, `frappoint`,
`ury`, `builder`, `raven` and `insights`. Library Management keeps its commit
with a revised Desk patch.

Keep Commera at `e001a988` until its payments refactor port is tested
against `f3b24f2a`. For URY, confirm that only `ury/ury_pos` exports the
**POS Operations** Workspace and Sidebar. The compatibility patch merges the
cashier cards there and removes both duplicate exports from `ury/ury`.

Any in-app Kamra "2.8.12 available" banner is upstream's latest-version
notice only; the pinned Kamra source above stays 2.8.11 from `develop`.
URY's `ury_pos_discount_account` stays a Text custom field
(`dev/patches/ury-pos-discount-width-v16.patch`, sha256 `927b48b9…`, plus its
pre-model-sync prepare patch): adding it as varchar(140) — or varchar(64) —
to `tabSales Invoice` fails MySQL 1118 row-size-too-large, while Text is
excluded from the row size (live-verified: `column_type=text`, 264 columns).

Before the next image build, refresh the ignored
`.local/build-context/vendor` clones to the pins in `dev/versions.json` (see
"Prepare build sources" in `docs/deployment.md`): 17 vendor HEADs are stale
and 5 app directories are missing (`xpos`, `vuna_transport`, `frappe_social`,
`library_management`, `ampower_form_builder`) - 22 of 44 pins are not build-ready, including all 18
revised pins (17 stale + `xpos` missing). Do not build until every vendor
HEAD matches its pin; the Containerfile HEAD tests fail otherwise.

Sidebar guard (already run by `dev/bootstrap.sh`; run manually around a
manual migrate): before migrate,
`env/bin/python /workspace/base-erp/dev/prepare_sidebars.py --site base-erp.localhost`;
after migrate, the same command with `--verify`, then
`bench --site base-erp.localhost clear-cache`.

## Database isolation

MariaDB starts with `--innodb-snapshot-isolation=OFF` (see `compose.yaml`). MariaDB 11.8 enables
snapshot isolation by default, which turns ordinary overlapping writes into
`(1020, "Record has changed since last read in table ...")` — seen first on `tabSessions` after
login. Keep the flag: the error is not specific to sessions.

## Disk and recovery

- The bench needs about 7 GB and lives in `.local/bench` (this drive). Docker named volumes
  `database` and `queue` live on the Docker system drive.
- `dev/prepare.ps1` refuses to start when this drive has under 12 GiB free. Never delete
  `.local/bench` to make room for a backup you have not taken.
- The Docker engine can wedge when its system drive fills. Restart Docker Desktop, and check
  `docker system df` before assuming a container is broken.
- A bench directory without a site, or a site without `.foundation-ready`, is an interrupted
  bootstrap. Fix the cause and re-run `bootstrap.sh`; it refuses to force-recreate state.
- Last resort: `docker compose down` keeps the named volumes. Deleting `.local/bench` plus
  `docker compose down -v` destroys the site and database — only do that when a verified backup
  exists elsewhere.
