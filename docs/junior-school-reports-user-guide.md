# Junior School Term Reports — Staff User Guide

**Who this guide is for:** teachers, class teachers, coordinators and
office/registry staff at Junior School who enter marks or check, approve,
publish and print end-of-term report cards in the school system (Frappe Desk).

You do not need to be technical. Every button and field name below is copied
exactly as it appears on screen. Where the screen shows a short code
(such as **HW** or **BOT**), the meaning is explained the first time it appears.

**What you can do, end to end:**

```text
Setup (once, by an administrator)
  -> enter subject marks (teachers)
  -> enter topic competency scores (teachers)
  -> create one learner's report draft
  -> check the draft and add comments
  -> submit for review
  -> approve
  -> publish (the issued PDF is saved on the record)
  -> find and print reports later, including corrections
```

Keep this order. Reports use only **submitted** marks (Step 1), never drafts.

---

## 1. Words to know

| Word on screen | What it means |
|---|---|
| **HW** | Homework mark for the term, shown as a percentage. |
| **BOT** | Beginning-of-term test mark, shown as a percentage. |
| **AoI** | Activity of Integration. This is the average of the learner's topic competency scores for a subject (see "topic score" below), shown on a 0–3 scale. |
| **EOT** | End-of-term examination mark, shown as a percentage. |
| **Final Mark** | The subject result for this term. It combines HW (10%), BOT (20%), AoI (20%) and EOT (50%). See the worked example in Step 4. |
| **Yearly Mark** | The average of Term 1, Term 2 and this term's Final Mark. It is blank until all three terms exist. |
| **Grade / Yearly Grade** | Letter grade from the percentage: **A** = 85 or above, **B** = 70–84.9…, **C** = 60–69.9…, **D** = 45–59.9…, **E** = below 45. The grade is worked out from the unrounded mark. |
| **Competency** | A short statement of what the learner was taught, recorded next to each topic. |
| **Topic score** | One teacher judgement per topic, from **0 to 3** (see Step 2). The average of a subject's topic scores becomes its AoI. |
| **Descriptor** | The word the system attaches to a topic score: 2.5–3.0 = **Outstanding**, 1.5–2.4 = **Moderate**, 0.9–1.4 = **Basic**. Scores between these bands (for example 2.45) get no descriptor. |
| **Observation** | A free-text note by the teacher about the topic — in the sample card this is the "generic skill" note for that topic. |
| **Criteria** | One named part of an Assessment Plan, such as homework or the end-of-term exam, with a maximum score. |
| **Assessment Plan** | The plan that holds the criteria and maximum scores for one subject, one Student Group and one term. |
| **Student Group** | The class/stream group for a term. It holds the learners and the assigned instructors. |
| **Draft** | A report still being prepared. It can be edited and rebuilt. |
| **In Review** | The draft has been sent for checking. It is waiting for a manager to approve it or send it back. |
| **Returned** | A manager sent it back for correction, with a reason. It can be edited again. |
| **Approved** | A manager has checked and approved it. It is ready to publish. |
| **Published** | The report is issued and a PDF copy is saved on the record. **Warning:** the system does not lock the record itself for users with write permission — do not edit a Published report by hand (see Step 6). |
| **Superseded** | An old published report that a corrected re-issue has replaced. Kept for record; no longer current. |
| **Revision / Is Current** | Each correction creates a new numbered **Revision**. Only one revision is **Is Current** (the live one) at a time. |
| **Admission Number** | The learner's school admission number. On the Student record it is the field labelled **Student ID**. Type it exactly, including leading zeros such as `0032`. |
| **Student ID** | The label of the admission-number field on the Student form. Reports copy this value into **Admission Number**. If it is blank, the report falls back to the Student record name, which is **not** the admission number — ask the registrar to fill it in. |

Statuses used when entering marks (Step 1): **scored** (a real mark, including
a genuine zero), **absent** (learner was absent), **exempt** (learner is
excused from this part) and **missing** (not yet entered). The difference
matters: an **absent** part always blocks the final mark, and an **exempt**
part is left out (the remaining parts share its weight). A **missing** whole
part (HW/BOT/EOT) follows the **Missing Component Policy** setting — by
default it is left out and the weights are re-balanced; it only blocks when
that setting is **Block Publishing** (see "Dynamic reports" in Step 4).

---

## 2. Before you start — one-time setup checklist

These steps are normally done **once per year/term by an administrator or
registrar** (marked **Administrator**). Teachers should not need to do them.
If something here is missing, the steps later in this guide will fail with
the errors listed in Troubleshooting.

| # | Set up | Who | Notes |
|---|---|---|---|
| 1 | **Academic Year** with its **Academic Terms** and term dates | Administrator | Each term must belong to that year. The system orders terms by start date for Term 1 / Term 2 / Term 3 marks, so dates matter. Sidebar: **Staff & Tools > Academic Year / Academic Term**. |
| 2 | **Program** (for example Senior One) | Administrator | Reports copy the program from the learner's Student Group. Sidebar: **Academics & Timetable > Program**. |
| 3 | **Course** records for every subject | Administrator | Course is the subject name used everywhere, including topic scores. Sidebar: **Academics & Timetable > Course**. |
| 4 | **Student** record for every learner, with **Student ID** filled in | Administrator / registrar | **Student ID** is the admission number. Keep leading zeros. A blank value ends up on the report instead of the admission number. Sidebar: **Students & Alumni > Student** (guardians: **Guardian** in the same group). |
| 5 | **Student Group** for each term: year, term, program, the learners, and the assigned instructors | Administrator / registrar | The learner must be in this term's group, and each teacher must be listed as an instructor of the group they mark for. Sidebar: **Academics & Timetable > Student Group**. |
| 6 | Grading bands agreed with school policy | Administrator | Report-card grades are fixed in the report builder: **A** 85+, **B** 70+, **C** 60+, **D** 45+, otherwise **E**. If school policy differs, raise it with the administrator **before** issuing reports — do not edit grades by hand on a report. |
| 7 | **Assessment Plan** for every subject/group/term, with criteria and maximum scores | Administrator | The assessment plan must be open (**Status** = Open) for marks entry. **Name the criteria carefully** — see the warning below. Sidebar: **Academics & Timetable > Assessment Plan** (with **Assessment Result** and **Assessment Group / Assessment Criteria / Grading Scale** — the last three are under **Staff & Tools**). |
| 8 | User accounts with the right roles | Administrator | Roles used: **System Manager**, **Education Manager**, **Academics User**, **Instructor**. See "Who can do what" near the end. An Instructor user must also be linked through an Employee record and listed on the Student Group, or paste entry (and the bulk topic service) will be refused. The manual **Junior Topic Score** form checks record permissions only, not group assignment. |
| 9 | School branding on the **Company** record (name, motto, colours, logo, letter head) and a photo on each **Student** record | Administrator / registrar | These appear at the top of every report card. See "School branding on report cards" below. Changing them changes future prints — already-issued PDFs do not change. Sidebar: **Staff & Tools > Company / Letter Head**. |

> **Warning — criteria names decide the report maths.** The report builder
> recognises a criterion as HW, BOT or EOT from its name (case does not
> matter):
>
> - contains `homework`, or is exactly `HW` → counted as **HW**
> - contains `beginning`, or is exactly `BOT` → counted as **BOT**
> - contains `end of term`, or is exactly `EOT` / `endterm` / `end term` → counted as **EOT**
>
> Names such as "BOT Test" or "EOT Exam" are **not** recognised and that part
> will show as missing on the report (what happens next depends on the
> **Missing Component Policy** setting — see "Dynamic reports" in Step 4).
> Safest names:
> `Homework`, `Beginning of Term`, `End of Term` (or just `HW`, `BOT`, `EOT`).

### School branding on report cards (one-time setup)

The heading, colours and footer of every report card come from the
**Company** record, and the learner's photo comes from the **Student**
record. An administrator sets these once:

1. Open **Company** from the Junior School sidebar (**Staff & Tools >
   Company**; the workspace **School** shortcut opens the same list) and
   open your school's record. **Letter Head** is next to it under
   **Staff & Tools**.
2. Fill in, as applicable:
   - **Company** — the school name shown at the top of the card.
   - **School Motto** — shown under the school name (blank = nothing shown).
   - **Report Primary Color** / **Report Secondary Color** — the card's
     heading/summary colours. Changing these recolours future prints and
     previews.
   - **Company Logo** — the school logo at the top of the card.
   - **Default Letter Head** — if that Letter Head's footer is set to HTML,
     its footer is used; otherwise the card footer is built from the
     Company's **phone number, email and website**.
3. On each **Student** record, set the photo (**Image**) — it prints in the
   learner identity box on the card (blank = empty photo box).
4. Save the Company. No restart is needed.

**Which Company is used?** Each report carries a **Company** field, filled
in when the report is built from the default company in **Global Defaults**.
If a report has no Company (or it does not exist), the card falls back to
the Global Defaults default company. If there is still no company, the
card uses built-in defaults: school name **Junior School**, primary colour
`#1f3864`, secondary colour `#7b1e1e`, and no motto, logo or footer contact
line. A report whose **Company** you change by hand (staff with write
permission, on a draft) will print with that company's branding instead.

> Branding changes only affect prints/previews made afterwards. A report
> that was already **Published** keeps its issued PDF exactly as it was
> issued (Step 6) — reprinting that PDF shows the old branding on purpose.

---

## 3. Step 1 — Enter subject marks (teachers)

Subject marks are entered in the **Assessment Result Tool**. HW, BOT and EOT
marks must be **submitted** there before a report can use them.

### Open the tool and choose the plan

1. Open the **Junior School** workspace/sidebar and choose
   **Assessment Result Tool** under **Academics & Timetable**.
2. Choose the **Assessment Plan**. Only plans with **Status** = Open are
   offered.
3. The **Student Group** fills in automatically from the plan. The mark grid
   then loads one row per learner in that group, with one column per
   criterion and its maximum score.

If the grid stays empty, the plan has no group, or the group has no
learners — tell the administrator.

### Way A — type marks in the grid

1. Click in a mark cell and type the score. Press **Enter** to move to the
   same column on the next learner's row; **Shift+Enter** moves up.
2. A score below zero is set back to 0, and a score above the criterion
   maximum is pulled back to the maximum. The row total updates as you type.
3. When **every** criterion on a learner's row has a score, that row saves
   automatically and a link to the saved result appears. You can also type
   a short comment on the row.
4. When finished, click **Submit** at the top of the tool. This submits all
   draft results for the plan so they can be used on reports. If there is
   nothing to submit you will see `No Result to submit`.

### Way B — paste marks from a spreadsheet: **Paste Marks (TSV)**

Best for a whole class. You need the **Assessment Plan** chosen first —
without it the system says `select Assessment Plan first`.

1. Click **Paste Marks (TSV)** at the top of the tool.
2. The dialog is also titled **Paste Marks (TSV)**. Paste your rows into the
   **Paste TSV** box. One line per learner **and** criterion, tab-separated:

   ```text
   student_ref [TAB] criteria [TAB] score [TAB] status
   ```

   The dialog's own help text says exactly this, plus: *"Status is optional:
   scored (default), absent, exempt, missing"* and *"student_ref is the
   Student name or Student ID (custom_student_id)"* — in plain words, use
   the learner's admission number (**Student ID**) or the exact Student
   record name.

   Example (tabs between columns — copy from a spreadsheet, do not type
   spaces):

   ```text
   JR001	Homework	75	scored
   JR001	Beginning of Term	94	scored
   JR001	End of Term	85	scored
   JR002	Homework		scored
   JR003	End of Term		absent
   JR004	Beginning of Term		exempt
   ```

   - `scored` — a real mark. `0` is a real mark (the learner scored zero);
     it is different from blank.
   - `absent` — the learner was absent for that part. Leave the score blank.
   - `exempt` — the learner is excused from that part. Leave the score blank.
   - `missing` — not entered yet. A whole missing HW/BOT/EOT part follows
     the **Missing Component Policy** setting when the report is built
     (default: left out and weights re-balanced — it does not by itself
     block the report; see "Dynamic reports" in Step 4).
   - If the same learner + criterion appears twice, the **last** line wins.
3. Watch the live preview under the box: `Preview: X student(s), Y detail
   row(s), Z parse error(s).` Fix every parse error first — the dialog
   stops you with `Fix paste errors first:` and lists the line numbers.
   Common causes: columns separated by spaces instead of tabs, a missing
   score on a `scored` line, or a status spelt differently.
4. Click **Save Marks**. You will get a result such as
   `Saved 3 result(s); 0 error(s).` If there are errors, they are listed as
   `student criteria: message` — fix those rows and paste again.
5. **Important:** **Save Marks** only saves drafts. Back in the main tool,
   the grid reloads. Click **Submit** to submit the results. Reports only
   use submitted results — a draft mark will look "missing" on the report.

### What the errors mean

| Message you may see | Meaning | What to do |
|---|---|---|
| `score 95 outside range 0..80` (score above the maximum) | The mark is higher than the criterion maximum in the plan, or below zero. | Correct the mark, or ask the administrator if the plan maximum is wrong. |
| `score required for scored row` | A `scored` line has no score. Use `0` for a genuine zero, or change the status. | Fill in the score or the correct status. |
| `assessment criteria '…' not in plan …` | The criterion name does not exist in this Assessment Plan (spelling, or wrong plan chosen). | Use the exact criterion name from the plan, and check you picked the right plan. |
| `stale record: modified version missing or mismatched, reload before saving` | Someone else saved newer marks for this learner while you were working. Your copy is out of date, so nothing was overwritten. | Reload the tool/plan, check the current marks, then re-enter yours. |
| `result already submitted` | This result is already submitted and locked. | You cannot change it here. Ask the administrator/manager how it should be corrected. |
| `user is not an instructor of student group …` | You are not assigned as an instructor of the plan's group. | Ask the administrator to assign you to the Student Group (or use a bypass role account). |
| `student '…' not found` / `ambiguous student_ref …` | The admission number/name matches no student, or more than one. | Check the **Student ID** on the Student record; use the exact value. |
| `Student … does not belong to group …` | The learner is not a member of the Assessment Plan's Student Group, so the result cannot be saved for that plan. | Registrar: add the learner to that Student Group (active) for the term, then paste again. |
| `expected student_ref, criteria, score[, status] separated by tabs` | Wrong number of columns on that line (not 3 or 4 tab-separated parts). | Re-copy from the spreadsheet with tabs. |

A learner who is not in the plan's Student Group will not appear in the
grid. If you paste a row for such a learner anyway, saving fails with
`Student … does not belong to group …` — the learner must be added to the
plan's Student Group first (registrar).

---

## 4. Step 2 — Enter topic competency scores (teachers)

Topic scores are entered one learner/topic at a time in the
**Junior Topic Score** list. There is **no paste screen for topic scores
yet** — see the honest note at the end of this step.

1. Open the **Junior School** sidebar and choose **Junior Topic Score**
   under **Reports**.
2. Click **New** for each topic row. Fill in:

   | Field (exact label) | What to enter |
   |---|---|
   | **Student** | Required. The learner. |
   | **Course** | Required. The subject. |
   | **Academic Year** | Required. |
   | **Academic Term** | Required. |
   | **Term Label** | Required. Choose **Term 1**, **Term 2** or **Term 3**. |
   | **Topic Code** | Required. The topic identifier, for example `T1`, `T2`. |
   | **Competency** | What was taught in this topic (short text). Shown on the report. |
   | **Score** | The topic score, **0 to 3** (decimals allowed — enter each topic's own score; 1.95 in an example is an average, not a single entry). Required in practice when **Score Status** is **scored** — see "What the manual form checks" below. |
   | **Score Status** | **scored** (default), **absent**, **exempt** or **missing**. |
   | **Observation** | Your note / generic-skill observation for this topic. |
   | **Initials** | Your initials as teacher. |

3. Save the record, then repeat for the next topic.

**What the manual form checks — and what it does not.** The
**Junior Topic Score** form itself only refuses one case: **Score Status** =
**scored**, a score is filled in, and it is outside 0–3
(`Score must be between 0 and 3 when scored`). Everything else saves,
including **scored with a blank score** and **absent/exempt/missing with any
score typed**. The form also checks that the **Academic Term** belongs to the
**Academic Year**. It does **not** check that you are an instructor of the
learner's group — that is record permissions only. So double-check by eye
before saving: scored rows need a score between 0 and 3, non-scored rows
should have the score left blank. A blank scored row and any
missing/absent/exempt topic row are simply **ignored** in the subject's
AoI average when the report is built — they do not block the report
(see "Dynamic reports" in Step 4). The stricter bulk
service (`save_topic_rows`, appendix) rejects blank scored rows, bad
statuses and non-assigned instructors automatically.

Score meanings (the **Descriptor** column on the report is filled in
automatically when the report is built):

| Score | Descriptor |
|---|---|
| 2.5 – 3.0 | **Outstanding** |
| 1.5 – 2.4 | **Moderate** |
| 0.9 – 1.4 | **Basic** |
| anything else (for example under 0.9, or 2.45) | no descriptor word |

Who can do this (manual form): **Instructor** and **Academics User** can
create and edit topic scores; **System Manager** can do everything;
**Education Manager** can only read them here. The manual form applies no
instructor-of-group check (record permissions only); the bulk service does.

> **Honest note — no bulk topic entry yet.** There is no paste/upload button
> for topic scores in the shipped screens. Enter rows one by one as above,
> or ask an administrator to CSV-import the **Junior Topic Score** list
> (imports go through the same manual-form checks) or use the stricter bulk
> save service named `save_topic_rows` (appendix). A `missing`/`absent`
> topic does not block the report — it is left out of that subject's AoI
> average (Step 4, "Dynamic reports").

---

## 5. Step 3 — Create a report

You create reports **one learner at a time** from the learner's Student
record. There is no whole-class button in the screens (see the note below).

1. Open the learner's **Student** record. If it is a brand-new record,
   save it first — the button can appear before saving, but creation will
   fail until the Student record exists.
2. Click **Create Term Report** (top of the form). You only see this button
   if your role can create Junior Term Reports: **Academics User**,
   **Education Manager** or **System Manager**. Instructors do not see it.
3. In the **Create Term Report** dialog, choose the **Academic Year** and
   the **Academic Term** (both required; the asterisk means mandatory), then
   click **Create**.
4. The system shows `Term report TR-xxxx created` and opens the new report.

![Create Term Report dialog](e2e-light-academy/screenshot-create-term-report-dialog.png)

*Sample screenshot (training data): the **Create Term Report** dialog on the
Student record for training learner "JR One" (Student ID JR001), with
Academic Year and Academic Term filled in.*

What happens behind the button:

- A new report in **Draft** status is built from the learner's
  **submitted** subject results and topic scores for that year/term.
- If a current draft (or In Review / Returned) report already exists for
  that learner/year/term, it is **rebuilt in place and reopened** — you do
  not get a duplicate. Your hand-written subject comments are kept.
- If the current report is already **Approved** or **Published**, creation
  stops with `A Approved term report already exists for this student`
  (or `Published`). Use the correction route in Step 7 instead.
- If the end-of-term marks have not been submitted yet, subjects will be
  missing or blocked on the draft. Fix the marks first (Step 1), then use
  **Actions → Rebuild from Results** (Step 5).

> **Whole-class creation:** creating reports for a whole stream in one go is
> **administrator/API only — there is no button for it**. Ask an
> administrator (see Administrator appendix). Do not look for a "Create
> reports for class" button; it does not exist in the shipped screens.

**Attendance:** reports created from this button **never include attendance**
— it is off by default. Attendance can only be added by an administrator
through the service route, and then only for the selected year and term.
See the short attendance note after Step 8.

### One report per term — Term 1, Term 2 and Term 3

There is **one Junior Term Report per learner per Academic Year per
Academic Term**: create the Term 1 report after Term 1 marks/topics, the
Term 2 report after Term 2, and the Term 3 report at year end. Each term's
report is a separate record (for example `TR-####`), with its own Revision
chain if corrected.

- **Prior finals chain:** a Term 2 report's Subjects table carries that
  subject's **Term1 Mark** from the published Term 1 report (or, if no
  published Term 1 report exists, from the submitted Term 1 result); a Term 3
  report carries **Term1 Mark** and **Term2 Mark**, and its **Yearly Mark /
  Yearly Grade** is the average of Term 1 + Term 2 + this term's Final Mark.
  Yearly values stay blank until all three finals exist, and a missing
  prior term blocks the Term 3 report (see the Subjects table in Step 4).
  Earlier terms must therefore be submitted before the later term's report
  is built — if a prior mark is missing, submit it (Step 1) and rebuild.
- **Columns appear only when they exist:** the Subjects table and the Summary
  box on a printed report hide columns that have no value for that report.
  A **Term 1** report shows only HW, BOT, AOI, EOT, Final Mark/GRADE,
  Comments and Initials (no TERM 1 / TERM 2 / YEARLY columns, no Yearly
  Average row). A **Term 2** report adds the TERM 1 column. A **Term 3**
  report adds TERM 2 and the YEARLY MARK / GRADE columns and the Yearly
  Average row. The same rule hides a subject's topic page when it has no
  topics up to that term (see "Dynamic reports" in Step 4).
- **Topic pages only up to the report term:** the topics/AoI on a report
  belong to that report's term. A Term 1 report does not use Term 2 topics,
  and a Term 2 report does not use Term 3 topics. Enter each term's topic
  scores before creating/rebuilding that term's report; later topics appear
  on the later term's report, not by rebuilding an earlier issued term
  (use a correction revision for an issued report — Step 7).

### Student hub — **Student Reports & Results** button

On a saved **Student** record there is a second button next to
**Create Term Report**: **Student Reports & Results**. Click it to open one
dialog for that learner:

- **Term Reports** table — Term, Status and Final Average for every report,
  with **View** (opens Junior Report View with that report loaded) and
  **PDF** (the issued PDF, when present).
- **Assessment Results** table (staff view) — Subject, Term, HW, BOT, EOT
  and Grade from the latest submitted Assessment Result per subject/term.
- **Create Report** (staff who can create reports): choose **Academic
  Year**, then **Academic Term** (only terms belonging to that year are
  offered), then click **Create Report**. It creates/rebuilds that term's
  report and opens it, exactly like **Create Term Report**.

Who sees what: staff with Student read permission see all statuses and the
assessment table. A linked guardian/learner account (Student **User ID**,
or a **Guardian** record linked on the Student) sees only **Published**,
current reports and no assessment table. Anyone else is refused. Use the
hub to check a learner's whole history before creating another term's
report.

---

## 6. Step 4 — Check the draft

Open the **Junior Term Report** (for example `TR-0323`). Read it like the
printed card.

![Published report form](e2e-light-academy/screenshot-published-form.png)

*Sample screenshot (training data): a **Published** report form, TR-0323, for
training learner "JR One" (Admission Number JR001). The issued PDF,
TR-0323.pdf, sits under **Attachments** on the right. Labels shown: **Student**,
**Student Name**, **Admission Number**, **Academic Year**, **Academic Term**,
**Class**, **Student Group**, **Revision**, **Status**, **Is Current**.*

### The header

Check **Student**, **Student Name**, **Admission Number**, **Academic Year**,
**Academic Term**, **Program** (labelled **Class** in the sample above is the
program value), **Student Group**, **Revision** and **Status**.

### Form layout

The report form is grouped into labelled sections so the two-column parts
sit side by side: **Student & Term** (learner details on the left,
year/term/program/group/revision/status on the right), **Performance
Summary** (averages left, attendance right), **Subjects & Topics** (the
Subjects and Topics tables, full width), **Projects & Additional Language**
(Projects table, then Additional Language Topic/Skill/Score in columns),
**Comments & Promotion** (teacher/coordinator/head-teacher comments left,
promotion decision/destination right), and **Approvals & Issue**
(reviewed/approved/published by and on, reasons, hashes and the issued
PDF). The **Junior Topic Score** form is similarly grouped: **Student &
Subject**, **Term & Topic**, **Score** and **Observation**.

### The Subjects table

One row per subject, with these exact column labels:

**Course**, **Term1 Mark**, **Term2 Mark**, **HW**, **Hw Status**, **BOT**,
**Bot Status**, **EOT**, **Eot Status**, **AoI Raw**, **Final Mark**, **Grade**,
**Yearly Mark**, **Yearly Grade**, **Comment**, **Initials**, **Has Blocker**.

- **Term1 Mark / Term2 Mark** — the learner's submitted percentages from the
  two earlier terms of the same year (blank in Term 1, one blank in Term 2).
- **HW / BOT / EOT** — this term's percentages, converted from the raw marks
  in the Assessment Plan. The `… Status` columns say `scored`, `absent`,
  `exempt` or `missing`.
- **AoI Raw** — the average topic score for the subject this term.
- **Final Mark** and **Grade** — this term's result and its letter grade.
- **Yearly Mark** and **Yearly Grade** — average of Term 1 + Term 2 + Final.
  Blank if any term is missing.
- **Comment / Initials** — the subject teacher's comment (copied from the
  submitted result) and initials. You may edit these on the draft; a rebuild
  keeps your edits.
- **Has Blocker** — ticked means "this subject cannot finish yet". Common
  causes: HW/BOT/EOT is `absent` (always blocks), HW/BOT/EOT is `missing`
  **and** the Missing Component Policy is set to **Block Publishing**,
  a topic score is above 3, or (in Term 3) a prior term's mark is missing.
  A missing topic, an absent topic, or having no topic scores at all no
  longer blocks — those are handled dynamically (next subsection). A
  ticked blocker stops the report from being submitted, approved or
  published. Fix the cause in Steps 1–2, then rebuild (Step 5).

Below the tables the report shows three averages across subjects:
**AoI Average**, **Final Average** and **Yearly Average**. Each average is
worked out over the subjects that have that value — a subject with no AoI
still counts in the Final Average, and a subject with no final is left out
of the Final Average (never silently invented).

### The Topics table

One row per topic score for the year: **Course**, **Term**, **Topic Code**,
**Competency**, **Score**, **Score Status**, **Descriptor**, **Observation**,
**Initials**. **Descriptor** is filled in automatically (**Outstanding** /
**Moderate** / **Basic**) when the report is built.

### Comments and promotion decision

Fill these in on the draft (they survive a rebuild):

- **Class Teacher Comment**, **Coordinator Comment**, **Head Teacher Comment**
- **Promotion Decision** — choose **Promoted**, **Repeat** or **Withheld**
  (or leave blank until decided)
- **Destination Class** and **Destination Year**

### Projects and Additional Language

- **Projects** table fields: **Seq** (order number), **Kind** (**Project** or
  **Additional Language**), **Title**, **Objective**, **Remarks**,
  **Supervisor**, **Score**. Add one row per project.
- **Additional Language Topic**, **Additional Language Skill** and
  **Additional Language Score** — for the additional-language entry, if used.

When you change comments by hand, click **Save** on the form.

### How the marks are worked out (plain English)

```text
Topic average for a subject (AoI)
  = add up this term's scored topic scores, divide by how many topics

Final Mark (%) =
    10% of HW  +  20% of BOT  +  20% of (AoI ÷ 3 × 100)  +  50% of EOT

Grade:  85+ = A,  70+ = B,  60+ = C,  45+ = D,  otherwise E

Yearly Mark = (Term 1 Mark + Term 2 Mark + Final Mark) ÷ 3
```

- If a part is **exempt**, it is left out and the remaining parts share its
  weight in proportion (the total is re-balanced to 100%).
- If a whole part (HW/BOT/EOT) is **absent**, there is no Final Mark for
  that subject under every setting — the report is blocked until it is
  fixed. **Absent is not the same as missing.**
- If a whole part is **missing**, the **Missing Component Policy** setting
  decides (see "Dynamic reports" below): by default it is left out like an
  exempt part; it can instead count as 0, or block publishing.
- A genuine **0** counts as a score. Blank counts as missing.

**Worked example.** A subject's topic scores average **1.95** (AoI), with
**HW 75**, **BOT 94**, **EOT 85**:

```text
AoI percentage = 1.95 ÷ 3 × 100 = 65.0
Final = 0.10×75 + 0.20×94 + 0.20×65.0 + 0.50×85
      = 7.5 + 18.8 + 13.0 + 42.5 = 81.8   ->  Grade B

Yearly = (83.7 + 70.2 + 81.8) ÷ 3 = 78.6  ->  Grade B
```

(83.7 and 70.2 are the Term 1 and Term 2 marks.) Note the system keeps full
precision while calculating and only rounds for display, so a displayed
average may differ by a tenth from hand maths done on rounded numbers.

### Dynamic reports — when a part or topic is missing

Reports adapt to what has actually been entered instead of blocking on
every blank. Two different kinds of blank are treated differently:

- **Missing** means "not entered yet" (no score / no detail for that part).
- **Absent** means "the learner was absent for that part". Absent is a
  decision, not a blank: a whole HW/BOT/EOT part marked **absent** always
  blocks that subject's Final Mark, whatever the setting below. (An absent
  *topic* is different again — see partial blanks below.)

#### The Missing Component Policy setting

An administrator controls whole-part blanks (a missing HW, BOT or EOT) at
**Staff & Tools > Junior School Report Settings**, field **Missing
Component Policy**. It applies when a report is built or rebuilt — already
built reports do not change until rebuilt (Step 5).

| Setting | What happens to a missing HW/BOT/EOT part |
|---|---|
| **Exclude and Renormalize** (default) | The part is left out like an exempt part and the remaining weights are re-balanced to 100%. The Final Mark is computed, the part prints blank, and the report can be submitted/approved/published (subject to the other checks). |
| **Count as Zero** | The part counts as a genuine **0**, printed as `0.0` with status scored, and the Final Mark uses the full weights. |
| **Block Publishing** | The part blocks the subject: no Final Mark, **Has Blocker** ticked, and the report cannot be submitted, approved or published until the mark is entered. |

This setting never applies to **absent** parts (always block) or to
**exempt** parts (always left out and re-balanced), and a genuine scored
`0` is a real score under every setting.

#### Topics and AoI when competency data is incomplete

- **No topic data at all for a subject/term:** if a subject has no
  competency (topic) scores for the report's term, the subject's topic
  section is **hidden on the printed card**, the AoI cell prints blank, and
  the AoI weight is left out (re-balanced like an exempt part). The subject
  still gets a Final Mark from HW/BOT/EOT and the report is publishable —
  there is no blocker for missing competency data.
- **Some topics blank (partial blanks):** topic rows that are **missing**,
  **absent** or **exempt** are ignored in that subject's AoI average; the
  average is taken over the scored topics only. Partial blanks never block
  the report. (A scored topic above 3 still blocks and must be corrected.)
- **Averages are over available subjects:** the report's AoI / Final /
  Yearly averages each cover only the subjects that have that value (see
  above), so a subject with no AoI still contributes its Final Mark to the
  Final Average.

#### Empty sections are hidden when printing

The printed card omits empty sections instead of printing blank headings:

- a subject's topic section, when that subject has no topics up to the
  report's term;
- **Projects** and the **Turkish Language** block, when there are no
  projects and no Additional Language topic (the **Grade Key**,
  **Identifier Key** and **Glossary** always print);
- **Comments and Promotion**, when all three teacher comments are empty
  and there is no promotion decision.

The Subjects table and Summary of Performance always print; an excluded
component simply shows a blank cell there.

---

## 7. Step 5 — Fix and rebuild

After teachers change marks (Step 1) or topic scores (Step 2), the draft
does **not** update itself. Rebuild it:

1. Open the report while its **Status** is **Draft** or **Returned**.
2. Click **Actions** (top right of the form) → **Rebuild from Results**.
3. The Subjects and Topics tables, averages and checks are refreshed from
   the latest submitted results.

Rebuild buttons only appear in **Draft** and **Returned**. (The button may
be visible to roles that the server then refuses — see Troubleshooting.)
There is **no** Rebuild button while a report is **In Review** or
**Approved** — see the recovery steps under `sources changed` in Step 6 and
Troubleshooting.

A rebuild keeps your subject **Comment**/**Initials** and all report-level
fields (staff comments, **Projects**, **Additional Language**, promotion);
it replaces marks/statuses, topic rows, averages and the source check.

---

## 8. Step 6 — Submit, return, approve, publish

All of these live under the **Actions** menu on the report form. Which
buttons you see depends only on the report's **Status**:

| Status | Buttons in **Actions** |
|---|---|
| **Draft** or **Returned** | **Rebuild from Results**, **Submit for Review** |
| **In Review** | **Return for Correction**, **Approve** |
| **Approved** | **Publish** |
| **Published** | **Create Correction Revision** |

| Action | Who may do it | What happens |
|---|---|---|
| **Submit for Review** | Academics User, Education Manager, System Manager (Instructor is also allowed by the submit gate — see the roles table) | Moves **Draft/Returned → In Review**. First checks completeness: every subject must have a Final Mark, no subject may have a blocker, and there must be a Final Average. Otherwise you get `Report is incomplete: …` naming the subjects. Note: a subject whose HW/BOT/EOT part is merely **missing** has a Final Mark (and no blocker) under the default **Exclude and Renormalize** or **Count as Zero** policy — it only fails this check under **Block Publishing**, or whenever a part is **absent** (Step 4, "Dynamic reports"). |
| **Return for Correction** | Education Manager, System Manager only | Moves **In Review → Returned**. A **Reason** is required (the dialog rejects a blank reason). The reason is saved as **Return Reason**, with **Reviewed By / Reviewed On**. Fix the report, rebuild if needed, then submit again. |
| **Approve** | Education Manager, System Manager only | Moves **In Review → Approved**, recording **Approved By / Approved On**. Checks completeness again, and that the source marks have not changed since the draft was built — if they have: `sources changed since draft; rebuild and resubmit`. There is no Rebuild button in **In Review**: use **Return for Correction** (reason required) → **Returned**, then **Rebuild from Results** and **Submit for Review** again. |
| **Publish** | Education Manager, System Manager only | Only from **Approved**. See below. |
| **Create Correction Revision** | Education Manager, System Manager only | See Step 7. A **Reason** is required. |

### What Publish does

Publishing issues that revision:

1. The report is checked one last time: still complete, still matches the
   source marks, and approved. Blocked reports stay unpublished. If the
   source marks changed after approval you get
   `sources changed since draft; rebuild and resubmit` — but an **Approved**
   report shows only **Publish**, with no button back. Ask a System Manager
   to set **Status** back to **Returned** on the form (System Managers have
   full permission), then **Rebuild from Results → Submit for Review →
   Approve → Publish** again.
2. A PDF of the report card is generated and saved as a private attachment
   on the report (file name such as `TR-0323.pdf`), also linked in the
   **Issued Pdf** field. This issued PDF and its snapshot check stay exactly
   as issued — they are what was published.
3. **Published By**, **Published On** and **Issued On** are recorded.
4. Status becomes **Published** and **Is Current** is ticked.
5. If this revision replaces an earlier published report, the old one
   becomes **Superseded** and stops being current (Step 7).

> **Warning — do not edit a Published report by hand.** The system does not
> lock the record itself for users with write permission: **Status** is an
> ordinary editable field, so users with write permission (Academics User,
> Education Manager, System Manager) *can* save edits to a Published record.
> The issued PDF stays as originally issued either way, so hand edits make
> the record differ from the PDF that was issued. Always use
> **Create Correction Revision** (Step 7) instead.

---

## 9. Step 7 — Correcting a published report

Never edit a **Published** report directly by hand — the record is not locked
by the system for write-permission users, and hand edits would make the record
differ from the issued PDF (see the warning in Step 6). Create a correction
revision instead:

1. Open the published report. Click **Actions → Create Correction
   Revision** (Education Manager / System Manager only).
2. Enter a **Reason** (required) and confirm. A new draft revision is
   created: **Revision** goes up by one, **Previous Report** points to the
   published report, and the reason is saved as **Correction Reason**.
   The button stays on the old report after creating it — open
   **Junior Term Report** from the Junior School sidebar (**Reports**
   group), filter by **Student**, and open the newest draft revision.
3. The old report stays **Published** and **Is Current** until the
   correction publishes. Learners and auditors keep seeing the issued
   version meanwhile.
4. Fix the source marks/topic scores (Steps 1–2; submitted results may need
   an administrator to unlock or amend them through their own workflow).
5. On the correction draft click **Actions → Rebuild from Results**, check
   it (Step 4), then **Submit for Review → Approve → Publish** as usual.
6. When the correction publishes, the old report becomes **Superseded**
   (no longer current) and the new revision becomes the current
   **Published** report with its own issued PDF. Both PDFs are kept.

---

## 10. Step 8 — Find and print reports

> **Where everything lives now (sidebar-first navigation):** open the
> **Junior School** workspace/sidebar and use its groups — do not search by
> DocType name:
>
> - **Students & Alumni** — **Student**, **Guardian**, Student Transfer,
>   Alumni, Onboarding Status.
> - **Academics & Timetable** — **Student Group**, **Assessment Plan**,
>   **Assessment Result**, **Assessment Result Tool**, **Program**,
>   **Course**, Session, Extra Curricular Activity, Subject Scheduling
>   Tool, Timetable Generator/Result, Subject Group, Break.
> - **Mentorship & Wellbeing** — Mentorship Activity, Parental Engagement,
>   Satisfaction, Mentor, Mentorship Activity Template.
> - **Staff & Tools** — Enhanced Student Attendance Tool, Teacher
>   Transfer, Automated/Enhanced Program Enrollment Tool, plus the setup
>   records **Academic Year**, **Academic Term**, **Assessment Group**,
>   **Assessment Criteria**, **Grading Scale**, **Company**,
>   **Letter Head** and **Junior School Report Settings**.
> - **Reports** — **Junior Term Report**, **Junior Report View**,
>   **Junior Topic Score**, **Student Report Generation Tool**, and the
>   performance reports (Academic Performance Summary, Annual Performance
>   Comparison, Assessment Group Analysis, stream/average reports, etc.).
>
> The same items are also links/shortcuts on the Junior School workspace
> cards.

### Find reports in the list

Open the **Junior School** sidebar and choose **Junior Term Report**
under **Reports**. The list is sorted by most recently edited first.

> **Privacy note (mainly for administrators):** this Desk list — and the
> report form — are **not** restricted to an Instructor's own Student
> Groups. An Instructor with read permission can see every report in the
> list. The group restriction exists only in the separate search service
> (`search_reports` / `search_students` / `get_learner_history`, appendix),
> not in these Desk screens. Do not rely on the list to hide other groups'
> reports from instructors.

Use these filters (top **Filter** button, or the filter sidebar):

| Filter (exact label) | How to use it |
|---|---|
| **Admission Number** | Type the exact admission number, **including leading zeros** (for example `0032`). Exact matches only — `32` will not find `0032`. |
| **Student** | Choose the learner to see all their reports across terms and revisions. |
| **Academic Year** | Restrict to one year. |
| **Academic Term** | Restrict to one term. |
| **Program** | Restrict to one program. |
| **Student Group** | Restrict to one class/stream group. |
| **Status** | **Draft**, **In Review**, **Returned**, **Approved**, **Published** or **Superseded**. |
| **Is Current** | Tick to show only the live revision of each report. |

Shortcut buttons at the top of the list:

- **Needs Attention** — shows **Draft** and **Returned** reports.
- **Ready to Publish** — shows **Approved** reports.
- **Published** — shows **Published** reports.

To see one learner's history, filter by **Student** (or by exact
**Admission Number**) and open each term's report. Superseded revisions
remain in the list for audit; the current one is marked **Is Current**.

### Preview a report — **View Report** / Junior Report View page

To preview the card exactly as it prints, without downloading the issued
PDF:

1. Open the report and click **View Report** at the top of the form. The
   **Junior Report View** page opens with that report already loaded.
   (Staff need Junior Term Report read permission; the preview shows the
   report's current status — a Draft preview carries a
   **DRAFT - NOT ISSUED** badge and is unofficial.)
2. Or open **Junior Report View** directly from the Junior School sidebar
   (**Reports** group), type the Report ID (for example `TR-0323`) in the
   **Report ID** box, click **Load** (or press Enter).
3. **Student picker (find the ID for the learner):** on the same page, type
   part of the learner's name or admission number in the
   **Search student by name or admission number** box. Click the learner in
   the dropdown that appears — that learner's report list (year, term,
   status and Report ID) shows underneath. Click a report in that list to
   load it into the viewer, then **Print** as usual. (Instructor logins
   only see learners/reports for their assigned Student Groups here.)
4. Click **Print** on that page to print only the report card.

### Guardian and student portal — `/junior_reports`

Parents/guardians and learners do not need a Desk account with staff
roles. They use the website page **`/junior_reports`**:

1. Open `/junior_reports` and log in with the account linked to them: a
   guardian whose **Guardian** record has their user set (and who is listed
   in the learner's **Student Guardian** rows), or a learner whose
   **Student** record has their user set. If the list is empty or you are
   asked to log in, ask the registrar to check those links.
2. Only **Published** and **Is Current** reports for their linked
   learner(s) are listed — drafts, superseded revisions and other
   learners' reports are never shown. Click **View** on a row to read the
   card on screen.

### Print

1. Open the report.
2. Use the **Print** action on the form to print or download the report card
   with the **Junior Term Report** print format.
3. For a **Published** report, the safest reprint is the issued PDF itself:
   open **Attachments** on the right of the form and open/download the PDF
   (for example `TR-0323.pdf`), or open the **Issued Pdf** field. Reprinting
   that file always reproduces exactly what was issued — use it when a
   parent asks for a replacement copy. (Drafts have no issued PDF; print
   them only for checking, and treat the printout as unofficial.)

---

## 11. Attendance note

Reports created from the **Create Term Report** button never include attendance:
it is off by default and the button cannot turn it on (**Include Attendance**
stays unticked; **Attendance Present / Attendance Absent** stay blank).
An administrator can add it only through the service route, counted for the
selected Academic Year and Academic Term only. There is no attendance switch
for ordinary staff on the report form.

---

## 12. Who can do what

Roles in the system: **System Manager**, **Education Manager**,
**Academics User**, **Instructor** (and **Student** for learner accounts,
which have no report-entry rights here).

The table combines the record permissions on **Junior Term Report** /
**Junior Topic Score** with the extra role gates on the **Actions** buttons.
Where the two differ, both are shown.

| Task | System Manager | Education Manager | Academics User | Instructor |
|---|---|---|---|---|
| Create a report (**Create Term Report** button) | Yes | Yes | Yes | No button (read-only on Junior Term Report) |
| Read reports | Yes | Yes | Yes | Yes — Desk list/form show all reports (plain read permission, not group-restricted); only the search service restricts to own Student Groups |
| Enter subject marks (Assessment Result Tool / paste) | Yes | Yes | Yes | Only for own assigned Student Groups |
| Submit marks in the Assessment Result Tool | Yes | Yes | Yes | Yes, for own groups |
| Enter topic scores (manual **Junior Topic Score** form) | Yes | Read only | Yes | Yes — record permission only, no instructor-group check on the form (the `save_topic_rows` service does check assignment) |
| **Rebuild from Results** | Yes | Yes | Yes | Button may show, server refuses (not in the rebuild roles) |
| **Submit for Review** | Yes | Yes | Yes | Allowed by the submit gate (Academics User / Education Manager / System Manager / Instructor), but the Instructor record permission is read-only — if you get `Permission denied`, ask an Academics User to submit |
| **Return for Correction** / **Approve** | Yes | Yes | No | No |
| **Publish** | Yes | Yes | No | No |
| **Create Correction Revision** | Yes | Yes | No | No |
| Whole-class batch create/publish, attendance on reports | Administrator/service route only (appendix) | — | — | — |

Notes: **Actions** buttons appear by **Status**; the server then checks your
role, so seeing a button does not guarantee success. **Education Manager** can
approve/publish and paste subject marks, but can only **read**
Junior Topic Score records. Instructor group restriction applies only in the
search service (`search_reports` etc.): there, instructors are limited to
their assigned Student Groups and unknown/not-yours both look empty. The Desk
list and form use plain read permission with no group restriction, so an
Instructor can see all reports there (see Step 8 privacy note).

---

## 13. Troubleshooting

Find your symptom. "Fix" steps assume the setup in section 2 is done.

| Symptom (exact words where shown) | What it means | Fix |
|---|---|---|
| No **Create Term Report** button on the Student form | Your role cannot create Junior Term Reports (common for Instructor logins). The button check looks only at the create permission. | Sign in with an **Academics User**, **Education Manager** or **System Manager** account, or ask one to create the draft. |
| **Create Term Report** button shows, but creating fails (new Student) | The button can appear on a brand-new, unsaved Student record (only the create permission is checked), but there is no saved student to attach the report to yet. | Save the Student record first, then open it again and click **Create Term Report**. |
| `Not permitted to create Junior Term Report` / `Permission denied` / `Not permitted to read Junior Term Report …` | The server refused the action for your role. (In the search service, another instructor's group also looks like "not there".) | Check the roles table above; ask an administrator to assign the right role/group. |
| `This action requires one of: …` | You clicked an **Actions** button your role may not use (for example **Approve** as Academics User, or **Rebuild from Results** as Instructor). | Use an Education Manager/System Manager for approve/publish/correction; Academics User or above for rebuild. |
| `stale record: modified version missing or mismatched, reload before saving` | Someone saved newer marks for this learner while you were editing. Your paste saved nothing for that learner. | Reload the Assessment Result Tool plan, confirm the current marks, re-enter, and save again. |
| `score … outside range 0..…` or a mark pulled back to the maximum | Score above the criterion maximum (or below zero). | Correct the mark to be within `0` and the maximum; if the maximum itself is wrong, ask the administrator to fix the Assessment Plan. |
| `result already submitted` | That Assessment Result is submitted and locked. | It cannot be edited in the tool. Ask an administrator/manager to handle the amendment, then rebuild the report. |
| `Report is incomplete: … has blocker / … final mark missing / no subjects` | Submit/approve/publish was blocked. A subject has **Has Blocker** ticked, no Final Mark, or the report has no subjects (no submitted results yet). | Open the Subjects table, find the named subject, fix its HW/BOT/EOT status or topic scores (Steps 1–2), submit those marks, then **Rebuild from Results** and try again. |
| A subject row shows **Has Blocker** ticked but marks look present | One of: a HW/BOT/EOT part is `absent`; a HW/BOT/EOT part is `missing` while the Missing Component Policy is **Block Publishing**; a topic score is above 3; or (Term 3) Term 1/Term 2 mark is missing. (Missing/absent topics and having no topics do **not** block — see "Dynamic reports".) | Check the HW/BOT/EOT statuses on the row and the policy at **Staff & Tools > Junior School Report Settings**; fix scores above 3 in Step 2; make sure earlier terms' results were submitted; rebuild. |
| Term 3 report: **Yearly Mark** blank / blocker mentions a prior term | **Term1 Mark** or **Term2 Mark** is blank because that term has no submitted result for the subject. | Submit the earlier terms' Assessment Results for this learner/subject, then rebuild. |
| `sources changed since draft; rebuild and resubmit` on **Approve** (report **In Review**) | The underlying submitted marks or topic scores changed after this draft was built, so it cannot be approved as-is. **In Review** has no Rebuild button — only **Return for Correction** and **Approve**. | **Actions → Return for Correction** (enter a **Reason**) → **Returned** → **Rebuild from Results** → re-check → **Submit for Review** again. |
| `sources changed since draft; rebuild and resubmit` on **Publish** (report **Approved**) | Marks changed after approval. An **Approved** report shows only **Publish** — there is no shipped button to send it back. | Ask a System Manager to set **Status** back to **Returned** on the form (System Managers have full permission), then **Rebuild from Results → Submit for Review → Approve → Publish**. |
| `Only a Published report can be corrected …` / clicks on **Create Correction Revision** do nothing useful | Correction revisions only start from a **Published** report, and only Education Manager/System Manager may start one. | Ask a manager to create the revision, or complete the normal submit → approve → publish flow first. |
| Clicking **Create Term Report** opens an existing report instead of a new one | Correct behaviour: a current Draft/In Review/Returned report exists for this learner/year/term, so it was rebuilt and reopened, not duplicated. Your comments were kept. | Just continue editing that draft. Duplicates are prevented on purpose. |
| `A Published term report already exists for this student` (same wording pattern for Approved) | The live report is already issued/approved, so a fresh draft is refused. | Use **Actions → Create Correction Revision** on the published report (Step 7). |
| `Academic Term does not belong to the selected Academic Year` / `Please select Academic Term.` | Year and term in the dialog do not match each other. | Pick the term that belongs to the chosen year — ask the registrar if the term setup is wrong. |
| Manual form: `Score must be between 0 and 3 when scored` | You set **Score Status** = **scored**, filled a score, and it is outside 0–3. This is the only score check on the manual **Junior Topic Score** form — scored-with-blank and non-scored-with-a-score both save there (on the report they are ignored in the AoI average, so fix them by eye). | Keep scored scores within 0–3; use **0** only for a genuine zero; leave **Score** blank for absent/exempt/missing. |
| Bulk service: `score … outside range 0..3`, `score required for scored row`, `invalid status …`, `missing required field(s): …` | The stricter `save_topic_rows` service requires a score for scored rows, a valid status, and Student/Course/Year/Term/**Term Label**/**Topic Code**. | Fill every required field; keep **Score** between 0 and 3 for scored rows. |
| `user is not an instructor of a student group for this student in the term` (bulk topic service) or `… of student group …` (paste) | You are not assigned to the learner's group for that term. The manual topic form does not check this — only the service/paste paths do. | Ask the administrator to add you as an instructor on the **Student Group**, or have an assigned teacher enter the marks. |
| Learner missing from the mark grid / `student … not found` | The learner is not in the plan's Student Group, or the **Student ID** used for pasting does not match any Student record exactly. | Registrar: add the learner to the term's Student Group and check **Student ID** (including leading zeros). |
| Admission Number blank (or shows a code like `EDU-STU-…`) on the report | The Student record's **Student ID** field is blank, so the report fell back to the Student record name. | Registrar: fill in **Student ID** on the Student record, then rebuild the draft (**Actions → Rebuild from Results**). |
| Admission Number filter finds nothing | Typing without leading zeros, or the number is stored differently. The filter is exact. | Type the number exactly as stored, zeros included; or filter the **Junior Term Report** list (sidebar **Reports** group) by **Student** instead. |
| No **Create Correction Revision** / **Publish** button | Status does not allow it yet: **Publish** needs **Approved**; **Create Correction Revision** needs **Published**. Unapproved reports must go through **In Review → Approve** first. | Follow the Status table in Step 6. |
| Button visible but nothing happens / `Permission denied` as Instructor on submit | Instructor's report permission is read-only even though the submit gate lists Instructor. | Ask an Academics User (or above) to submit the report for review; your marks are unaffected. |

---

## 14. Administrator appendix (short)

For system administrators only — ordinary staff do not need this section.
There are no clicks for these in the shipped screens; they are service
calls.

**Where things live (record types):**

- **Junior Term Report** — the report card (`TR-####`), with child tables
  **Junior Term Report Subject**, **Junior Term Report Topic** and
  **Junior Term Report Project**, plus the **Junior Term Report** print
  format that produces the issued PDF.
- **Junior Topic Score** — teacher-entered topic rows.
- **Assessment Result / Assessment Plan / Assessment Result Tool** — subject
  marks (Education app), extended by the paste-entry screen.
- **Student** — admission number in the custom field labelled **Student ID**.
- **Junior Report View** (Page, `junior-report-view`) — staff preview page
  behind the **View Report** button; sidebar **Reports** group.
- **`/junior_reports`** (website page) — guardian/student portal listing
  only Published, current reports for linked learners.

**Service entry points by name (no batch buttons exist in the UI):**

- Create one report: `create_term_report_for_ui` (the Student-form button;
  attendance always off).
- Create many reports: `create_term_reports` — returns created / skipped
  ("existing current report rebuilt") / failed lists. Whole-class creation
  is administrator/API only.
- Publish many approved reports: `publish_reports` — returns published /
  failed lists; each report is still checked and published individually.
- Bulk subject marks: `bulk_save_assessment_rows` and `get_result_versions`
  (used by **Paste Marks (TSV)**).
- Bulk topic scores: `save_topic_rows` (used when there is no paste screen).
  Stricter than the manual form: scored rows must have a score within 0–3,
  the status must be valid, required fields are enforced, and the user must
  be an instructor of the learner's group for the term (bypass roles excepted).
- Retrieval/reprint helpers: `search_reports`, `search_students`,
  `get_learner_history`, `reprint_reports` (permission-aware; reprint only
  returns the issued PDF for Published/Superseded reports).

**Honest limits of the shipped system:**

- One learner at a time in the UI; no whole-class create/publish button.
- No paste/bulk screen for topic scores (single entry, CSV import or `save_topic_rows`).
- Attendance is off for UI-created reports; enabling it is service-only.
- Published **records are not locked by the system** for write-permission
  users (do not hand-edit them — the issued PDF/snapshot would differ);
  use Step 7 correction revisions. Submitted Assessment Results cannot be
  changed from the mark tool.
- Subjects appear only with submitted results — draft marks leave the subject
  off the card. Submit first, then rebuild.

---

*Guide version 1.3 — 24 December 2026 (adds "Dynamic reports": Missing Component Policy, AoI absence/partial-blank rules, hidden empty print sections). Screenshots use training data ("JR One", JR001, TR-0323); labels were checked against the shipped screens/code, not live-clicked — follow live labels if wording differs.*
