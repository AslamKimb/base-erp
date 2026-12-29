# Student Groups User Guide

A plain-language guide for everyone who enrols students, assigns teachers, takes attendance, enters marks, prints registers, or prepares a new term. It explains how Student Groups work, what the system does automatically, and what you still do by hand.

> **How to read this guide.** Section 1 gives the idea and the map. Section 2 explains the four group types. Section 3 is one-time setup. Sections 4-5 explain enrollments and teaching assignments — the two things you manage. Sections 6-11 are the everyday tools: the Student Group Manager, health checks and repair, automatic group selection, record views, quick actions, and registers. Sections 12-14 cover term rollover, bulk transfers, promotions, and transfers. Section 15 lists who may do what. Section 16 answers common problems. Exact button and field names are shown as they appear on screen. Anything described as "open the … list" means use the Desk search/list for that record type.

---

## 1. Overview: you manage enrollments and teachers; the system manages groups

**Index.** This section gives the whole idea in one page, so you can see where your job sits. Key terms: **Program** means a class (for example S.1); **Stream** means a stream within a class (for example S.1 East), set up as a **Program Stream** row on the Program; **Course** means a subject (for example Mathematics); **Program Enrollment** is one student's enrollment in one class for one term; **Student Group** is the automatic or manual list of students used for attendance, marks, timetables, and reports; **Teaching Assignment** (Junior Teaching Assignment) is the central record of who teaches what.

### 1.1 The guiding principle

```text
You manage:                                The system manages:
Program Enrollment  ──┐                    Student Groups
(submitted)           │                    Class
Teaching Assignments ─┘                    Class + Stream
                                           Class + Subject
                                           Class + Stream + Subject
                                                    │
                                                    v
                              Attendance · Marks · Timetable · Reports
```

In words:

1. **You maintain enrollments.** When a Program Enrollment is submitted, the system creates or finds the four groups that student belongs to and adds them. You never type memberships into automatic groups.
2. **You maintain teaching assignments.** You record who teaches each class, stream, and subject. The system paints those teachers onto the matching groups automatically.
3. **Teachers open their groups and work.** Attendance, marks entry, timetables, and reports all read their student lists from Student Groups, so the right students are already there.
4. **Manual groups stay manual.** Groups you create by hand for clubs, sports, remedial classes, or any exceptional arrangement are never taken over by the automation.

A common misunderstanding to avoid early: **a Student Group is not edited into correctness.** If membership looks wrong, fix the enrollment (or the teaching assignment) and the group follows. Section 16 shows how to check and repair.

### 1.2 The records at a glance

| Record | Plain meaning | Who owns it | Example |
|---|---|---|---|
| Program | A class level, with its streams and subjects | Administrator (setup) | S.1 |
| Program Stream | A stream within a class | Administrator (setup) | S.1 East |
| Course | A subject | Administrator (setup) | Mathematics |
| Program Enrollment | One student in one class/term, with stream and subjects | Academic officer | Yahya Adam Hassan, S.1 East, Term 1 2026 |
| Student Group | The student list for attendance/marks/reports | System (Automatic) or you (Manual) | Mathematics / S.1 / East / Term 1 2026 |
| Junior Teaching Assignment | Who teaches a class/stream/subject in a term | Coordinator (Education Manager, Academics User, System Manager) | Mr. Kato — S.1 East Mathematics |
| Student Group Membership History | Who joined/left a group, when, and why | System | Joined — Submitted enrollment |

---

## 2. The four group types, and Automatic vs Manual

**Index.** Every enrollment produces up to four groups, one of each type. This section names them once, with a worked example you can reuse in every later section.

| Group type | Membership rule | Example (S.1 East, Mathematics) |
|---|---|---|
| **Class** | Every active enrollment in the class for the term | S.1 — Term 1 2026 |
| **Class + Stream** | Enrollments in the class **and** that stream | S.1 East — Term 1 2026 |
| **Class + Subject** | Enrollments in the class that take the subject | S.1 Mathematics — Term 1 2026 |
| **Class + Stream + Subject** | Enrollments matching class, stream, **and** subject | S.1 East Mathematics — Term 1 2026 |

Each group shows its type in plain words — **Class**, **Class + Stream**, **Class + Subject**, **Class + Stream + Subject** — instead of the older Batch/Course labels.

**Automatic vs Manual.** Every group is one of two kinds:

- **Automatic** — membership is controlled by enrollments. The group name shows `(Automatic)` protection in the Manager as the sync badge. Do not hand-edit its student list; change the enrollment instead. If you find an automatic list that looks wrong, run **Check Memberships** (Section 9) or the health check (Section 7).
- **Manual** — membership is whatever you type. Use manual groups for clubs, sports, remedial classes, and one-off arrangements. Automation never adds, removes, or reuses manual groups, even when a manual group happens to match an automatic group's class/stream/subject.

Scale note: six classes, four streams, and twelve subjects can make about 390 groups per term. That is normal — the **Student Group Manager** (Section 6) exists so you never have to hunt through a plain list.

---

## 3. Setup once: classes, streams, subjects, years, terms

**Index.** Groups can only follow enrollments that are themselves complete. This section lists the setup that must exist before enrollment, and who does it.

1. **Academic Year and Academic Term** — one Academic Term record per term, belonging to its year. The Manager and health checks default to the current term.
2. **Programs (classes)** — each Program lists its **Streams** (the streams of that class) and its **Courses** (the subjects offered). A stream copied from a previous class is never reused automatically: when you promote a student, the destination class must own the stream (Section 14).
3. **Courses (subjects)** — created once; enrollments pick subjects from the class's own course list.
4. **Instructors** — every teacher who will be assigned exists as an Instructor record.
5. **Roles** — coordinators who manage teaching assignments and repairs need the Education Manager, Academics User, or System Manager role (Section 15).

Missing setup is reported before it bites: the health check warns about programs with no streams or no courses, and students enrolled without a stream (Section 7).

---

## 4. How membership works: enrollments drive everything

**Index.** Submitting, cancelling, or changing a Program Enrollment is the only way automatic membership changes. This section explains the sync status you see on the enrollment and what happens behind the scenes.

### 4.1 The enrollment decides

- Each **submitted** Program Enrollment wants four memberships: its Class group, its Class + Stream group, one Class + Subject group per enrolled subject, and one Class + Stream + Subject group per enrolled subject.
- Subject groups only ever suggest students actually enrolled in that subject — a student cannot land in a Mathematics group unless Mathematics is on their enrollment.
- Groups are created on demand when the first matching student arrives, and reused afterwards. A **disabled** (archived) group is never reused; a fresh group is created instead.
- If duplicate groups somehow match, the system uses one group consistently and the health check lists the duplicates so a coordinator can retire the unused one (Section 16).

### 4.2 The sync status on the enrollment

Every Program Enrollment shows **group_sync_status**:

| Status | Meaning | What to do |
|---|---|---|
| **Pending** | Submitted; memberships are being created/updated | Wait a few moments, then reopen the enrollment |
| **Completed** | All four group kinds are in place | Nothing |
| **Failed** | Synchronization could not finish (for example the group is full) | Open the enrollment, read the message area, fix the cause (Section 16), then run **Check Memberships** on the student or repair from the health check |

Synchronization normally runs within seconds of submission. A nightly reconciliation also runs: it repairs missing memberships and removes stale ones (for example after an enrollment is cancelled), so the morning after a cancellation the groups are correct even if nobody intervened.

### 4.3 Changes that flow through automatically

- **Late enrollment** — submit the enrollment; all four groups appear around the student immediately.
- **Cancellation** — cancel the enrollment; memberships are removed by reconciliation, and the removal is recorded in history. Historical marks and attendance already recorded are never deleted.
- **Stream or subject change** — edit the enrollment; old memberships end and new ones begin, each with a history entry saying why.
- **Student leaves / is disabled** — inactive memberships do not block later reactivation: a returning student's membership is reactivated cleanly.

### 4.4 Membership history

Open any automatic group and look at its membership history: every join and leave records the student, the change type, the reason (for example "Submitted enrollment" or a repair), and when it happened. Use it to answer "when did this learner join this group, and why did they leave?" without guessing.

---

## 5. Teaching assignments: who teaches what

**Index.** Student membership is automated; teacher assignment is your job, recorded once per class/stream/subject/term. This section is how to create assignments and keep them current. Key terms: **Junior Teaching Assignment** is the record; its **Instructors** child table holds one or more teachers; **class teacher** assignments name the teacher responsible for a stream/class group.

### 5.1 Create an assignment

Open a **Junior Teaching Assignment** and set:

| Field | Meaning |
|---|---|
| **Program** (Class) | The class — always required |
| **Stream** | One stream of that class, or **blank for all streams** (and the no-stream class group) |
| **Course** (Subject) | One subject, or **blank** for a class/stream-level assignment |
| **Academic Year / Academic Term** | The term the assignment applies to; blank term = all terms in the year |
| **Is Class Teacher** | Tick for the class-teacher assignment for that class/stream |
| **Instructors** | One row per teacher — multiple teachers per subject are supported |

On save, the system immediately paints these instructors onto every matching automatic group (Class, Class + Stream, Class + Subject, Class + Stream + Subject, as applicable). Groups created later — for example when the first student enrolls in a new combination — receive their teachers automatically at creation. Manual groups are never painted.

One teacher teaching many streams is fine: create one assignment per stream, or leave **Stream** blank to cover all streams. The same freedom applies per subject.

### 5.2 Replace a teacher (bulk)

When a teacher leaves or swaps subjects, do not edit groups one by one:

1. Open the **Junior Teaching Assignment** list.
2. From the list actions menu choose **Replace teacher**.
3. Set the year (and optionally class, exact term, exact stream, subject) to scope the change, then the **Current teacher** and **Replacement teacher**.
4. Confirm. Every matching assignment is updated and the affected groups are repainted. Leaving the term blank replaces across the whole year; choosing an exact term replaces only rows for that term (all-year rows are excluded).

### 5.3 Copy assignments from a previous term

Open the **Junior Teaching Assignment** list and choose **Copy previous term**. Pick the class, source year/term, and target year/term. Assignments are created in the target term; identical ones are skipped and existing teachers stay assigned. The same copy is also available as the **Copy teacher assignments** option inside **Prepare Next Term** (Section 12).

### 5.4 Find groups without teachers

Open the **Junior Teaching Assignment** list and choose **Groups without teachers** (optionally scoped by year, class, and term). You get the list of automatic groups that currently have no instructor — for example twelve groups after a staffing change. Create assignments for them (Section 5.1); painting is automatic. The health check also counts these groups (Section 7).

### 5.5 Who can do this

Assigning, replacing, and copying require the **Education Manager**, **Academics User**, or **System Manager** role, plus the matching Junior Teaching Assignment permission. A teacher with only the Instructor role sees (and can open) assignments that name them, but cannot create or edit assignments.

---

## 6. The Student Group Manager

**Index.** The Manager is the home screen for groups: every group in the current term, grouped by type, with counts, teachers, and actions. Open it from the Junior School sidebar: **Student Group Manager**.

### 6.1 Filters and defaults

The page opens on the **current academic year and term** — no typing needed for daily work. Filters at the top narrow the view:

| Control | Use |
|---|---|
| **Academic Year / Academic Term** | The term whose groups you are viewing |
| **Class (Program)** | One class, or blank for all |
| **Stream** | One stream (only streams of the chosen class) |
| **Subject (Course)** | One subject, or blank for all |
| **Group Type** | All, Class, Class + Stream, Class + Subject, or Class + Stream + Subject |
| **My Groups** | Tick to see only groups where you are an instructor (teachers' shortcut home) |
| **Include archived groups** | Also show disabled (archived) groups, labelled Archived |
| **Print photos** | Include student photos on printed registers (Section 11) |

Press **Load** after changing filters. The **Check Student Groups** button runs the health check (Section 7), and the page's **Prepare Next Term** and **Transfer Students** buttons open the wizards in Sections 12-13.

### 6.2 Reading the table

Groups are grouped under **Class**, **Class + Stream**, **Class + Subject**, and **Class + Stream + Subject** headings, each with a count. Every row shows:

- **Group** — name plus its kind: **(Automatic)** or (Manual); archived groups are additionally labelled Archived.
- **Students** — live active student count.
- **Teachers** — assigned instructors' names.
- **Class Teacher** — where applicable.
- **Sync** — **Completed**, **Pending**, **Failed**, or **Manual** for manual groups.
- **Capacity** — `current / maximum` when the group has a maximum strength.
- **Actions** — **Open** (the group form), **Students** (view the membership list), **Register** (printable register), **Export** (CSV download).

Empty groups (left empty after cancellations) are included and show a count of 0, so they are easy to spot and archive.

### 6.3 For teachers: My Groups

Tick **My Groups** and the page shows only your assigned groups, already filtered to the current term. This is the fastest way to start a lesson: open your stream group, mark attendance, enter marks.

---

## 7. Health check and repair

**Index.** **Check Student Groups** compares what enrollments say should exist against what actually exists, and lists every gap in plain language. **Repair** fixes selected gaps only, after showing exactly what will change.

### 7.1 Run the check

In the Manager, set the year/term and press **Check Student Groups**. The health dialog reports, for that term:

- Enrolled students, expected groups, existing groups
- **Missing groups** and **Missing memberships**
- **Incorrect memberships** (students in a group their enrollment does not justify)
- **Duplicate groups**
- **Groups without teachers**
- **Students without streams**
- **Empty groups**
- **Setup warnings** (for example a program with no streams or no courses)

### 7.2 Repair selected issues

1. In the health dialog choose **Repair Preview**.
2. The preview lists **every** membership that will be added, with a checkbox each (there is no 20-row limit). Read it before ticking anything.
3. Tick only the memberships you want repaired and choose **Repair Selected**.

Safety rules:

- Repair is **add-only**: it creates missing groups/memberships and nothing else. It never removes a student, never touches manual groups, and never alters recorded marks or attendance.
- Only the rows you selected change; everything else is left exactly as found.
- If the underlying data changed since the preview (someone enrolled a student in between), the repair is refused with "Selection changed… Review the preview again." Re-run the preview and select afresh — this protects you from repairing against stale information.
- Repair requires a coordinator-level role with Student Group write permission, and each membership is re-checked against the student's own read permission.

Incorrect memberships and duplicates are **reported, not auto-removed**: incorrect rows normally clear themselves at the next nightly reconciliation after the enrollment is corrected; duplicates should be retired by a coordinator after checking members and existing results (Section 16).

---

## 8. Automatic group selection: the right group, every time

**Index.** You rarely choose a group by hand any more. Each activity asks for one specific group type, and the system selects it from the class/stream/subject/term you already picked. This section is the map of which activity gets which group, and the override rule.

### 8.1 The map

| Activity | Group used |
|---|---|
| Class attendance | Class + Stream |
| Subject attendance | Class + Stream + Subject |
| BOT / EOT marks | Class + Stream + Subject |
| Combined class examination | Class + Subject |
| Class teacher comments | Class + Stream |
| Class performance analysis | Class only |
| Subject performance analysis | Class + Subject |
| Timetable scheduling | Class + Stream + Subject |

### 8.2 Where it happens

- **Attendance tools** — the Student Attendance Tool and the Enhanced Student Attendance Tool both have a **Find Attendance Group** button. Set the class/stream/subject context and the matching group is found and set for you.
- **Assessment Plans** — when you create a plan, the **Student Group** and the expected student count populate automatically from year, term, class, stream, subject, and assessment type. BOT/EOT assessments require a stream; a combined examination (whole class, one subject) deliberately does not.
- **Class teacher comments / term reports** — the stream group for the student's stream is resolved automatically.
- **Performance analysis** — class analysis reads the Class group roster; subject analysis reads Class + Subject groups. The sidebar **Academic Performance Summary** follows the same class rule.
- **Timetable generation** — scheduling resolves the Class + Stream + Subject group per lesson, using that exact stream's teacher preferences. A teacher preference from another class is never borrowed.

### 8.3 Stale selections and overrides

- If you change the year, term, class, stream, or subject after a group was auto-selected, the stale group is cleared automatically — you cannot accidentally submit last term's group.
- **Overrides are for coordinators.** An Education Manager, Academics User, or System Manager may pick a different group where the form allows it; other users are restricted to the group their own assignments justify. The student count always reflects the group actually chosen.

Example: creating a Term 1 Mathematics BOT assessment for S.1 East fills in the S.1 East Mathematics group with its live student count (say 45) before you type anything else.

---

## 9. Student Groups on individual records

**Index.** From any key record you can immediately answer "which groups does this belong to, and is anything missing?" This section lists the five records and the two buttons.

A **Student Groups** section appears on:

- **Student** — all current-term groups for the learner, grouped by type with counts, plus the buttons below.
- **Program Enrollment** — the groups that enrollment feeds, for its year/term.
- **Program (Class)** — all groups of that class.
- **Instructor** — every group where the instructor is assigned.
- **Course (Subject)** — every group for that subject.

Buttons:

- **View Groups** — expands the full grouped list with links to each group.
- **Check Memberships** (Student records) — compares the learner's expected groups (from their submitted enrollments) with-groups they are actually in, and reports **Missing** and **Incorrect** counts, including students missing from an otherwise empty automatic group.

Example from a student record: S.1 East, Term 1 2026 — Class 1, Stream 1, Subject Groups 12, Stream Subject Groups 12, status "All memberships synchronized".

---

## 10. Quick actions on a Student Group

**Index.** Open any Student Group and use the **Quick Actions** menu. Every destination is pre-filled with the current group's details, so nothing needs retyping. Availability follows the table.

| Action | Available on | What it does |
|---|---|---|
| **View Students** | All groups | Dialog list: admission number + name |
| **Mark Attendance** | All groups | Opens the Student Attendance Tool pre-set to this group |
| **Enter Marks** | Subject groups | Choose a submitted Assessment Plan for this group, then open the Assessment Result Tool with it loaded |
| **Create Assessment** | Subject groups | New Assessment Plan pre-filled with this group, class, subject, year, and term |
| **View Assessment Results** | Subject groups | Assessment Result list filtered to this group |
| **Assign Teachers** | All groups | Jumps to the instructors table to add a row |
| **Generate Term Reports** | Class and stream groups | Pick a student in the group and generate their Junior Term Report |
| **Print Register** | All groups | Printable alphabetical register; optionally include photos |
| **Export Students** | All groups | Downloads the student list as CSV |
| **Check Memberships** | Automatic groups | Lists students missing from, or incorrectly in, this group — computed from enrollments, so it works even when the group is empty |
| **Transfer Students** | Stream groups | Opens the bulk stream transfer wizard pre-filled with this class/stream and its students |

The Education app's own group-form shortcuts (attendance tool, scheduling, communication) remain available alongside these.

---

## 11. Registers and exports

**Index.** Class registers and student lists come straight from the group, always current. This section covers the printable register and the CSV export.

### 11.1 Print a register

From the Manager (**Register**), from a group's **Quick Actions → Print Register**, or anywhere a register button appears:

1. Optionally tick **Include photos** (Manager) or **Include photos** in the dialog.
2. Choose **Print** (or Preview first).

The register lists active students **alphabetically by name**, with admission number and student name (and photo, if requested and a photo is on file). Because it reads live membership, a register printed after a late enrollment already includes the new student.

### 11.2 Export a student list (CSV)

**Export** (Manager row action) or **Quick Actions → Export Students** downloads a CSV with columns: Admission Number, Student, Student Name, Active. The file name is derived from the group name. Use it for mail merges, bus lists, or offline checks — it is a snapshot; re-export for a current list.

---

## 12. Prepare Next Term (term rollover)

**Index.** Rolling the school into a new term is one guided wizard instead of many manual steps. This section walks through it. Open it from the Manager's **Prepare Next Term** button (or the term-operations dialog).

### 12.1 Steps

1. Set **Source Academic Year / Source Term** and **Target Academic Year / Target Term**.
2. Tick the options you want (all ticked by default):

   | Option | Effect |
   |---|---|
   | **Retain streams** | Students keep their stream where the target class has it |
   | **Retain selected subjects** | Enrolled subjects carry forward |
   | **Copy teacher assignments** | Teaching assignments (including class-teacher assignments) are copied into the target term |

   Advanced mapping fields (Program Map, Stream Map, Promotion Rules, Exclude Students) are available for coordinators handling promotions to a different class; leave them blank for a straight carry-forward.
3. Choose **Preview**. Read the counts before proceeding: **To create**, **Existing in target**, **Excluded**, **Exceptions**, the expected group counts by type (Class / Class+Stream / Class+Subject / Class+Stream+Subject and Total), and **Teaching assignments to copy**. Exception rows list the student and the reason.
4. Choose **Proceed** only when the preview matches your intention.

### 12.2 Exceptions handled for you

The wizard accounts for, and reports, the usual term-change cases:

- **Students who left school** — excluded, listed under Exceptions/Excluded.
- **New admissions** — enroll them in the target term normally; synchronization takes over.
- **Stream transfers and subject changes** — apply them to the source enrollment first, or use Section 13; the rollover then carries the corrected values.
- **Repeating students** — handled through the exclude list or the source enrollment values, so they are not silently promoted.
- **Promotions to another class** — use the Program Map / promotion rules so a student lands in the destination class with a stream that class actually owns.
- **Existing target-term enrollments** — detected and skipped (idempotent): running the wizard twice never duplicates enrollments.

**Previous terms remain intact.** Rollover creates new target-term enrollments; it never edits, moves, or deletes source-term enrollments, groups, marks, or attendance. Historical groups stay readable for past results and reports.

---

## 13. Bulk stream transfers

**Index.** Moving several students between streams is one wizard; enrollments are updated and every affected membership follows automatically. Open it from the Manager's **Transfer Students** button or a stream group's **Quick Actions → Transfer Students**.

### 13.1 Steps

1. Set the class, **From** stream, and **To** stream; select the students to move.
2. Choose **Preview Changes**. The preview counts affected memberships: stream groups and stream-subject groups (for example 8 students → 8 stream memberships + 96 stream-subject memberships across their subjects).
3. Read the warnings — students with existing assessments or attendance in the affected groups are flagged **before** you commit. Decide with that information in front of you.
4. Choose **Transfer**.

### 13.2 What happens

Each student's enrollment stream is updated, and the system derives all applicable memberships from it: out of the old stream groups, into the new ones, with history entries. You never edit group lists by hand. Past attendance and marks stay attached to the records they were recorded against; only current membership changes.

---

## 14. Promotions and individual transfers

**Index.** Single-student movements use the same enrollment-first principle. This section covers promotion to a new class and the Student Transfer record.

- **Promotion** (Program Enrollment Tool / promotion utilities): the destination stream must belong to the destination class. A stream from the student's old class is never carried into a class that does not offer it — if promotion complains about a stream, either the stream does not exist on the destination Program's Streams table, or the student needs a stream that class offers. Fix the setup or the student's stream, then promote again.
- **Student Transfer**: the transfer submits a proper enrollment for the student in the new class/stream, so **all** applicable groups are created or updated — not just one group, and never a leftover draft enrollment. The old term's enrollment and history remain untouched.
- **Subject changes**: edit the enrollment's courses. Students are removed from subject groups they no longer take and added to the new ones, with history.

---

## 15. Who may do what (roles)

**Index.** Permissions follow your job. This section is the quick reference; exact DocPerms are set by the Administrator.

| Capability | Administrator / System Manager | Education Manager | Academics User | Instructor (teacher) | Student |
|---|---|---|---|---|---|
| Enroll students, fix enrollments | Yes | Yes | Yes | No | No |
| Teaching assignments: create/edit | Yes | Yes | Yes | View own only | No |
| Replace teacher / Copy previous term | Yes | Yes | Yes | No | No |
| Groups without teachers list | Yes | Yes | Yes | No | No |
| Manager: view groups | Yes | Yes | Yes | Own assigned groups (My Groups) | Via own record views |
| Health check | Yes | Yes | Yes | No | No |
| Repair selected memberships | Yes (with Student Group write) | Yes (with Student Group write) | Yes (with Student Group write) | No | No |
| Prepare Next Term / bulk transfer | Yes | Yes | Yes | No | No |
| Automatic group override (Section 8.3) | Yes | Yes | Yes | No — restricted to own assignments | No |
| Attendance / marks for own groups | Yes | Yes | Yes | Own assigned groups | No |

Teachers see only their assigned groups in the Manager (tick **My Groups**) and only their own teaching assignments in lists. A pure Education Manager can browse, create, replace, copy, and audit teaching assignments in full.

---

## 16. Troubleshooting

**Index.** Match the symptom to the row. Most group problems are enrollment problems in disguise: fix the enrollment or assignment, then re-check.

| Symptom | Likely cause | Do this |
|---|---|---|
| Enrollment stuck on **Pending** | Sync still running, or queued behind other work | Wait a minute and reopen; if it persists, run the health check for the term |
| Enrollment shows **Failed** | A group is full, or setup is missing (stream/subject) | Read the enrollment's message; raise the group's maximum strength or correct the enrollment; then repair via Section 7 |
| Student missing from a group | Enrollment not submitted, cancelled, or subject not on the enrollment | Open the student's **Check Memberships** (Section 9); fix the enrollment; sync/repair adds them |
| Student in a group they should not be in | Enrollment changed but not yet reconciled, or wrong stream/subject on the enrollment | Correct the enrollment; nightly reconciliation removes stale membership, or check with **Check Memberships** |
| Group exists but is empty | Its students' enrollments were cancelled/transferred away | Health check lists it under **Empty groups**; archive it (disable) once confirmed unused |
| "Groups without teachers" count > 0 | No assignment covers those groups | Create assignments (Section 5.1) or use **Replace teacher**; painting is automatic |
| Teacher sees no groups in My Groups | No assignment names them for this term, or wrong term filter | Check the assignment's year/term and instructors; confirm the Manager term filter |
| Duplicate groups reported | Two groups match the same class/stream/subject/term | In health check, note both names; check members/results on each, then disable the unused duplicate. Automation uses one group consistently meanwhile |
| Capacity reached | Group maximum strength hit during sync | Raise **max_strength** on the group (coordinator) or move students (Section 13); then repair — sync failure messages say this explicitly |
| Manager shows no groups | Wrong year/term filter, or archived-only groups hidden | Reset filters to the current term; tick **Include archived groups** only if you expect archived rows |
| Repair says "Selection changed…" | Data changed between preview and apply | Re-run **Repair Preview** and select again — the safeguard working as intended |
| Promotion rejects a stream | Stream does not belong to the destination class | Add the stream to the destination Program, or choose a stream that class offers (Section 14) |
| Marks/attendance list missing a student | Student not in the resolved group (wrong term, not enrolled in subject, or group resolved for another stream) | Check the student's memberships (Section 9) and the assessment's stream; remember BOT/EOT require a stream, combined exams do not (Section 8) |

---

## 17. Routine checklists

**Index.** The few habits that keep groups healthy all term. Print this page if it helps.

**Start of term**

1. Confirm Academic Year/Term, Programs with Streams and Courses (Section 3).
2. Copy teaching assignments from the previous term (Section 5.3) or via **Prepare Next Term** (Section 12).
3. Run **Prepare Next Term** preview; proceed; then run **Check Student Groups** and clear missing memberships by repair.

**Daily**

1. Enroll latecomers promptly — groups follow within seconds (Section 4).
2. Teachers: open **My Groups**, work from your groups only.

**Weekly**

1. Run **Check Student Groups** for the current term.
2. Repair selected missing memberships (Section 7).
3. Review **Groups without teachers** and **Students without streams**; fix assignments and enrollments at the source.

**End of term**

1. Archive emptied groups (disable them; they disappear from daily views but stay available via **Include archived groups**).
2. Keep historical groups untouched — past terms' marks, attendance, and reports depend on them.

---

## Glossary

- **Automatic group** — a Student Group whose membership is controlled by enrollments; never hand-edit its list.
- **Manual group** — a Student Group whose membership you type yourself; automation never touches it.
- **Program / Class** — the same thing in this system: a class level such as S.1. Screens may say either word.
- **Program Stream / Stream** — a stream within a class, stored on the Program's Streams table (for example "S.1 East").
- **Course / Subject** — the same thing: a subject such as Mathematics.
- **Sync status** — **Pending** (working), **Completed** (done), or **Failed** (needs attention) on an enrollment or group.
- **Painting** — copying teaching-assignment instructors onto matching automatic groups; happens on assignment save and on automatic group creation.
- **Repair** — adding selected missing groups/memberships after previewing them; add-only, manual groups and recorded history preserved.
- **Archived group** — a disabled group, hidden from daily views but retained for history; shown only with **Include archived groups**.
