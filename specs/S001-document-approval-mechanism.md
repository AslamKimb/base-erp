# Feature: Reusable Document Approvals

## Metadata

- Spec ID: S001
- Status: planned
- Readiness: ready for review; not implementation-ready until the blocking decisions in section 32 are resolved.
- Target Branch: not selected; source inspection occurred on `main` tracking `origin/main`.
- Target Area: Base ERP deployment repository; proposed ERPNext `Approvals` module.
- Owner: unassigned; product decisions require Aslam.
- Created: 2026-11-15
- Last Updated: 2026-11-16
- Related Specs: none found by the initial `specs/**/*.md` scan.
- Direct Prerequisites: no preceding spec; blocking product and implementation prerequisites are recorded in sections 23 and 32.
- Approval: draft requested; implementation, deployment, and final policy choices are not approved.
- Evidence convention: paths prefixed `F/` mean `.local/bench/frappe-bench/apps/frappe/frappe/`; `E/` means `.local/bench/frappe-bench/apps/erpnext/erpnext/`; `Q/` means `.local/bench/frappe-bench/apps/qms/qms/`. These are inspected, ignored source checkouts, not persistent delivery locations. Paths marked **proposed** do not yet exist.
- Decision convention: **REQUIRED** records the supplied feature request; **USER-CONFIRMED** records an explicit subsequent user decision; **SOURCE FACT** records inspected source; **PROPOSED** requires review; **OPEN** is unresolved, not authorization to implement a default.

## 1. Goal

Provide a reusable approval gate for suitable submittable DocTypes, initially Material Request, without replacing their ordinary permissions, Workflow, or business validations. Users explicitly request approval; each regular `Approval DocType Rule` owns the ordered User/Role rows that supply the default roster, while document-level roster editing is available only when that rule explicitly selects `Document` as its assignment source. Only eligible approvers act. A document cannot submit until its current approved cycle matches the exact business content being submitted.

Success means every acceptance criterion in section 28 is demonstrated in a disposable test site and the intended Desk runtime, with retained cycle history, permission isolation, and reproducible deployment from this repository. This document defines the work; it does not claim that capability exists.

## 2. Business Context

The requested process separates drafting, approval, and submission. Drafts must remain freely editable before a request, while an enabled document that has never requested approval must still fail submission. Otherwise a user could bypass the process simply by omitting the request.

Base ERP deliberately installs seven locked upstream apps. `README.md` sections “Upgrading the app set” and “Compatibility patches”, `dev/versions.json`, `dev/sync_apps.py:main`, and `dev/bootstrap.sh` establish that persistent changes must be carried by the deployment repository. A local bench edit alone is not a deliverable.

The approval record is evidence of a business decision, not merely a UI status. Notification delivery and the framework's Version history cannot substitute for the authoritative immutable approval event ledger.

## 3. Personas / Actors

| Actor | Need and responsibility |
|---|---|
| Requester | An authenticated enabled System User with ordinary read and write access to the saved draft; initiates a cycle and sees its outcome. Requester is the actual initiating user, not necessarily document owner. |
| Reference reader | Any user who already has ordinary document read access; sees the approval status and mirrored approver progress without receiving action rights. |
| Assigned approver | An enabled System User assigned to the current cycle; reads the exact reference through authorized access and approves or rejects only when eligible. |
| System Manager | Configures settings, edits per-document rosters only when the DocType rule explicitly enables the `Document` assignment source, and force-approves with a mandatory reason. Management actions also require authorized reference scope. This role does not gain ordinary submit rights from this feature. |
| Worker / scheduler | Delivers committed notifications and reconciles delivery failures; cannot manufacture approval decisions or reuse the manager's authority. |
| Operator / auditor | Operates backups and deployment or reviews authorized audit records. No new auditor role or broad document access is introduced. |

## 4. Current State

### Pinned source and repository boundary

`dev/versions.json` and read-only `git rev-parse HEAD` agree on all seven revisions:

| App | Locked and inspected HEAD |
|---|---|
| frappe | `49789a1711d4dde2be9c6888efe35651465f4b64` |
| erpnext | `8e10a348daaa93853de8c36dc55ec789a440c219` |
| hrms | `ba5371c5057ae90c3eb6041f28866fe3d749a4f0` |
| uganda_compliance | `97f4bf0f09a178d959bba66357a08637ea1e7a70` |
| visitormanagement | `ce8f7479789c97609f819b9b502bc8eb117bb46d` |
| ask_alyf | `8cc9db0d53a0fa4975af250c2310b93846798e9f` |
| qms | `353b7f363095c1f96247c953151507c2a0d3bf38` |

`F/__init__.py:__version__` is `16.56.0`; `E/__init__.py:__version__` is `16.55.0`. These exact commits, not a generic “v16” claim, ground this draft. Each app is a separate nested Git root. No nested `AGENTS.md` was found in the apps or checked bench ancestors. Root `AGENTS.md` requires Compass receipts. Root `.gitignore` ignores `.local/`.

At initial inspection root status contained pre-existing changes to `gauntlet-progress.md`, untracked `AGENTS.md`, and untracked `docs/gauntlet-foundation-history.md`. They are not owned by this spec. Frappe and ERPNext report dirty paths with zero-line textual diff statistics and line-ending warnings; this is not proof of byte-clean checkouts. Other apps contain compatibility-patch modifications. Preserve all of this state. Before implementation, reconcile dirty-path handling because `dev/sync_apps.py:dirty_paths` and `main` reject unexpected local changes even if their text diff is empty.

### Existing framework and application behavior

- `E/stock/doctype/material_request/material_request.json` defines a submittable Stock document and native `material_request_type` values: `Purchase`, `Material Transfer`, `Material Issue`, `Manufacture`, `Subcontracting`, `Customer Provided`. Its `status` is a separate stock lifecycle field. No `approval_status` or `approvers` field exists in that inspected schema.
- `E/stock/doctype/material_request/material_request.py:MaterialRequest` extends `BuyingController`; `validate` calls native request-type, schedule, quantity, links, and other business checks. `E/controllers/buying_controller.py:BuyingController.on_submit` is not a reusable named-approver cycle engine.
- `E/stock/doctype/stock_entry/stock_entry.json:purpose` includes `Repack`. It is not a Material Request purpose. User shorthand “Transfer” and “Issue” map to native `Material Transfer` and `Material Issue`; Repack must not be silently added to Material Request.
- Material Request's schema grants submit to Purchase Manager, Stock Manager, Stock User, and Purchase User; Manufacturing Manager has read/report. These existing rights remain necessary, not sufficient, for submission.
- `E/setup/doctype/authorization_control/authorization_control.py:AuthorizationControl.validate_approving_authority` and `Authorization Rule` implement legacy amount/discount authority. Call sites exist in Purchase Order, Purchase Receipt, invoices and selling documents. This is not the requested approver list. Do not remove or reinterpret it.
- `F/model/workflow.py:get_workflow_name`, `get_transitions`, `run_workflow_transition`, and `F/model/document.py:validate_workflow` implement existing Workflow. `F/workflow/doctype/workflow_action/workflow_action.py:process_workflow_actions` implements Workflow Action. Both remain separate.
- A seven-app schema search found HRMS Expense Claim's existing `approval_status` and Visitor Management's domain-specific approval/delegation artifacts. No matching new `Approval Request`, `Approval Settings`, `Approval Log`, or `Approval DocType Rule` DocType was found. This is a source scan, not an installed-site custom metadata audit.
- `F/model/document.py:_save`, `check_if_latest`, `load_doc_before_save`, and `run_before_save_methods` check ordinary permission/version and dispatch `validate` and `before_submit`; Workflow submission calls `doc.submit()`. `ignore_validate`, low-level DB writes, and privileged code are real trust-boundary considerations, not universally intercepted by a hook.
- `E/hooks.py:doc_events`, `permission_query_conditions`, and `has_permission` already contain wildcard company restrictions and validation hooks. Extend compositionally; never replace those dictionaries or wildcard entries.
- `F/permissions.py:has_permission` gives Administrator a framework bypass; share fallback treats a read share as sufficient for print/email. `F/share.py:add_docshare` merges by document/user, so a raw read DocShare is neither an exact read-only grant nor safely attributable to one approval cycle.
- `F/installer.py:sync_module_defs`, called by `F/migrate.py`, creates missing module definitions from `modules.txt`. `F/model/sync.py:IMPORTABLE_DOCTYPES`, `APP_ROOTED_DOCTYPES`, and `sync_for` import Workspace and current `Sidebar` exports. Old Workspace Sidebar support in source is not a reason to ship that old entity.
- `Q/queue_management_system/sidebar/queue_management_system/queue_management_system.json` is an inspected module-rooted standard `Sidebar`, with Workspace/Page/DocType links. `docs/operations.md` documents sidebar import timestamps, migrate, assets, and no-reload restart needs.
- `F/desk/doctype/notification_log/notification_log.py:enqueue_create_notification` queues after commit and supports dedupe fields; `NotificationLog.after_insert` may also send email according to user preferences. `F/utils/background_jobs.py:enqueue` supports `enqueue_after_commit`, `job_id`, and `deduplicate`. Neither alone is a durable business outbox or guaranteed exactly-once email delivery.

No PRODUCT.md, ARCHITECTURE.md, DESIGN.md, or existing spec package was present in the inspected root listing. No database, email, browser, migration, or runtime test was performed for this draft.

## 5. Problem / Missing Functionality

The installed source offers generic Workflow and several domain approval mechanisms, but not the requested reusable, explicitly requested cycle with per-DocType User/Role steps, opt-in document-level roster editing and immutable events. Add that contract without confusing stock `status`, Workflow state, legacy authorization, or an existing DocType's own approval fields with the new gate.

The largest unresolved integration risks are safe read delegation, content invalidation, Repack scope, and whole-request withdrawal authority. They are review blockers rather than hidden implementation defaults. Rejection withdrawal resumes the existing cycle, as explicitly confirmed by the user.

## 6. In Scope

One cohesive feature, delivered through internal vertical phases:

- Approvals Module Def, Workspace, current v16 Sidebar, home dashboard, Settings, Approval Request list, actionable Pending Approvals view, and immutable Approval Log report.
- DocType-level rules; Material Request enabled for all six native purposes after verified activation.
- Explicit request, DocType-configured ordered User/Role steps by default, opt-in document-level roster editing, sequential/parallel decisions, rejection, audited reset and override.
- Read-only reference status and mirrored progress for every ordinary reference reader, plus strictly scoped approver reference reading.
- Server submission gate across normal Desk, API, import and queued document lifecycles; notification outbox, permission checks, retention, migration and recovery.
- Repack discrepancy resolution as a blocking scope decision; if approved as Stock Entry coverage, use the same engine and a DocType-level Stock Entry rule, not a purpose-specific rule.

## 7. Out of Scope

Delegation, escalation, amount/department rule selection, approver discovery beyond explicitly configured Role steps, drawn signatures, automatic reference submission, replacing Workflow/Authorization Control, public approval links, guest/Website User approval, new standalone app, changing upstream versions, and a generic rule-expression engine are excluded.

Adding Repack as a new Material Request purpose is excluded unless separately specified and approved with its stock semantics. This spec does not authorize arbitrary code/SQL with hook-bypass flags or promise tamper-proof storage against database administrators.

## 8. Functional Requirements

The traceability table in section 28 is normative for phase, AC, and test ownership.

| ID | Required behavior |
|---|---|
| FR-01 | Publish the Approvals module, Workspace and Sidebar with Home, Approval Requests, Pending Approvals, Approval Log, and manager-only Settings. Home shows permission-filtered pending my action, pending by others, recent approved, and recent rejected. |
| FR-02 | System Manager maintains singleton Approval Settings linking regular, unique DocType rules with the requested defaults; each rule owns ordered User/Role approver rows and defaults to `DocType`. Each row has visible required Int `Sequence` validated as 1..N. Selecting `Document` explicitly enables document-level roster editing. Validate suitability/collisions before enabling. Seed Material Request for all native purposes, subject to staged activation. |
| FR-03 | An authorized draft writer explicitly requests approval; persist one new Pending cycle, requester and business snapshot, and freeze the roster from the configured assignment source at cycle creation. A missing/empty roster remains fail-closed and unassigned. Drafts before request remain editable but cannot submit when enabled. |
| FR-04 | System Manager configures ordered User/Role approver rows on each regular DocType rule. Role membership is resolved when a new request is created; only a currently eligible member from the cycle's snapshotted role candidates can complete that logical Role step. The resulting user roster stays fixed for that cycle. Per-document roster editing is permitted only when the DocType rule explicitly selects `Document`; otherwise the rule provides the roster. Recheck current eligibility and reference-read scope on every action/read. |
| FR-05 | Eligible assigned users approve/reject with server eligibility checks, sequential/parallel aggregation, mandatory rejection remarks and visible per-user timestamps. Manager can force-approve with a mandatory reason, without granting submit rights. |
| FR-06 | Business edits, list edits and re-requesting preserve previous cycles and immutable events; implement approved-content and reset policy only after OPEN decisions. Rejected draft can be edited and explicitly requested as a new cycle. |
| FR-07 | Provide same-rejector withdrawal-and-approval recovery that resumes the existing cycle, preserving prior approvals: when sequential approver #3 withdraws rejection and approves, continue at #4, retaining #1/#2 approvals. Document edits still invalidate/reset according to the edit rules; another parallel rejection remains blocking. USER-CONFIRMED. |
| FR-08 | Ordinary reference readers see server-owned status and read-only mirrored progress. Assigned users get exactly scoped reference reading with revocation, no added write/submit/share/print/export/email capability. |
| FR-09 | Reject submission unless the current required approval is valid for current content, while retaining ordinary permission, Workflow and legacy authorization gates. Guard forged field saves and settings-disable bypass. |
| FR-10 | Append immutable events for request, assignment/list edit, approve, reject, withdraw, reset, override, policy change and reference lifecycle effects; expose a permission-filtered audit report. Version is supplementary only. |
| FR-11 | Deliver email and Notification Log notifications for requested, assignment/actionable, progress, completion, rejection, withdraw and reset events after commit, with durable retries, deduplication and operator recovery. |
| FR-12 | Ship reproducibly through the locked patch mechanism; safely migrate existing sites, retain history, expose errors/queue health, and verify runtime, concurrency and backward compatibility before rollout. |

## 9. Business Rules

| ID | Authoritative rule |
|---|---|
| BR-01 | Only saved, draft (`docstatus=0`), non-single, non-child, non-virtual, submittable DocTypes with compatible fields and lifecycle are eligible. The server refuses unsafe enablement; “doctype-agnostic” is not “all DocTypes without qualification.” |
| BR-02 | Policy is per DocType, not purpose. Material Request's six native values are included equally. Repack handling awaits O-01. No native stock status or purpose is rewritten. |
| BR-03 | Requester is the authenticated requesting user; owner remains native creator. With `allow_self_approval=false`, proposed conservative meaning excludes both requester and owner from normal approval assignment/actions. O-04 must confirm owner treatment. Manager override is an explicit, reasoned exception, not a disguised ordinary self-approval. |
| BR-04 | Each regular `Approval DocType Rule` owns ordered `Approval Rule Approver` rows. Their visible, required Int `Sequence` values must be unique and consecutive from 1 through N; persisted child-row `idx` is not the policy order. A User row resolves to that user; a Role row resolves to eligible users, who share one logical step and for whom any one currently eligible snapshotted member completes it. Across all rows in one cycle, at most 100 unique resolved candidate users are allowed; role provenance and logical step groups remain retained. If resolution yields more than 100 unique users, reject cycle creation with `INVALID_ROSTER`, not `UNASSIGNED_APPROVERS`, and never truncate. Sequential mode allows exactly the smallest pending logical step; parallel mode allows any pending logical step while the request is not rejected. Every logical step must complete; an empty or unresolved step never approves. |
| BR-05 | A rejection immediately blocks normal approvals and submission. Remarks must contain non-whitespace text. The same rejecting user alone can withdraw that user's rejection; no manager impersonation. USER-CONFIRMED recovery resumes the existing cycle with other approvals retained, as specified in section 15. Content changes still invalidate/reset under BR-07. |
| BR-06 | The cycle's mode, self-approval/reset policy, requester, assignment source, resolved candidate roster, role provenance, logical step grouping, and canonical content hash are server snapshots. New role members are not added mid-cycle. Current Role membership, enabled-user status and company/reference permissions are rechecked for every action and approval-only read; a user who loses eligibility loses action/read access while event identity remains. Old superseded cycles and rows are sealed. Actions append ledger events; current projection rows change only through the service. |
| BR-07 | With `reset_on_edit=true`, every persisted business edit during Pending/In Progress invalidates decisions and creates a fresh Pending cycle with all copied approvers Pending, or unassigned if none existed. List edits always reset after initial assignment, regardless of this setting. Approved edits and `false` semantics require O-03; no changed content may silently reuse approval. |
| BR-08 | Submission requires both normal submit authorization/business checks AND current approved, non-superseded cycle with exact content match whenever approval is required. No cycle means deny. Force approval satisfies only this module's gate. Re-check inside the submit transaction, including queued submissions. |
| BR-09 | Disabling/removing a rule cannot release a document with outstanding governed history. Proposed sticky guard keeps its latest governed draft subject to approval until a reasoned manager retirement action explicitly releases that reference. O-05 must approve the retirement policy. Policy edits do not retrospectively change cycle snapshots. |
| BR-10 | Only server service actions may alter approval fields, request/approver projections and ledger. Generic create/update/delete/import of those authoritative records is denied, including System Manager UI/API attempts. Append-only logs are not deleted by normal cleanup, reference deletion or role removal. |
| BR-11 | A single transaction updates reference projection, request/rows, audit event and delivery intents. Reference row lock precedes current request lock; compare expected reference modified value, cycle, revision and hash. Serialize settings activation/retirement before reference locks using a consistent policy-lock order. Competing stale actions fail, never overwrite. |
| BR-12 | Approval-only reading is limited to the current cycle's named reference, permitted field projection and allowed company scope; no linked-document traversal, attachments or generic data listing grant. Revocation is immediate on supersession, completion, cancellation/deletion, removal, or disabled user; ordinary pre-existing access is untouched. |
| BR-13 | Notification intents are committed with events, processed after commit and rechecked for current recipient authorization before sensitive content is included. Old-cycle callbacks cannot change decisions or grant access. Delivery failure never reverses a committed approval. |
| BR-14 | New amendments and copies never inherit authorization. Existing submitted documents retain historic behavior; cancellation follows native permissions and appends an event, closes grants and invalidates any subsequent reuse. Reference deletion with history is blocked by default pending O-06 retention policy. |
| BR-15 | `Approval DocType Rule.assignment_source` is `DocType` by default. `Document` is an explicit per-DocType opt-in to document-level roster editing. `Approval Settings.doctype_rules` links to regular rules; each rule owns its approver rows and explicit `Sequence`. Settings and role membership changes do not rewrite an existing cycle's candidate roster; current eligibility is still rechecked. |

Dates use server timestamps stored consistently with Frappe's installed timestamp conventions, displayed in the user's configured timezone with an explicit timezone in reports. No money calculation, rounding, SLA deadline or currency conversion is introduced.

## 10. Architecture

**PROPOSED delivery:** add `dev/patches/erpnext-approvals-v16.patch` and attach its SHA-256 to ERPNext's existing entry in `dev/versions.json`, preserving its exact upstream commit and the seven-app list. `dev/sync_apps.py:main` already supports one patch per app, checksum verification, reverse detection, apply-check and apply. ERPNext currently has no configured patch; this route is structurally feasible without an eighth app or sync-engine rewrite. Actual patch applicability, new-file behavior on replay and clean reconstruction remain implementation prerequisites.

Patch contents would add `Approvals` to `E/modules.txt`, introduce module files, extend `E/hooks.py` compositionally, and register idempotent schema/settings migrations. `F/installer.py:sync_module_defs` and `F/model/sync.py:sync_for` support the necessary module and navigation imports. No Frappe patch is assumed. If exact read/security requirements cannot be achieved within ERPNext extensions, stop for an architecture decision rather than silently weaken them.

```text
Settings/rule -> eligibility + policy snapshot
Reference draft -> locked approval service -> current cycle + approver projections
                                      |-> immutable Approval Log events
                                      |-> durable notification intents -> worker -> email / Notification Log
Reference validate/before_submit -> same invariant checks
Desk reference fields + Approvals UI -> authorized read/action interfaces
Existing permission / Workflow / legacy authorization -> still required
```

**PROPOSED read boundary:** users with ordinary reference read permission open its normal form. Assigned users without that permission use a read-only reference viewer within Approval Request, backed by a narrowly authorized `read_reference` service, not raw `DocShare`. It returns standard business fields/child rows at permlevel 0, excluding hidden, password, masked, private file and field-restricted content. Link names are displayed without granting linked-record access; protected fields are labeled unavailable. If missing fields prevent a valid decision, the manager must arrange ordinary authorized access or choose another approver; the UI must not imply a complete view.

This viewer is a proposal, not a settled interpretation of “document read access” (O-07). Native DocShare cannot be assumed to meet the no-print/email requirement: `F/permissions.py:has_permission.false_if_not_shared` explicitly allows those from a read share. Assignment must validate manager's ordinary reference access and recipient company/User Permission boundaries; an assignment does not override a deliberate company restriction. Prove the field and permission projection for a second suitable DocType before calling the engine reusable.

## 11. Data Model

All new entities and fieldnames below are **proposed**, subject to collision preflight. Use framework-managed name, owner, creation, modified and modified_by fields, but do not treat them as substitutes for business event attribution. No approval DocType is submittable.

### Settings and rules

| Entity / field | Type and rules |
|---|---|
| Approval Settings | Single; System Manager read/write; no guest access. |
| `doctype_rules` | Table, options `Approval Settings Rule`; each row links to one regular `Approval DocType Rule`; may be empty before activation. |
| `policy_revision` | Int, server-owned, required, initial 1; increments on audited settings changes. |
| Approval DocType Rule.`document_type` | Link DocType, required and unique; immutable key except audited remove/add. The conversion migration validates duplicates before adding the unique Property Setter/index, because schema sync precedes post-model patches. |
| `enabled` | Check, required, default 0; Material Request migration seed becomes 1 only after atomic preflight and activation (section 24). |
| `assignment_source` | Select `DocType\nDocument`, required, default `DocType`. `DocType` uses the rule's ordered approver rows; `Document` explicitly enables document-level roster editing. |
| `approval_mode` | Select `Sequential\nParallel`, required, default Sequential. |
| `allow_self_approval` | Check, required, default 0. |
| `reset_on_edit` | Check, required, default 1; `false` must not be enabled before O-03 is settled. |

No global bypass switch is added. Migration readiness is deployment state, not a user-editable way to skip the gate.

`Approval Rule Approver` is a child DocType owned by one regular `Approval DocType Rule`. Each row has visible, required Int `sequence` (label `Sequence`), `approver_type` (Select `User\nRole`, required, default User), and `approver` (required Dynamic Link controlled by `approver_type`, targeting User or Role). Rule validation requires sequence values exactly 1..N with no gaps or duplicates; runtime ordering uses `sequence`, not framework `idx`. `Approval Settings` links to and opens rules; it does not own approver rows. The rule form exposes the child table as an editable grid.

`Approval Settings Rule` is the child link row for Settings.`doctype_rules`, with required Link `rule` to `Approval DocType Rule`. Preserve legacy rule names/options when converting old child rows into regular documents; preserve each assignment value and its per-DocType order as the new rule's explicit Sequence.

### Approval Request and approver rows

| Field | Type, required/default, and invariant |
|---|---|
| `name` | Server-generated opaque identifier; never use reference name alone. |
| `reference_doctype` | Link DocType, required, immutable per cycle. |
| `reference_name` | Dynamic Link using `reference_doctype`, required, immutable; retain textual identity if legal deletion is later approved. |
| `cycle` | Int, required, >=1; monotonically allocated under reference lock, never reused. |
| `previous_request` | Link Approval Request, nullable, same reference, preceding cycle; no cascade delete. |
| `status` | Select `Pending\nIn Progress\nApproved\nRejected`, required, default Pending; server-owned projection. |
| `approval_mode` | Required Select Sequential/Parallel, immutable policy snapshot. |
| `current_sequence` | Int, default 0 when unassigned/parallel/terminal; sequential smallest pending logical step while actionable. |
| `requester`, `requested_at` | Required Link User / Datetime; authenticated actor/server time for explicit request. Automatic resets preserve original requester and record reset actor separately in events. |
| `policy_revision`, `assignment_source`, `allow_self_approval`, `reset_on_edit` | Required immutable rule snapshots, with exact types matching settings. |
| `reference_owner`, `reference_company` | Owner Link User required; Company Link nullable for generic DocTypes without company; snapshot for attribution, not a permission bypass. |
| `business_snapshot` | Long Text, required canonical JSON of persisted business values and child content/order; protected from generic reads/exports; contains no passwords/secrets. |
| `content_hash`, `snapshot_schema_version` | Data (64 hex SHA-256) / Int >=1, required. Hash is calculated from canonical snapshot, never client-supplied. |
| `reference_modified` | Datetime, required at request/reset; concurrency token, not sole content-integrity check. |
| `revision` | Int >=1, required server-owned; increments on each state/projection change. |
| `is_current`, `is_closed` | Required Check, defaults 1/0; current identifies latest cycle; closed means no further actions, including submit-consumed, superseded, withdrawn or retired. Rejected current cycle is not closed while withdrawal remains available. |
| `closed_at`, `closed_reason` | Nullable Datetime / Select `Superseded\nWithdrawn\nSubmitted\nCancelled\nRetired`; required together when closed. Status retains its last business outcome; closed is never confused with Approved. |
| `approvers` | Table Approval Request Approver; populated from the frozen assignment source when a request is created. It may be empty only while document-level assignment is awaiting a manager or when the configured source has no eligible resolved users; these states remain fail-closed. Automatic business-edit reset with reset true copies the current candidate roster as Pending. Later document-level roster changes create a successor. |
| `override_by`, `override_at`, `override_reason` | Nullable User/Datetime/Small Text; required together for force approval, non-whitespace reason <=2,000 characters. Request status becomes Approved with explicit override evidence; do not falsify approver rows as user-approved. |
| `approved_at`, `rejected_at` | Nullable server Datetime; current projection reflects latest outcome; historical events retain earlier values. |

`Approval Request Approver` retains the requested child DocType and field names: framework child table metadata required; `approver` Link User required; `sequence` Int required and identifies the logical configured step; `source_role` nullable Link Role, fixed for role-expanded candidates and required to recheck current role membership; `status` Select Pending/Approved/Rejected default Pending; `approved_on` and `rejected_on` nullable server Datetime; `remarks` Small Text nullable, <=2,000 characters, required on rejection; `action_revision` Int default 0, server-owned. Multiple candidate users from one role step share one logical step; one currently eligible member completes it, not every member. F2 must retain role provenance and candidate-to-step grouping while rechecking enabled status, current role membership, company/reference permissions and read scope on each action/read. Newly added role members are not added to an in-flight cycle. All these fields are server-owned except the validated roster/action inputs accepted by the service.

New Pending rows have both timestamps null. Ordinary approval sets `approved_on`; rejection sets `rejected_on` and leaves `approved_on` null. Same-rejector withdrawal-and-approval sets status Approved and `approved_on` to the new approval time while preserving the original `rejected_on` in the current row and immutable Reject event. Thus an Approved row can legitimately contain both timestamps; `rejected_on` alone does not mean rejection remains active. The Withdraw Rejection and Approve events retain their own actor/time, prior rejection remarks, before/after row values and new reason. Current `remarks` becomes the withdrawal-and-approval reason; the original rejection remarks remain in the immutable ledger. Automatic resets/new cycles create new Pending rows with both timestamps null; superseded rows never change. Manager override does not fabricate either personal decision timestamp.

Explicit `request_approval` recovery from active content divergence is **PROPOSED under O-03**: after checking ordinary draft write access and expected reference/request versions under the prescribed locks, seal the old cycle as Superseded (`is_current=0`, `is_closed=1`) and atomically create the next current Pending cycle with the exact newly persisted business snapshot, authenticated requester and a roster from the configured assignment source. Record linked Reset/Request events and update reference projections in the same transaction. This is a new assignment boundary; do not reuse the prior cycle's resolved Role membership as if freshly resolved. The same source-resolution rule applies to explicit request after rejected-document editing; automatic reset true continues to copy the current candidate roster as Pending.

### Reference projections

- `approval_status`: read-only, no-copy Select `Not Required\nPending Approval\nApproved\nRejected`; default Not Required is permitted only when server evaluation confirms the gate is not required. Enabled drafts with no cycle display Pending Approval plus “Not requested”; no fabricated request is created.
- `approvers`: read-only, no-copy Table of proposed `Approval Reference Approver` rows (`approver`, `sequence`, `status`, `approved_on`, `rejected_on`, `remarks`, matching child types and timestamp rules above). This table is a projection, not the authoritative roster; it mirrors both decision timestamps, including preserved rejection time after withdrawal-and-approval. All ordinary reference readers can see it, including decision remarks; warn users not to enter secrets in remarks.
- `approval_request`: read-only, no-copy Link Approval Request, nullable until requested; `approval_cycle`: read-only, no-copy Int default 0. These support identity and stale-UI detection.
- The framework permission level for visible projections must match ordinary document readability, not require System Manager. Never overwrite an existing business field with one of these names. Collision requires a mapping/design decision before enablement (not silent prefixing or replacement).

Canonical content includes every persisted business scalar and child row/order, including business custom fields, currency values in their persisted form and allow-on-submit business fields. Exclude only documented framework transport/audit metadata and this module's derived projections; comments, Version and notification rows are separate records, not business edits. Snapshot normalization and the narrow exclusion list require source-reviewed tests; unknown new persisted fields must invalidate rather than be silently ignored. Attachment access is not delegated; if an attachment is material to approval, O-07 must define its inclusion/versioning before such DocType enablement.

### Immutable events and durable delivery

`Approval Log` is both an append-only DocType and the underlying source for a read-only report of the same label. Fields: `request` Link nullable only for policy events; `reference_doctype` Link and `reference_name` Data nullable only for global settings events; `cycle` Int default 0 for policy events; `event_type` Select Request/Assign/List Edit/Approve/Reject/Withdraw Rejection/Withdraw Request/Reset/Override/Policy Change/Submit/Cancel/Retire; `actor` Link User required; `occurred_at` Datetime required server time; `reason` Small Text nullable except mandatory reject/override/withdraw/retire/list-edit/reset justification; `previous_state` and `next_state` Data; `before_hash`, `after_hash` Data nullable; `before_revision`, `after_revision` Int; `event_key` Data required unique; `details` Long Text restricted structured JSON for roster/snapshot differences; `correlation_id` Data required. Actor/time/content are fixed at append. Generic inserts, changes and deletion are denied.

Necessary operational metadata is separate: proposed `Approval Notification Delivery` with immutable `event`, `recipient`, `channel` (Email/In App), `delivery_key` unique, and server-maintained `state` (Pending/Queued/Sent/Failed/Suppressed), `attempt_count`, `next_attempt_at`, `last_error_code`, `provider_reference`, `notification_log`, timestamps. It is not editable audit history and cannot change decisions.

Idempotency uses a proposed `Approval Operation` record: unique `operation_key` scoped by actor and action; `payload_hash`, request/reference identity, result event and minimal result JSON, created time. Never persist raw session tokens. Retain operation keys with their cycle so delayed retries cannot replay an old action.

## 12. Entity Relationships

One Settings contains many links to regular rules, with one rule per DocType; each rule owns an ordered list of User/Role approvers. One reference has many numbered requests and exactly one latest current cycle when history exists. One request has zero or more candidate approver rows, many immutable events, and one preceding request at most. Role-derived candidates retain their source Role and logical step; membership changes do not rewrite the cycle roster, but current eligibility gates every action and approval-only read. One event has many per-recipient/channel delivery intents.

References are not deleted by deleting approval records, and approval history never cascades away with a reference. Removing a user does not erase actor identity: block destructive deletion while ledger links exist, or use an explicitly approved anonymization migration outside this feature. Disablement preserves identity. Copy/amend starts a separate reference identity; `amended_from` remains a native link only.

Projection tables may be rebuilt from current service state and events during authorized repair; the ledger and sealed cycles may not be rewritten to make a repair appear successful.

## 13. Database Indexes

All indexes are **proposed**, to be verified against MariaDB/Frappe migration support:

| Query / invariant | Index / constraint | Justification |
|---|---|---|
| One policy rule per DocType | Unique `Approval DocType Rule.document_type` | Prevent ambiguous policy lookup. Migration validates legacy duplicates before creating this index and persists matching DocField uniqueness metadata for future schema syncs. |
| Cycle allocation/history lookup | Unique Approval Request (`reference_doctype`, `reference_name`, `cycle`) | Prevent duplicate cycles. Reference names must fit the supported index-width budget; verify rather than truncate silently. |
| Current-reference gate | Approval Request (`reference_doctype`, `reference_name`, `is_current`) | One bounded reference lookup; service lock enforces one current cycle, since a normal unique boolean composite would incorrectly restrict historic rows. |
| Dashboard/status lists | Approval Request (`is_current`, `status`, `modified`, `name`) | Filter current lifecycle then paginate deterministically. |
| My assigned action | Approval Request Approver (`approver`, `status`, `parent`) plus logical-step membership; uniqueness must not require every member of one Role step to approve | Fast candidate lookup and roster integrity; current-cycle, role provenance, current membership and logical-step predicates still enforced server-side. |
| Audit/history | Approval Log (`reference_doctype`, `reference_name`, `occurred_at`, `name`); unique `event_key` | Ordered authorized history and duplicate append prevention. |
| Delivery recovery | Unique `delivery_key`; (`state`, `next_attempt_at`) | One channel intent per event/recipient and bounded due-job scan. |
| Retry replay | Unique Approval Operation `operation_key` | Prevent duplicate decisions across request retries. |

Settings rule links are a small singleton child list; the regular rule's unique DocType key is authoritative. Approver Sequence validation is enforced by rule validation; do not add unrelated lookup indexes. Record EXPLAIN results before adding further indexes.

## 14. API Contracts

Every path below is **proposed**, not an existing framework endpoint. Namespace: `/api/method/erpnext.approvals.api.<method>`, corresponding proposed file `E/approvals/api.py`. Require authenticated enabled System User, existing session CSRF protection or native API authentication, and explicit POST-only enforcement for mutations. Never accept caller-selected actor, privilege flags, decision timestamps or computed statuses.

Common mutation input: `operation_id` UUID, `reference_doctype`, `reference_name`, `expected_modified`, `expected_cycle` (0 before first request), and `expected_revision` (0 before first request). Request actions also require `request` except initial request. Reject unknown fields and malformed JSON. Server derives actor, rule, current identity, content and eligibility. Repeat same actor/action/operation and identical payload returns the original result; same key with different payload is a conflict. Authenticate/authorize retries before revealing stored results. Version conflicts are not automatically retried by the UI.

| Method | Inputs beyond common fields | Authority / output |
|---|---|---|
| `request_approval` POST | none | Ordinary draft reader/writer; first request resolves and freezes the configured source into a Pending cycle. An empty DocType source remains unassigned; a `Document` source may await explicit manager assignment. **PROPOSED O-03:** also allow explicit re-request when the current nonclosed Pending/In Progress cycle's persisted content diverges from its frozen snapshot under reset false; require current `request`, `expected_cycle`, `expected_revision` and `expected_modified`, recheck divergence under policy/reference/request locks, seal old cycle as Superseded and return a new current Pending cycle with exact current snapshot and source-resolved candidate roster, without carrying prior decisions or role candidates. An unchanged active cycle remains a conflict for a new operation; identical operation replay returns its recorded result. Explicit request after rejected-document editing likewise resolves the configured source; this recovery does not permit withdrawing an old rejection against changed content. |
| `set_approvers` POST | `approvers:[{approver,sequence}]`, `reason` required for subsequent edits | System Manager plus ordinary reference read; available only when the rule's `assignment_source` is explicitly `Document`. With `DocType`, the rule-owned `Approval Rule Approver` rows and their explicit `Sequence` supply the roster. Subsequent document-level changes return a successor with reset decisions. `approver` is the requested Link User field, not an actor override. |
| `approve` POST | optional `remarks` <=2,000 | Eligible pending assignee; returns current status and next eligible sequence. |
| `reject` POST | required `remarks` <=2,000 | Eligible pending assignee; returns Rejected. |
| `withdraw_rejection_and_approve` POST | required `reason` <=2,000 | Same rejecting user, unchanged content, current rejection. Returns resumed current-cycle outcome, retaining other decisions; sequential #3 proceeds to #4 when #1/#2 already approved. |
| `withdraw_request` POST | required `reason` | Proposed requester with current ordinary write, or scoped System Manager; closes cycle, preserves history, no submit release. Product confirmation included in O-02. |
| `force_approve` POST | required `reason` | Scoped System Manager; explicit override event, current content snapshot, no fake personal approvals. Unassigned/empty roster override requires O-04; proposed require nonempty roster first. |
| `retire_reference_gate` POST | required `reason`, disabled rule required | Proposed scoped System Manager; audited exceptional release under O-05, never implicit rule disable. |
| `get_request` GET | `request` | Authorized request projection, eligible actions and revision; no unrestricted snapshot/secret fields. |
| `read_reference` GET | `request`, `expected_cycle` | Ordinary read projection or proposed approval-only viewer; current-grant check every read. Returns `access_basis`, field visibility warnings and content hash. |
| `list_requests` / `dashboard` / `approval_log` GET | allowlisted filters, cursor, page_length default 20/max 100 | Server permission-filtered data/counts; cursor ordered modified/name or event time/name. Never trust browser filters for Pending Approvals. |

Approval Settings uses the native singleton form/save lifecycle with server-only configuration validation, optimistic revision and policy event append; child/generic APIs cannot bypass that validation. Regular rule configuration saves `Approval DocType Rule` with its rule-owned `Approval Rule Approver` rows; Settings only stores links to those rules. Configured `Sequence` values are validated as 1..N. Runtime mutation APIs do not edit configured policy rosters; `set_approvers` remains limited to rules explicitly using `Document`. Approval Request/Log generic CRUD is denied even when a custom action is allowed.

Success envelope example: `{"message":{"request":"<id>","cycle":2,"revision":3,"status":"In Progress","event":"<id>","replayed":false,"reference_modified":"<server timestamp>"}}`. Pending row details are returned only through authorized projections. No action submits the reference.

Authorized roster/progress responses use the same schema names as storage and reference mirrors: `{"approver":"<User>","sequence":3,"status":"Approved","approved_on":"<server approval time>","rejected_on":"<original rejection time or null>","remarks":"<current decision remarks>"}`. New Pending rows return null for both timestamps. Mutation callers cannot supply either timestamp; `approve`, `reject` and withdrawal actions derive `approver` from the authenticated actor and assigned row. No single combined action timestamp replaces either requested field.

Proposed stable error payload: `{"code":"STALE_APPROVAL","message":"This approval changed. Refresh before acting.","correlation_id":"<id>"}` using native Frappe exception transport plus this safe structured payload. Intended HTTP mappings (implementation verification required): unauthenticated 401; unauthorized 403; unknown/inaccessible identity 404 without existence leakage; stale version/idempotency conflict 409; validation/invalid transition 422; retryable infrastructure failure 503. Codes include `APPROVAL_REQUIRED`, `UNASSIGNED_APPROVERS` (no eligible candidate), `INVALID_ROSTER` (malformed roster or more than 100 unique resolved candidates), `NOT_YOUR_TURN`, `SELF_APPROVAL_DENIED`, `REJECTION_REASON_REQUIRED`, `CONTENT_CHANGED`, `UNSUPPORTED_DOCTYPE`, `FIELD_COLLISION`, `POLICY_RETIRED`, and `DELIVERY_DEFERRED` (nonblocking delivery status, not failed approval).

Use existing site rate limiting if configured; propose no separate infrastructure or unverified quota. Bound remarks, page length and assignment payloads server-side and handle 429 truthfully. The accepted roster cap is at most 100 unique resolved candidate users across rule-owned User/Role rows for one cycle, retaining role provenance and logical step groups; if role expansion exceeds the cap, reject cycle creation with `INVALID_ROSTER`, never truncate. This cap does not resolve O-08 expected-volume or performance-budget questions. Test actual exception mappings before committing them as an external compatibility promise.

## 15. State Machines / Workflows

Status describes approval outcome; `is_current`/`is_closed` describes lifecycle. Never invent a fifth approval status to hide withdrawal/reset semantics.

| Current | Action / actor / guard | Next and transactional effects |
|---|---|---|
| No cycle | Request / authorized draft writer | Pending with the configured source resolved and snapshotted; an empty/missing roster remains unassigned and submit stays denied. |
| Pending unassigned | Initial assignment / scoped manager / valid nonempty roster, only for `Document` source or unresolved configuration | Same cycle Pending; rows Pending, initial current sequence set; notify eligible users. |
| Pending or In Progress | Approve / eligible user / exact snapshot | In Progress if required rows remain; Approved when all rows approve; append event and notifications. First approval of a one-row list may go straight to Approved. |
| Pending or In Progress | Reject / eligible user / required remarks | Rejected; block all normal approvals; retain all other rows. |
| Pending/In Progress | Business edit with reset true / ordinary writer | Seal old cycle as Superseded; create fresh Pending cycle with same roster all Pending; record Reset with business difference/hash; reference save and reset succeed atomically. |
| Any nonclosed current draft cycle with roster | Subsequent list edit / scoped manager | Seal old cycle; new Pending cycle, new roster, all decisions reset regardless of reset setting. Rejected/Approved cycles also reset on list change. |
| Rejected current | Edit / ordinary writer | Record content divergence; leave rejection/history visible, prohibit withdrawal on changed hash; explicit Request Approval seals old cycle and creates a new Pending cycle from the current configured source. |
| Rejected current, unchanged content | Withdraw rejection and approve / same rejector | **USER-CONFIRMED resume:** append withdrawal and approval events; that row becomes Approved; retain other decisions; if another rejector exists remain Rejected; otherwise proceed at smallest pending sequential row, or any pending parallel row, or Approved if all required rows approved. In the confirmed #3 example, #1/#2 remain Approved and #4 becomes eligible. Document edits still invalidate/reset under the edit rules; never restart merely because a rejection is withdrawn. |
| Approved current draft | Business edit / ordinary writer | **PROPOSED O-03:** invalidate approval, seal cycle, create fresh Pending cycle with roster reset; cannot submit changed content. |
| Pending/In Progress with reset false | Business edit / ordinary writer | **PROPOSED O-03:** allow save but preserve snapshot; show Content changed and block every decision/submit until explicit re-request resets. Never claim stale approval covers current content. |
| Pending/In Progress with reset false and persisted content divergence | Explicit Request Approval (`request_approval`) / ordinary draft reader/writer / matching reference modified, request identity, cycle and revision; recheck under locks | **PROPOSED O-03:** seal old cycle Superseded and noncurrent; create successor current Pending cycle with exact current snapshot and roster resolved from the current configured source, append linked Reset/Request events and update reference atomically. Do not carry old role candidates forward. No-divergence active re-request conflicts; stale concurrent requests fail or replay their original operation result. |
| Current draft, not closed | Force approve / scoped manager / reason / valid content | Approved plus override metadata/event; pending/rejected rows retain truthful states. Content mismatch requires a fresh cycle first. |
| Current draft, not closed | Withdraw request / proposed authorized actor / reason | Close as Withdrawn; no submit authorization, display Pending Approval “Request again”; new explicit request starts next cycle. |
| Approved current valid | Submit / ordinary submitter / all native gates pass | Reference submitted; close cycle as Submitted, revoke approval-only grants; retain reference Approved projection/history. |
| Submitted | Cancel / native authorized actor | Native cancel behavior plus Cancel audit and grant cleanup; no reuse for amendment. |
| Latest governed draft, rule disabled | Retire gate / proposed scoped manager / reason | O-05 explicit release; close as Retired and project Not Required only if no enabled rule applies. |

`Pending` means no decisions yet, including assigned awaiting first action; `In Progress` means at least one approval with pending rows and no active rejection. Any active rejection dominates aggregation. Parallel concurrent rejects serialize; if two were independently valid before rejection, the second stale action must refresh and cannot silently create a second rejection through a closed action gate. Multiple rejection rows may still exist through an approved future recovery/import policy; withdrawal aggregation must remain correct for those rows.

```text
Submit?
  ordinary submit permission + Workflow + native validation fail -> deny
  enabled rule OR sticky governed draft?
    no -> native submit
    yes -> current cycle exists AND not closed AND
           (all required rows Approved with nonempty roster OR explicit valid override) AND
           no unresolved rejection outside override AND content_hash matches?
             no -> deny with reason and next action
             yes -> submit atomically, audit, close cycle
```

The server approval service and document lifecycle hooks own transitions. No browser field, Workflow transition label, notification callback or direct Request save can authorize one.

## 16. Roles and Permissions

| Capability | Ordinary reader | Requester with native write | Eligible assignee | Scoped System Manager | Worker |
|---|---|---|---|---|---|
| Read reference status/progress | Yes within native read | Yes | Via native read or scoped viewer | Requires native reference read | Minimal internal delivery projection |
| Read request/history | With current ordinary reference read | Same | Current assigned cycle only; no historic grant after revocation | Within ordinary reference scope | Required event/intent only |
| Request / re-request | No | Yes, draft only | Only with native write, not assignment alone | Only with native write | No |
| Approve/reject | No | Only if independently eligible and self policy allows | Yes when server says eligible | Only if independently eligible | No |
| Withdraw own rejection | No | Only if own active rejection | Same rejector, unchanged content, O-02 | Cannot impersonate rejector | No |
| Assign/list edit / override | No | No | No | Yes with scope and required reason | No |
| Configure settings | No | No | No | Yes | No |
| Submit/cancel/amend | Native permissions AND new gate where applicable; no approval role grants these operations |||||
| Change/delete audit or sealed cycle | No | No | No | No | No |

“Scoped” means an enabled System User with System Manager role and ordinary current reference read, plus assignment policy/company checks. Settings permission alone does not reveal documents. No new broad employee/Desk User read permission on Approval Request or Log may bypass row predicates.

All list queries, reports, direct resource access, linked lookup, counts, exports and custom endpoints must enforce the same visibility. Policy events with no reference are manager-only. Approval-only viewers do not gain request history after completion/removal unless they already have ordinary reference access. Existing independent document access/shares survive approval revocation.

Administrator can bypass native role permission checks, as source documents. Service business validation and immutable-record controllers must still reject unsupported generic edits; database/console administrators remain outside the tamper-resistance boundary and require operational controls.

## 17. Security Requirements

Treat client fields and incoming reference/request identifiers as untrusted. Re-load persisted document and current cycle under lock, authorize actor, and compare expected identity/revision/hash. Reject forged approval status, rows, override attributes and owner/requester changes in normal saves/imports. Derived projection updates require an internal service context that cannot be selected through request arguments; do not trust `ignore_permissions` supplied by a client.

Ordinary application calls, REST resource CRUD, Desk saves, data imports, `frappe.client` calls, Workflow transitions and queued submissions must hit the invariant checks. Audit direct DB update/set-value endpoints and scheduled mutation paths for enabled DocTypes before rollout. Privileged internal SQL/`db_set`, `ignore_validate`, maintenance restores and arbitrary server scripts can bypass lifecycle hooks; prohibit them for governed business changes or add an explicitly reviewed adapter. Unsupported mutation paths are enablement blockers, not claims that `before_submit` catches SQL.

Do not solve delegation with `get_all` plus a caller-controlled user/filter, unrestricted `ignore_permissions`, global role permissions or read DocShares. Query parameters use bound values/allowlisted fields. Escape remarks, user names and reference titles in HTML/email/report output; treat links as untrusted display data and constrain navigation to local valid reference identities. No approval by GET or email URL.

Retain audit independently of reference/Version deletion. Generic deletion/import/bulk edit of the ledger, Request and child rows is denied; enforce controller/service constraints as well as DocPerm. Inspect framework deletion and cleanup utilities before shipping: `F/model/delete_doc.py:delete_doc` can run `on_trash` but also has privileged bypasses. No claim of cryptographic nonrepudiation is made.

Never log business snapshots, sensitive child contents, secrets, auth headers, or email bodies to operational logs. Audit details are permission-filtered; managers' mandatory reasons are visible according to report scope, not public. Notification email should include minimal reference identity/action and authenticated link, not a document attachment or full confidential content.

## 18. UX Requirements

Reuse the installed Desk's forms, lists, dialogs, status labels and responsive conventions. No new visual brand is requested. Final component/layout decisions must be checked against the actual runtime, not inferred from exported JSON.

- **Navigation/home:** Approvals Workspace inside ERPNext, with current `Sidebar` named Approvals, module Approvals, app erpnext, standard export. Home presents four sections: “Pending my action” (eligible, not merely assigned), “Pending by others” (authorized current Pending/In Progress not actionable by me, including manager's unassigned queue), “Recently approved”, and “Recently rejected”. Each count and destination uses the same permission predicate; no site-wide leak through cards.
- **Settings:** System Manager singleton form with links to regular rules. Opening a link shows that rule's visible `DocType`/`Document` assignment source (default `DocType`) and editable User/Role approver grid with visible required Int `Sequence` 1..N. Explain that `Document` explicitly opts into per-document roster editing; role provenance stays fixed while current action/read eligibility is rechecked. Explain default self-approval and reset rules beside fields. Show affected governed drafts before disable/removal; do not offer a misleading “disable to release” shortcut.
- **Request list/detail:** show reference, cycle, requester, mode, status, closed/superseded label and current logical step. Provide a dedicated unassigned state only for document-source cycles awaiting manager assignment or unresolved/empty configured steps. Document-level list editing is a manager action dialog, not editable authoritative child-table CRUD.
- **Reference draft:** saved draft shows Request Approval; unsaved changes require saving first. Before request, show Pending Approval / Not requested for enabled documents. After request, show read-only roster/progress and next action, while preserving native stock status. Business edits display the reset/content-change warning before save; server remains authoritative.
- **Action/rejection:** expose approve/reject only to currently eligible users. Rejection dialog requires remarks, preserves text after validation/network failures, and states that submission stops. Force Approve is visually distinct, manager-only, mandatory reason, explicit exception warning; never label it normal approval.
- **Recovery:** rejected view shows “Edit and request again” and “Withdraw my rejection and approve” when the same rejecting user remains eligible and content is unchanged. Explain the confirmed resume behavior: earlier approvals remain, the withdrawing row approves, and the next pending sequence becomes actionable. Changed content must follow the edit/reset rules instead.
- **Reference reading:** ordinary reader gets normal form; proposed approval-only viewer clearly identifies restricted read-only access, omitted fields and cycle/hash. Revocation replaces contents with “Access ended; refresh or request access” and does not leave stale action controls enabled.
- **Audit report:** filters for reference, cycle, actor, event/date; ordered events show who, when, action and reason. Authorized readers can inspect list/reset/override changes. No edit/delete actions.

### Loading

Use structured placeholders for initial dashboard/list reads and contained busy indication for actions. Disable repeat action while awaiting result; say “Saving approval” rather than fake progress percentages. Cycle and reference version remain visible.

### Success

Confirm recorded outcome and next step: “Approved; awaiting sequence 2” versus “All approvals complete; an authorized user may submit.” Refresh authoritative progress and revision. Withdrawal is a new audit action, not silent undo.

### Error

Keep field errors inline; stale-cycle, lost-access, unavailable field and policy failures persist with recovery instructions. Safe conflict message tells users to refresh and recheck before retrying; network timeout offers “Check latest status” using the same operation ID. Never show raw exceptions or lose typed remarks.

### Empty

First use explains request/assignment workflow. Unassigned is not “all approved”; it may indicate document-level assignment is awaiting a manager or the configured DocType source has no eligible resolved members. No actionable tasks is positive empty; filtered empty offers clear filters. Audit with no events never claims a decision occurred.

### Forms

Mark required user/sequence/reason fields; use native User links restricted to eligible enabled System Users. Trim leading/trailing whitespace for reason validation without deleting meaningful internal text. Proposed 2,000-character reason limit displays remaining length. Preserve input and restore focus after validation.

### Responsive Behaviour

Plan direct checks at 360px and 390px portrait and 1366px desktop widths, plus resize/zoom to 200%. Stack dashboard sections, let reference and user labels wrap, and use accessible horizontal table overflow or labeled detail rows without hiding decision/status. Rejection/manager dialogs must fit a small viewport with reachable actions.

### Accessibility

Use semantic buttons/labels, visible focus, logical tab order, keyboard-operable dialogs and lists, focus trapping/restoration, and announced action/error status. Status has text, not color alone. Use Desk contrast and reduced-motion conventions and adequately sized touch targets. Check long user names, long references and multiline reasons with keyboard and screen-reader semantics.

### Graceful Degradation

Notification failure does not hide a committed decision; show separate delivery warning to authorized managers. Offline or stale views cannot approve. A failed dashboard section offers retry without erasing other authorized content. No optimistic success or background local approval queue.

### Presentation and Predictability

Every view identifies document, cycle and whether it is current, actionable, superseded or closed. Keep stock status, approval status and Workflow state separately labeled. Use familiar Desk interaction patterns; do not present hidden controls as a security mechanism.

## 19. Edge Cases

| Case | Required outcome / planned proof |
|---|---|
| New unsaved draft or direct submit before request | Request requires persisted draft; enabled direct submit fails `APPROVAL_REQUIRED` (T-01/T-02). |
| Empty list, duplicate/disabled user, unresolved Role step, sequence gap | Pending remains unassigned/incomplete and never aggregates true; no empty or unresolved step can authorize submit (T-02/T-03). |
| Owner differs from requester or manager overrides self case | Test O-04-confirmed policy and explicit reasoned exception, no false personal signature (T-03/T-05). |
| Two requests/approvals/list edits or edit-versus-submit race | Same reference lock order and version checks; at most one valid transition per expected version; no duplicated cycles/events (T-06). |
| Business child edit, reordered rows, new custom field, same timestamp | Hash changes or unsupported field blocks; no stale authorization even when `modified` comparison alone would miss it (T-04/T-06). |
| Approve/reject after reset, old email link, stale browser callback | Old cycle/revision rejected; no mutation/access grant (T-06/T-08). |
| Parallel rejectors and withdrawal | Other rejection remains blocking; confirmed resume never clears another user's row (T-05). |
| Rule disabled/deleted or mode/self policy changed mid-cycle | Existing cycle snapshot retained; sticky governed draft cannot bypass submit (T-07). |
| User loses role, disabled, removed or changes company permissions | Keep the in-flight candidate roster and role provenance fixed, but recheck current role membership, enabled status and company/reference permission on every action/read. Revoke approval-only view when scope is lost; retain old event identities. A role member added after cycle creation is not added to that cycle (T-08/T-13). |
| Clone/amend/cancel/delete/rename reference | No copied grant; native cancel respected; history retained; default block rename/deletion with history until approved lifecycle policy (T-09). |
| Notification queue failure after DB commit | Approval remains recorded; durable intent later retries/deduplicates; no phantom sent label (T-10). |
| Session expiry, timeout after success, malformed IDs | Safe authentication/error response, preserved input, operation replay does not act twice (T-06/T-11). |
| Permission collision or unsupported external app lifecycle | Rule enablement blocked, existing fields/gates untouched (T-07/T-12). |

## 20. Failure and Recovery Behaviour

Validation/permission/transition errors are blocking and nonretryable until the actor corrects input, obtains legitimate access or refreshes. Roll back the entire approval transaction, including event/intents and reference projection. Deadlock/connection errors are transient: proposed at most three bounded server retries with jitter only for a transaction known rolled back; use operation idempotency to resolve uncertain commit outcomes. Never blindly retry a committed action.

**PROPOSED durable notifications:** commit one delivery intent per event/recipient/channel, enqueue processing after commit, and let a periodic sweeper recover intent records left Pending by a crash between commit and queue enqueue. Retry transient failures after 1, 5, 15, 60 and 240 minutes, then mark Failed for manager/operator attention and manual retry with the same key. Configuration/address/permanent permission errors stop immediately with a safe code; recipient disabled or scope revoked becomes Suppressed. These schedules are proposals, not claims about native worker retry semantics.

Exactly one Notification Log row and at most one Email Queue insertion per delivery key are application goals; use database uniqueness and worker locking, not only RQ job deduplication. Verify email/Notification Log integration so `NotificationLog.after_insert` does not produce an additional preference-triggered email. Native notification preferences can affect delivery; the implementation must surface suppression and settle whether mandatory business email overrides preferences (O-09).

SMTP delivery cannot guarantee exactly-once receipt after an ambiguous provider acknowledgement. Track queue/provider identifiers and report “delivery uncertain” rather than resending as certain. Never claim “sent” means read. Recovery owner is operator for infrastructure and System Manager for recipient/configuration failures.

Reference reset projection failure rolls back the reference business save; it cannot leave an edited document carrying Approved. Repair jobs may rebuild projections from authoritative records under the same locks and audit a repair; they cannot delete/rewrite sealed history. Restore uses a matched database/files/source set and revalidates outstanding intents before replay.

## 21. Performance Requirements

No measured approval workload or latency baseline exists. Proposed initial qualification workload is 10,000 requests, 100,000 events, 10 approvers per typical request and 100 at the proposed maximum; confirm actual business volume in O-08.

Use bounded paginated queries, indexed current-reference lookups and batched roster/event fetches; avoid one DB query per displayed row. Measure dashboard, pending list, approve/reject and gate timing on the deployed bind-mount/MariaDB configuration with p50/p95 and query counts. Proposed review threshold is no more than 20% regression in ordinary Material Request save/submit latency against the same-site baseline when its rule is disabled; this is a proposed budget, not a measured guarantee. Capture actual costs with enabled rules and choose latency targets from that evidence before rollout.

Do not hold document locks during SMTP/Redis calls or report rendering. Notification backlog must be observable and recoverable without blocking decision transactions. Test index key length and query plans with long actual reference identifiers.

## 22. Observability

Record correlation ID, operation ID, reference identity, cycle/revision, action, actor, result/error code and transaction/delivery latency without logging document bodies or reason text into general logs. The permission-filtered Approval Log is the business evidence; Version may assist diagnosis but is not authoritative.

Expose manager/operator counts for unassigned requests, oldest Pending delivery, retries, permanent failures, suppressed/uncertain deliveries and projection-repair failures. Separate approval rejection (valid business outcome) from infrastructure failure. Alert routing and thresholds require operational ownership in O-08; do not invent an installed monitoring service.

Events carry before/after state and content hashes for race/replay diagnosis. Include denied-action operational records without exposing inaccessible document identity to callers. Audit schema/controller protections and backup retention prevent ordinary cleanup from erasing Approval Log.

## 23. Dependencies

- Exact seven-app lock in section 4, existing MariaDB/Redis/workers/scheduler, authenticated Desk and a configured outgoing email account; no dependency installation is proposed.
- Existing `dev/sync_apps.py`, `dev/bootstrap.sh`, migration/build/restart flow and backup/restore contract. Preserve all three current checksummed patches.
- Blocking user decisions O-01 through O-07 and O-09, plus policy-limit confirmation as specified in section 32.
- Implementation prerequisites: installed-site custom DocType/field/Workflow/permission audit (not performed here); validate stable exception transport, canonical snapshot rules and lock ordering in the pinned runtime; prove scoped read viewer/field/company enforcement; qualify a second suitable DocType without hard-coded Material Request-only authority.
- Verify source and upstream documentation for any APIs not established by the inspected sources before coding. Unverified framework details are prerequisites, not invented facts or runnable-command promises.
- Resolve dirty nested checkout warnings without discarding user work before executing the repository sync/deployment flow.

## 24. Migration / Backward Compatibility

**PROPOSED migration sequence:** back up matching DB, files and site config; apply locked ERPNext patch in an isolated restored site; sync Module Def and module schema/navigation; run a non-skippable `[post_model_sync]` conversion before setup seeding. The conversion validates duplicate DocTypes, orphaned rows and tied legacy ordering; preserves each rule name/options and every approver value/order; writes and exactly verifies rule-owned approver rows and Settings links; only then persists DocField uniqueness metadata and creates the unique index. Retain the physical legacy assignment table as an inactive recovery backup, including on mismatch and reruns after partial destination writes; no active global assignment DocType, controller or Settings field may use or expose it. Database and backup access can still expose its data, so restrict access and account for its retention risk. Do not delete the table or its retained backup data without a separately defined safe lifecycle and explicit authorization. Then create settings disabled; preflight actual custom fields, permissions, workflows, mutation paths and historical drafts; add projection fields idempotently; backfill display state from server policy; then atomically activate the seeded Material Request rule after approval.

The final enabled seed covers all six native purposes, not only Purchase. Existing submitted/cancelled records are grandfathered: do not invent retroactive approval events or mutate their stock status. Existing drafts have Pending Approval / Not requested after activation and cannot submit until approved. Activation occurs under maintenance/controlled writes so no submit can slip between schema installation and gate readiness.

Pre-existing `approval_status`/`approvers` fields with other meanings block that DocType's enablement and require an approved mapping. HRMS Expense Claim is an example requiring review, not an automatic overwrite target. This configuration addition is additive: convert legacy Settings child rules to regular rules linked by Settings and transfer flat legacy assignment rows into each rule's owned `Approval Rule Approver` table with consecutive explicit `Sequence`; do not rewrite existing Approval Request cycles, candidate rosters, decisions or snapshots. New request cycles use the saved assignment source; role provenance stays fixed while current eligibility is rechecked. Migration replay must preserve rule identity/options, all approver values/order, requests, event keys and any changed native fields; seed only missing records. Do not enable other domains implicitly.

Disabling a rule stops new requests for previously ungoverned documents, but does not silently release existing governed drafts (BR-09/O-05). Enabling a rule applies to all future draft submissions, including old drafts, unless a separately approved migration cohort rule exists.

There is no safe code-only downgrade after schema/data changes (`README.md`, `docs/operations.md`). Roll back by restoring matched source lock/patch, database/config and file backups while writes are stopped. Removing the patch or sidebar is not rollback and may orphan/delete standard navigation. Preserve the post-deployment audit backup under controlled access before restore; communicate that restoring a previous DB loses decisions made after that backup. Do not roll back simply to bypass a pending rejection.

## 25. Implementation Phases

These are the canonical planned phases, not separate layer specs. They are sequential because they share service invariants, hooks, schema and migration. Each phase must leave a coherent usable test-site slice; no phase grants production rollout. All OPEN blockers affecting a phase must be resolved first.

### P1 — Explicit Material Request request-to-submit slice

- **Outcome:** manager can configure a regular per-DocType rule with ordered User/Role approver rows, user requests a saved draft, the configured source creates the cycle roster (or leaves an explicitly document-sourced cycle awaiting assignment), currently eligible users approve and an ordinarily authorized user submits; never-requested submit is blocked.
- **Prerequisites:** O-01/O-03/O-04/O-05/O-06/O-07 resolved; deployment and installed-metadata preflight.
- **Changes:** patch/lock integration, module/settings/entities, minimal navigation/request detail/reference fields, immutable events, safe read surface, transaction/version guard, basic sequential gate and request/approval/completion intents. Include enough edit/delete protection that no partial slice exposes a known bypass.
- **Coverage:** FR-02/03/04/08/09; BR-01/02/03/04/06/08/09/10/11/12.
- **Files:** existing `dev/versions.json`, `E/hooks.py`, `E/modules.txt`; proposed patch, `E/approvals/doctype/*`, `api.py`, `service.py`, migration and tests.
- **Acceptance:** AC-01/02/03/04/07/08/09; T-01/02/03/06/07/08/12.
- **Verification/evidence:** proposed isolated-site test procedures in section 27; record gate denial and successful explicit submission with role-separated users, patch checksum/replay output and runtime navigation/actions. No implementation evidence exists yet.
- **Parallel work:** none at phase level; independent test-case drafting can occur without shared-file writes.

### P2 — Complete decision and content-change lifecycle

- **Outcome:** user can complete parallel approval, reject/recover, reset on edit/list changes and use explicit manager override without stale approval reuse.
- **Prerequisites:** P1 accepted; O-02/O-03/O-04/O-06 resolved.
- **Changes:** parallel aggregation, mandatory rejection/override reasons, user-confirmed rejection-withdrawal resume, proposed whole-request withdrawal once authorized, snapshot invalidation for all covered business edits, sealed history, lifecycle protections and user-facing recovery.
- **Coverage:** FR-05/06/07; BR-03/04/05/06/07/08/10/11/14.
- **Files:** proposed service/API/controllers, reference integration and action dialogs/tests within the same patch.
- **Acceptance:** AC-03/04/05/06/07/09; T-03/04/05/06/09.
- **Verification/evidence:** planned integration races, reject/edit/re-request and withdrawal sequences, direct forged-save denial and long-text dialogs in real Desk. Capture old-cycle rows before/after to prove sealing.
- **Parallel work:** follows P1; state transitions, data and UI shared-write conflicts prohibit independent implementation of contradictory policies.

### P3 — Complete module visibility, audit and delivery recovery

- **Outcome:** users operate all home/list/report surfaces with correct scope; committed outcomes deliver both channels or surface recoverable failure without duplicating decisions.
- **Prerequisites:** P2 accepted; O-07/O-08/O-09 resolved.
- **Changes:** final Workspace/Sidebar/Home, Pending Approvals, audit report, durable delivery processor/sweeper/manual retry, notification preference behavior and metrics. Extend P1 delivery intents rather than replacing them.
- **Coverage:** FR-01/10/11; BR-10/12/13.
- **Files:** proposed module workspace/sidebar/page/report exports, notification delivery controller/worker, hook additions and tests.
- **Acceptance:** AC-08/09/10/11; T-08/10/11.
- **Verification/evidence:** planned recipient/permission filtering, failed worker/recovery/dedup scenarios, audit CRUD denial, direct runtime desktop/mobile/keyboard/state checks.
- **Parallel work:** follows P2; a separate audit test may run on a separate isolated site, not mutate shared fixtures.

### P4 — Reproducible rollout and reusable-DocType qualification

- **Outcome:** operator can reproduce and migrate the feature from the root repository, preserve native gates/history, activate safely and recover a failed rollout.
- **Prerequisites:** P3 accepted, all blocking choices closed, named rollout approval and backups.
- **Changes:** migration replay, actual-volume query qualification, second suitable DocType test, Repack coverage if O-01 approves it, operations/recovery instructions and evidence reconciliation.
- **Coverage:** FR-12; BR-01/02/08/09/11/12/13/14.
- **Files:** root patch/lock and operations docs; proposed test/migration files carried by patch.
- **Acceptance:** AC-01/07/10/11/12; T-01/06/07/09/10/11/12.
- **Verification/evidence:** planned clean reconstruction, double migrate, seven-app count, checksum tamper failure, controlled activation, native Workflow/legacy authority regressions, backup restore rehearsal and target-runtime integrated flow.
- **Parallel work:** final integration depends on all earlier phase evidence; no concurrent live-site deployment or rollback tests.

## 26. Files Expected to Change

Paths under `E/` are upstream patch targets, not permission to deliver ignored local edits.

| Existing / proposed path | Purpose / expected change / phase |
|---|---|
| Existing `dev/versions.json` | Attach reviewed ERPNext patch/hash, retain seven commits; P1/P4. |
| Proposed `dev/patches/erpnext-approvals-v16.patch` | Persistent module, hook, schema, assets and tests payload; P1–P4. |
| Existing `E/modules.txt` | Add Approvals; P1. |
| Existing `E/hooks.py` | Compose lifecycle/client/worker hooks without replacing company restrictions or existing events; P1–P3. |
| Existing `E/patches.txt` | Register proposed idempotent setup migration where compatible with migration ordering; verify first; P1/P4. |
| Proposed `E/approvals/__init__.py`, `api.py`, `service.py`, `permissions.py`, `notifications.py` | Module/API/authority/scope/delivery; P1–P3. Split only as responsibility requires. |
| Proposed `E/approvals/doctype/{approval_settings,approval_settings_rule,approval_doctype_rule,approval_rule_approver,approval_request,approval_request_approver,approval_reference_approver,approval_log,approval_notification_delivery,approval_operation}/` | Standard controller/schema/client/test exports as appropriate; child entities do not need meaningless UI/controllers; P1–P3. Retire legacy `approval_assignment_step` after conversion implementation is reviewed. |
| Proposed `E/approvals/workspace/approvals/approvals.json` and `sidebar/approvals/approvals.json` | Workspace and current standard Sidebar; P1/P3. |
| Proposed `E/approvals/page/approvals_home/` and `report/approval_log/` | Authorized home and immutable event report; P3. |
| Proposed `E/public/js/approvals.js` | Shared reference-form integration for enabled DocTypes; verify installed hook loading path before adoption; P1/P2. |
| Proposed `E/patches/v16_0/migrate_approval_rule_rosters.py` and `setup_document_approvals.py` | Non-skippable legacy conversion before idempotent setup/backfill/activation readiness; verify migration order and destination reconciliation; P1/P4. |
| Existing `docs/operations.md` | Authorized deployment/activation/recovery notes; P4. |

Changing `dev/sync_apps.py`, `dev/bootstrap.sh`, Frappe, native Material Request purpose options, or adding an eighth app is not presumed necessary. If tests reveal a necessary change, record a reviewed architecture amendment before expanding scope. No implementation file is changed by authoring this spec.

## 27. Testing Strategy

The following are **planned verification procedures**, not executed tests or verified commands. Use a disposable isolated site restored from representative data with enabled test users: native writer/submitter, requester distinct from owner, sequential/parallel assignees without write, scoped manager, unrelated reader, restricted-company user, disabled user and guest. Never test destructive rollback or outbound email against the live site.

| Test | Setup / action / expected evidence |
|---|---|
| T-01 Scope/seed/reusability | Inspect actual installed metadata; migrate twice; Material Request rule covers each six native purposes; no stock-purpose mutation; second suitable submittable DocType passes same workflow; Repack follows O-01, or remains explicitly blocked. Unsupported/colliding entity enablement fails. |
| T-02 Request/gate | Save freely before request; attempt Desk/API/import/Workflow/queued submit without request and with an empty/unresolved source: denied. Explicit request makes exactly one Pending cycle and snapshots the configured source; `DocType` resolves the rule's explicitly sequenced User/Role rows, while `Document` source awaits authorized document-level roster entry. Full approval then separately authorized submit succeeds. |
| T-03 Eligibility | Test duplicate/disabled/guest users, Role membership expansion, one currently eligible member completing a Role step, fixed candidate roster after membership changes, role-provenance checks, company-scope changes, explicit Sequence order, not-your-turn, nonassigned action, requester/owner differences, self policy, and manager without native submit. Reject duplicate/gapped/invalid Sequence and >100 unique resolved users with `INVALID_ROSTER`; distinguish empty/unresolved roster as `UNASSIGNED_APPROVERS`. Verify failures do not append successful decision events. |
| T-04 Content safety | Change scalar, child, custom field and child order in Pending/In Progress/Approved; test reset true, confirmed reset false policy and same-value save. Under proposed reset false, save changed active content, prove decisions/submit fail, then call `request_approval` with current identity/versions: old cycle seals unchanged, exactly one new current Pending cycle snapshots persisted content and resolves the configured source. Verify no old Role candidates are carried forward, unchanged active re-request conflicts, stale/replayed/concurrent recovery does not duplicate successors, and rejected edit/re-request also uses the configured source. Old rows remain sealed; stale hash never submits. |
| T-05 Decision recovery | Complete sequential/parallel paths; require rejection reason; confirm no normal action while rejected; #1/#2 approve, #3 rejects then the same #3 withdraws-and-approves, #4 becomes eligible and #1/#2 remain Approved in the same cycle; another user cannot withdraw; edits still invalidate/reset; multiple-rejector fixture remains rejected until all rejections resolved; override reason persists without falsely signing users' rows. Verify `Approval Request Approver.approver` and distinct `approved_on`/`rejected_on` fields in storage, authorized API responses and reference mirror: Pending both null, reject only rejected time set, withdrawn-and-approved row retains original rejected time plus new approved time, original rejection remarks/time remain in immutable events, new cycle rows clear both times, and override fabricates neither. |
| T-06 Concurrency/idempotency | Simultaneously request twice, approve twice, reject-versus-approve, approve-versus-edit/list-edit/submit, settings-disable-versus-submit; replay identical/different operation payloads and stale callbacks. Verify one valid cycle/action per version, no duplicate event/delivery keys, rollback consistency and no deadlock-order inversion. |
| T-07 Configuration/native gates | Enable/disable/remove/change rule; pending history stays guarded; test policy revision conflict, field collisions and unsafe mutation adapters. Verify ordinary permissions, active Workflow and existing Authorization Control continue denying their own invalid submissions independently. Do not invent a Material Request Authorization Control call that source lacks. |
| T-08 Read isolation/revocation | Compare form/API/list/report/count/export/direct child access for ordinary readers, current assignees, unrelated/company-restricted users, disabled user and guest. Approval-only viewer reads exact permitted projection but cannot write/submit/share/print/email/export, fetch attachments/linked docs or browse other references; revoke on every lifecycle boundary; independent ordinary access survives. |
| T-09 History/lifecycle | Attempt generic insert/update/import/delete/bulk delete for Request/Log/rows as user/manager/Administrator via ordinary application paths. Test cancel/amend/copy/rename/delete, no-copy fields and history links. App-owned audit survives Version/notification cleanup; tested privileged bypasses are documented operational exclusions, not called protected. |
| T-10 Notification failures | Use captured test email, fail Redis after commit, crash worker between enqueue/send/mark, run sweeper/retry twice, disable recipient, reset before callback and test preferences. Exactly one in-app row/queue insertion per key, safe suppression and honest ambiguous SMTP status; approval remains committed. |
| T-11 Runtime UX/accessibility | In intended Desk browser, exercise each section-18 screen at 360/390/1366 widths, 200% zoom, long names/references and 2,000-character remarks; test keyboard/focus/hover, loading/empty/error/disabled/success, session expiry, resize and slow/offline actions. Capture actual state/action/result and repair/retest evidence. |
| T-12 Delivery/migration/performance | In clean checkout/site prove patch SHA/apply/reverse/reapply and idempotent migrations, retained seven apps/native settings, disabled/unconfigured startup, controlled activation, EXPLAIN/query counts/latency baselines, matched backup restore and audit-loss warning. Seed representative legacy rules/assignments; verify exact rule names/options and per-rule approver values/order, reject orphan/duplicate/tied-index sources without deleting legacy storage, and reconcile partial destination writes on rerun. Verify the legacy table and its data remain intact as an inactive recovery backup after success, failure and replay; no active global assignment DocType, controller or Settings field uses or exposes it. Verify database and backup access restrictions and documented retention risk; deletion requires a separately defined safe lifecycle and explicit authorization. No bench-only artifacts may be required. |
| T-13 Assignment configuration | In Desk, save a regular rule's `DocType` source and explicit `Document` opt-in plus ordered `Approval Rule Approver` rows; verify visible required Int `Sequence` values persist as 1..N and reject gaps/duplicates. Verify Settings links open regular rules. Resolve Role members at request creation, keep candidate roster/provenance fixed, deny action/read after role or company scope loss, prevent post-creation members from joining, and let any currently eligible snapshotted member complete the logical Role step. Schema sync leaves existing cycles unchanged. |

Unit tests cover eligibility, aggregation, snapshot normalization, excluded fields and payload validation. Database integration tests cover uniqueness, locks, transactional event/outbox writes and migration replay. API/security tests use actual authenticated transports, not only direct Python calls. E2E proves user-visible request/assign/approve/reject/reset/submit and all visibility boundaries. Native regression tests include Material Request business validations plus independently configured Workflow/legacy-authorization examples. No test layer is excluded for this security-sensitive cross-layer feature.

Implementation must first verify the pinned bench test runner and test-site safeguards; a possible `bench --site <isolated-test-site> run-tests --app erpnext --module <new-test-module>` invocation is **proposed and unexecuted**, not a verified project command. Build/migrate/backup examples in `docs/operations.md` are inspected documentation, not commands executed during authoring.

Evidence should be recorded against these test IDs in the eventual authorized implementation review/PR and linked from section 31. Until direct runtime proof exists, UI verification is **BLOCKED / UNVERIFIED**; a spec does not supply that proof.

## 28. Acceptance Criteria

- **AC-01:** Given the locked seven-app deployment and clean isolated site, when feature migrations run twice, then the module/navigation/rule exist once, all six native Material Request purposes are covered, legacy rule identity/options and all approver values/order survive exact conversion, previous settings survive, and no eighth app or bench-only dependency appears.
- **AC-02:** Given an enabled saved draft, when its writer requests approval, then one Pending cycle records actual requester, content and a fixed candidate roster from the configured source; `Document` source may await explicit manager assignment, and an empty roster never authorizes submit. Pre-request edits remain allowed.
- **AC-03:** Given a valid roster, when assigned users act, then server enforces mode, logical step order, one-currently-eligible-member completion for Role steps, enabled-user/current-role/self policy and nonempty aggregation; unrelated users and assignee-only submit attempts fail. Storage, API and reference mirror retain `Approval Request Approver` field names `approver`, `approved_on`, `rejected_on`; Pending clears both times, rejection records its own time, withdrawal-and-approval preserves rejected time and records new approval time with original remarks/time retained in the ledger. Role provenance is retained for current eligibility/read checks without refreshing the cycle roster.
- **AC-04:** Given active/approved content or roster changes, when saved under the confirmed edit policy, then stale authorization is invalidated, sealed cycles remain unchanged, and only current exact-content approval can pass submission. If proposed reset false recovery is approved, a version-checked explicit `request_approval` on divergent active content must seal the old cycle and atomically create exactly one current Pending successor with exact persisted snapshot and roster from the configured source, without carrying old role candidates/decisions; unchanged active re-request conflicts and stale/replayed recovery cannot create duplicate successors. Rejected edit/request behavior follows the same source-resolution rule.
- **AC-05:** Given sequential #1/#2 approved and #3 rejected, when the same #3 withdraws rejection and approves unchanged content, then the same cycle resumes at #4 with #1/#2 approvals retained. Missing reason or unauthorized withdrawal fails; another parallel rejection remains blocking, and business edits still invalidate/reset under the edit rules.
- **AC-06:** Given a scoped manager override, when reason is absent it fails; with valid reason/content it records an explicit override and truthful rows, without bypassing native submit permission, Workflow or legacy authority.
- **AC-07:** Given concurrent/stale requests, forged fields or settings changes, when actions or submission occur through supported transports, then there is at most one valid current transition and no unapproved submit, duplicate cycle or half-written event/projection.
- **AC-08:** Given ordinary readers, assigned approval-only users and unrelated/restricted users, then each sees exactly its authorized projection; action eligibility and revocation are enforced on every server read/action, with no new write/submit/share/print/email/export/linked-record access.
- **AC-09:** Given any decision/reset/list edit/withdraw/override/lifecycle action, then actor/time/reason and state are durably appended; generic CRUD, cleanup and permitted reference lifecycle operations cannot erase audit history.
- **AC-10:** Given a committed event and transient/permanent delivery failure, then notification recovery produces deduplicated in-app/email intents, exposes delivery uncertainty/failure and never rolls back or repeats the approval action.
- **AC-11:** Given Home, lists, Settings, reference/action/recovery screens and audit report, then direct target-runtime desktop/mobile/keyboard checks demonstrate all specified states, usable long content and permission-filtered counts/navigation.
- **AC-12:** Given representative existing drafts/submitted data and native gates, then controlled activation blocks bypass, history/fields/native behavior survive migration, second-DocType qualification succeeds, and matching backup restore is rehearsed with explicit data-loss limits.
- **AC-13:** Given an enabled regular DocType rule linked from Approval Settings, when System Manager saves it, then its source defaults to `DocType`, editable rule-owned User/Role rows persist with visible required Int `Sequence` values exactly 1..N, and selecting `Document` is the only opt-in to document-level roster editing. Duplicate/gapped sequences fail validation. Role candidates and provenance are fixed at request creation; current role membership, enabled status and company/reference permission are rechecked on every action/read; one currently eligible snapshotted member completes the logical step. More than 100 unique resolved candidates fails with `INVALID_ROSTER`. Schema sync does not rewrite existing cycles.

| Requirement | Owning phase | Acceptance | Verification |
|---|---|---|---|
| FR-01 | P3 | AC-11 | T-08/T-11 |
| FR-02 | P1 | AC-01/12/13 | T-01/T-07/T-12/T-13 |
| FR-03 | P1 | AC-02 | T-02/T-06 |
| FR-04 | P1 | AC-03/04/13 | T-03/T-04/T-13 |
| FR-05 | P2 | AC-03/05/06 | T-03/T-05 |
| FR-06 | P2 | AC-04 | T-04/T-06 |
| FR-07 | P2 | AC-05 | T-05 |
| FR-08 | P1 | AC-08/11 | T-08/T-11 |
| FR-09 | P1 | AC-02/07/12 | T-02/T-06/T-07 |
| FR-10 | P3 (P1 ledger foundation) | AC-09 | T-09 |
| FR-11 | P3 (P1 intents) | AC-10 | T-10 |
| FR-12 | P4 | AC-01/12 | T-01/T-12 |
| BR-01/02 | P1, qualified P4 | AC-01/12 | T-01/T-12 |
| BR-03/04 | P1, completed P2 | AC-03/06 | T-03/T-05 |
| BR-05 | P2 | AC-05 | T-05 |
| BR-06/07 | P2 (P1 snapshots) | AC-04/09 | T-04/T-09 |
| BR-08/09 | P1, regressed P4 | AC-02/07/12 | T-02/T-06/T-07 |
| BR-10 | P1, report P3 | AC-09 | T-09 |
| BR-11 | P1, regressed P2/P4 | AC-07 | T-06 |
| BR-12 | P1, completed P3 | AC-08 | T-08 |
| BR-13 | P3 | AC-10 | T-10 |
| BR-14 | P2, migration P4 | AC-09/12 | T-09/T-12 |

## 29. Rollout Strategy

Obtain explicit implementation approval and close blocking decisions first. Build and verify in an isolated restored site; preserve the current seven-app lock and patches. Operator backs up matching database/config/files and captures source/patch hashes, then performs controlled schema installation with new rules disabled until preflight finishes. Activate Material Request atomically under restricted writes; test each native purpose and the full role-separated approval flow before reopening ordinary submission.

Monitor gate denials, unauthorized access, current-cycle uniqueness, stale-content attempts, unassigned backlog and notification failures. Rollback triggers include any approval bypass/data leak, unretained audit, migration corruption or unresolvable deployment replay failure. Stop writes, retain incident/audit evidence and restore the matched release/backup; never “fix” by switching off a rule or deleting a rejection.

Expansion beyond Material Request is deliberate per-DocType qualification. If Stock Entry is approved for Repack, explain that the requested rule schema covers all Stock Entry purposes, not just Repack; otherwise request a separate scope amendment rather than sneaking in purpose selection.

## 30. Definition of Done

Implementation is done only when all FR/BR and AC have source/test/runtime evidence, blocking decisions have recorded user authorization, deployed schema/permissions match this contract, concurrent/forged paths cannot bypass the gate, retained history and recovery are demonstrated, and clean deployment requires no ignored bench edits.

Direct UI runtime/interaction verification, migration/replay/restore, native-gate regressions, scoped read revocation and notification failure recovery are mandatory. Missing proof is BLOCKED / UNVERIFIED, not a passing static check. Reconcile this spec with authorized implementation changes before final acceptance. No commit, deployment or implementation approval is implied by saving this planned document.

## 31. Progress

This table is the canonical phase tracker for this single spec. Spec authoring is not implementation progress.

| Phase | Actual state | Blocker | Implementation evidence | Next action |
|---|---|---|---|---|
| P1 | planned | O-01/O-03/O-04/O-05/O-06/O-07; runtime preflight; implementation approval | None | Review blocking scope and safety choices. |
| P2 | planned | P1 acceptance; O-02/O-03/O-04/O-06 | None | Implement confirmed rejection resume after authorization; resolve whole-request withdrawal and edit semantics. |
| P3 | planned | P2 acceptance; O-07/O-08/O-09 | None | Confirm viewer/delivery policy and operational owner. |
| P4 | planned | P3 acceptance; all blocking choices; rollout approval | None | Qualify reproduction/migration/runtime before activation. |

## 32. Open Questions

These questions intentionally remain visible. “Ready for review” does not mean they are resolved.

| ID / owner | Question, proposed option and tradeoff | Impact / gate |
|---|---|---|
| O-01 / Aslam | Repack is Stock Entry, not Material Request. Proposed: keep all six native Material Request purposes; add Stock Entry as separately enabled, qualified DocType if Repack is required. That covers all Stock Entry purposes because rule selection is out of scope. Alternative: defer Repack explicitly; do not invent a Material Request purpose. | Blocking product scope before P1 approval and Repack acceptance. |
| O-02 / Aslam | Confirm the separate proposed whole-request withdrawal action and whether requester with native write and/or scoped manager may use it. Rejection withdrawal-and-approval is already USER-CONFIRMED to resume, not restart; that decision is not open. | Blocking whole-request withdrawal only in P2; not a blocker for confirmed rejection-resume semantics. |
| O-03 / Aslam with implementer | Proposed: any approved business edit invalidates approval into a new cycle; reset false permits edits but freezes prior snapshot, blocks action/submit on divergence, and permits explicit guarded `request_approval` recovery on divergent active Pending/In Progress content. Recovery checks current identity/versions under locks, seals old cycle and creates an exact-snapshot current Pending successor with roster resolved from the configured assignment source, never carrying prior cycle Role candidates. Automatic reset true instead copies the current candidate roster as Pending; rejected edit/request uses the configured source for its successor. Alternative for false: lock business edits until withdrawal/new cycle. Never approve live changed content from stale decisions. Confirm business-field canonicalization/attachment semantics. | Blocking content-integrity contract before P1, both setting modes; the proposed recovery path is specified, not implicitly forbidden by the active-request conflict rule. |
| O-04 / Aslam | Does self mean requester only or both requester and owner? Proposed both, with explicit reasoned manager force-approval exception. Proposed require nonempty assigned roster before override; alternative allow override of unassigned request, but label exception and never rely on empty aggregation. | Blocking identity/override policy before P1. |
| O-05 / Aslam | Proposed disabled rule cannot release governed drafts; explicit reasoned per-reference retirement is required. Alternative: prohibit disable/removal while any governed draft exists. Confirm what authority may release an otherwise rejected draft. | Blocking anti-disable-bypass lifecycle before P1. |
| O-06 / Aslam/operator | Proposed block reference rename/deletion once approval history exists; use native cancel/amend with retained identity. If lawful deletion/anonymization is needed, define durable identity/tombstone and retention period explicitly. No automatic audit purge is proposed. | Blocking retention/lifecycle before P1; no legal retention duration assumed. |
| O-07 / Aslam with implementer | Approver without ordinary read: accept proposed restricted reference viewer, or require native form access? Native read DocShare can confer print/email and merges unrelated grants. Confirm field, attachment, linked-record and company boundaries; prove exact permission behavior on pinned runtime. If native form is mandatory and no extension meets it, return for architecture authorization. | Blocking access architecture before P1; do not claim grant safety from source alone. |
| O-08 / Aslam/operator | Confirm expected volume, performance budgets, alert routing and recovery owner. The accepted cap is 100 unique resolved candidate users per cycle; its suitability for expected volume and performance remains unverified. Proposed 20% disabled-rule regression threshold and notification retry schedule need measurement/operational review. | Limits blocking affected implementation; latency/alert tuning blocking rollout, not draft review. |
| O-09 / Aslam/operator | Are both notification channels mandatory regardless of user preference, or should preference suppression be visible? Proposed honor native preferences with explicit suppressed status, while always creating the authorized in-app business notification. Verify avoidance of double email. | Blocking delivery behavior in P3. |
| O-10 / implementer | Installed metadata/Workflow/customization audit, patch replay with new files, migration ordering/index widths, actual error transport, canonical snapshot, supported mutation adapters and permission projection remain untested. | Implementation prerequisites and enabling blockers; no invented framework guarantees. |

## 33. Decision Log

| Date / ID | Classification and decision | Rationale / evidence / authorization |
|---|---|---|
| 2026-11-15 D-01 | REQUIRED: one planned spec with vertical phases; no implementation or extra tracker. | Supplied builder task; initial spec scan found no historical specs. |
| 2026-11-15 D-02 | SOURCE FACT: exact commits and versions in section 4. | `dev/versions.json`, nested `git rev-parse HEAD`, `F/__init__.py`, `E/__init__.py`; local settled facts, no browsing required. |
| 2026-11-15 D-03 | PROPOSED: checksum-pinned ERPNext patch for persistent Approvals module; no eighth app. | `dev/sync_apps.py:main` supports patch/hash per app; `dev/bootstrap.sh` fixes seven-app setup. Structural feasibility inspected; actual patch replay not tested. |
| 2026-11-15 D-04 | SOURCE FACT: use `Sidebar`, not blindly Workspace Sidebar. | `F/model/sync.py`, `F/desk/doctype/sidebar/sidebar.json`, inspected QMS export; module import from `F/installer.py:sync_module_defs`/`F/migrate.py`. |
| 2026-11-15 D-05 | SOURCE FACT / OPEN: six native Material Request purposes; Repack belongs to Stock Entry. | Material Request and Stock Entry schemas; O-01 requires product confirmation. |
| 2026-11-15 D-06 | REQUIRED: named approval cycles supplement native permission, Workflow and legacy authorization; fail closed before any request. | Supplied requirements; `F/model/document.py`, `F/model/workflow.py`, `E/hooks.py`, `AuthorizationControl.validate_approving_authority`. |
| 2026-11-15 D-07 | REQUIRED: immutable event audit, initially unassigned request, manager roster and mandatory reasoned override. | Supplied requirements; Version/notification retention is not authoritative approval evidence. |
| 2026-11-15 D-08 | USER-CONFIRMED: same rejector withdrawing rejection and approving resumes the existing cycle, retaining prior approvals. | User explicitly selected “Resume at #4 (Recommended)” after sequential #3 rejects then withdraws-and-approves; #1/#2 approvals remain. Document edits still reset according to the rules. Whole-request withdrawal authority remains separately OPEN O-02. |
| 2026-11-15 D-09 | PROPOSED / OPEN: approved-edit invalidation, reset false snapshot safety, sticky disabled-rule guard and exact read viewer. | O-03/O-05/O-07; prevents stale approval, disable bypass and overbroad read sharing. No settled user policy invented. |
| 2026-11-15 D-10 | SOURCE FACT: dirty nested roots and unrelated root changes retained; no runtime verification performed. | Read-only status/diff inspection and `.gitignore`; no installs, commits, board edits or live mutations authorized by this task. |
| 2026-11-15 D-11 | DRAFT CORRECTION: specify guarded active-divergence re-request and retain requested child schema names with separate decision timestamps. | Gauntlet round-2 C2/C3 correction request. O-03 remains a proposal; explicit re-request starts unassigned while automatic reset true copies the roster. `Approval Request Approver.approver`, `approved_on` and `rejected_on` preserve user-requested naming and rejection history without a lossy combined timestamp. |
| 2026-11-16 D-12 | USER-CONFIRMED semantics retained: per-DocType ordered User/Role steps are the default assignment source; document-level roster editing is opt-in via `assignment_source = Document`; one currently eligible snapshotted member completes a Role step. Its flat Settings-owned storage assumption is superseded by D-13. | Explicit task decision and §19 eligibility rule. The original flat `Approval Settings.assignment_steps` / child-`idx` arrangement is retained here only as historical rationale; D-13 records the corrected ownership and explicit Sequence contract. This still supersedes the unassigned-by-default portions of D-07/D-11. |
| 2026-11-16 D-13 | USER-CONFIRMED architecture correction: `Approval DocType Rule` is regular; each rule owns ordered `Approval Rule Approver` rows with visible required Int `Sequence` 1..N; Approval Settings links to rules. Reject >100 unique resolved candidates with `INVALID_ROSTER`. | User-confirmed correction and source/schema review. Migration preserves legacy rule identity/options and each approver value/order; it validates before destination verification and retires active legacy storage use while retaining its physical table as an inactive recovery backup. Frappe v16 sync ordering requires uniqueness metadata/index creation after duplicate validation. |

Review should resolve the material OPEN choices, then authorize implementation separately. The target remains one coherent approval mechanism whose history and permission boundaries are demonstrable rather than assumed.
