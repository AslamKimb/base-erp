# Document Approvals — User Guide

This describes the rule-owned approval flow now installed on the site. It replaces the older
"manager assigns approvers" description in `docs/operations.md`.

## The two building blocks

- **Approval Settings** — the entry point. It holds a list of links to approval rules; it no
  longer holds approver rows itself.
- **Approval DocType Rule** — a regular document, one per governed Document Type. It owns its
  ordered approver table. Settings only links to it and opens it.

A rule belongs to one submittable DocType and is named after it (for example `Material Request`).
Two rules are seeded: `Material Request` and `Purchase Order`.

## Set up an approval rule (System Manager)

1. Go to **Approval Settings** and open the linked rule for a Document Type, or create a new
   **Approval DocType Rule**.
2. Set **Document Type** to the submittable DocType you want to govern.
3. Click **Prepare Document Type**. This installs the four read-only tracking fields the
   approval engine needs. Do this before saving if the DocType has not been prepared yet —
   the save will refuse a rule whose fields are missing.
4. Fill in the rule fields:

   | Field | Meaning |
   |---|---|
   | Enabled | Turns governance on for this DocType. Disabling does not release drafts already in a cycle. |
   | Assignment Source | `DocType` (default) — use this rule's approvers automatically. `Document` — allow a manager to set the roster on each document. |
   | Approval Mode | `Sequential` — steps act in order, one at a time. `Parallel` — all steps are available at once. |
   | Allow Self Approval | Off by default: the requester and the document owner cannot approve their own document. |
   | Reset on Edit | On by default: editing business content after requesting approval restarts the cycle. |

5. Add rows to the **Approvers** child table:

   | Column | Meaning |
   |---|---|
   | Sequence | Required, visible, must be consecutive from 1. Rows with the same sequence are one logical step. |
   | Step Type | `User` — one specific person. `Role` — any eligible member of the role. |
   | User or Role | The user or role, chosen dynamically by Step Type. |

   A **Role** step is satisfied by any one eligible member — the whole role is not required to
   approve. Across all steps a cycle may resolve to at most **100 unique users**; configuring
   more is rejected with `INVALID_ROSTER` rather than silently truncated. Approvals snapshot the
   resolved roster at cycle creation, so later rule edits affect future cycles only.

6. Save. The rule save records a policy change, increments the policy revision and clears the
   cache. The seeded Material Request rule can be disabled but not deleted.

## Request approval (requester)

A draft is not governed by a cycle until approval is explicitly requested.

1. Open a draft of a governed DocType. In the **Approval** menu on the form, click
   **Request Approval**.
2. With `DocType` assignment source, approvers are assigned immediately from the rule — no
   manager step is needed. With `Document` source, a System Manager must first use
   **Assign Approvers**.
3. The document shows its approval status, the current step and the next approver. Use
   **Approval Progress** to see the full roster and each person's status.

The document cannot be submitted until the cycle is **Approved**. Requesting approval does not
submit it.

## Approve or reject (approver)

Eligible approvers act from either:

- the governed document's **Approval** menu, or
- the **Pending Approvals** page (`/desk/pending-approvals`), which lists only documents you can
  act on.

Actions:

- **Approve** — optional remarks. In a Role step, one member's approval satisfies the step.
- **Reject** — a reason is required. Rejection stops the cycle.
- **Withdraw Rejection and Approve** — the same rejector may withdraw their rejection and
  approve, with a reason.

Approval is rechecked against current role, company and user eligibility at every read and
action. If you lose the role, the document drops out of your queue and you can no longer act on
it, even if you were in the original roster.

## Manager actions (System Manager)

Available in the document's **Approval** menu:

- **Assign Approvers** — only for `Document` source rules; sets an ordered roster on that one
  document, one user per line. Changing an existing roster requires a reason.
- **Approval Progress** — inspect the current cycle: steps, order and statuses.
- **Force Approve** — requires an exception reason and records an override event; it does not
  fabricate an approver decision.
- **Withdraw Request** — retire the current request.

## What invalidates a cycle

Editing the reference's business content, or changing its assigned approver list, while a cycle
is open seals the old cycle and requires a new **Request Approval**. The old cycle stays in the
audit trail.

## Audit and notifications

- **Approval Log** is append-only and spans all cycles, including amendments and cancellation.
  Renaming or deleting a reference with approval history is blocked.
- Notifications are written to **Approval Notification Delivery** and retried by the scheduler.
  Email needs a default outgoing Email Account; without one, delivery rows record the failure
  but the decision still stands. Notification messages are deliberately generic — they tell you
  an approval event happened and to sign in and open Pending Approvals; they do not include the
  document identifier, so a delayed email cannot disclose a document you no longer have access
  to. Open Pending Approvals for the details.
- In-app logs work without email.

## Quick reference: who does what

| Person | Where | Actions |
|---|---|---|
| System Manager | Approval Settings / rule | Enable a DocType, prepare fields, define ordered User/Role steps, set mode |
| Requester | Governed document | Request Approval, view progress, withdraw |
| Approver | Document or Pending Approvals | Approve, Reject, Withdraw Rejection and Approve |
| System Manager | Governed document | Assign Approvers (Document source only), Force Approve, inspect progress |
