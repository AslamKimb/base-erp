Aslam, I think we should rethink the **entire assessment lifecycle** before changing the report cards.

The report card should be the natural output of a properly organised assessment system.

I've inspected the current Junior School report builder and your Educa competency assessment implementation. There's a good foundation, but the current architecture has a fundamental limitation.

# 1. What's wrong with the current implementation?

Currently, Junior School identifies assessment components by reading Assessment Criteria names.

```text
Assessment Plan
└── Assessment Criteria
    ├── Homework
    ├── Beginning of Term
    └── End of Term
```

The report builder even searches for words such as `homework`, `bot` and `eot` to determine how to calculate marks.

This creates problems:

- Multiple homework assignments within a term.
- Multiple papers within a subject.
- Different teachers handling different papers.
- Schools introducing Mid-Term or other examinations.
- Correcting individual assessments.
- Different weighting policies across schools.

You're right. **Homework, BOT, MOT and EOT are assessment types.**

Assessment criteria describe what is being evaluated.

# 2. Proposed conceptual model

I suggest separating the system into six layers.

```text
SECONDARY SCHOOL
│
├── 1. Curriculum
│   ├── Classes
│   ├── Subjects
│   ├── Papers
│   ├── Topics
│   ├── Competencies
│   └── Generic Skills
│
├── 2. Assessment Configuration
│   ├── Assessment Types
│   ├── Assessment Groups
│   ├── Assessment Policies
│   └── Grading Scales
│
├── 3. Assessment Planning
│   ├── Assessment Plans
│   ├── Topic Competency Assessments
│   └── Project Assessments
│
├── 4. Assessment Execution
│   ├── Marks Entry
│   ├── Result Corrections
│   └── Result Approval
│
├── 5. Academic Performance
│   ├── Paper Results
│   ├── Subject Results
│   ├── Term Results
│   └── Annual Results
│
└── 6. Reporting
    ├── Report Cards
    ├── Mark Sheets
    ├── Performance Analysis
    └── Academic Records
```

Let's break this down.

# 3. Curriculum structure

## 3.1 Subject papers

We need first-class support for papers within subjects.

### O-Level

```text
S.1
├── Mathematics
├── English
├── Biology
└── Chemistry
```

### A-Level

```text
S.5
├── Physics
│   ├── Paper 1 — Theory
│   └── Paper 2 — Practical
├── Chemistry
│   ├── Paper 1 — Theory
│   └── Paper 2 — Practical
├── Principal Mathematics
│   ├── Paper 1
│   └── Paper 2
├── Subsidiary ICT
│   ├── Paper 1
│   └── Paper 2
└── General Paper
```

**Recommendation:** Introduce a `Course Paper` child table within Course, similar to what we did with Program Streams.

| Paper | Description | Weight |
|---|---|---:|
| P1 | Theory | 50% |
| P2 | Practical | 50% |

Papers should be optional. Their effective weights should be configurable by the applicable assessment policy.

This also allows different teachers to handle different papers.

## 3.2 Topics and competencies

Your Educa implementation already provides a useful pattern.

```text
Course
└── Topic
    ├── Competence Statement
    ├── Learning Outcomes
    └── Generic Skills
```

For example:

| Attribute | Value |
|---|---|
| Subject | Mathematics |
| Topic | Integers |
| Competency | Applies integers to solve real-life problems |
| Generic skill | Critical thinking |
| Activity | Analyse changes in daily temperature |

We should keep these concepts distinct so that subject competencies don't accidentally appear as generic skills.

# 4. Assessment configuration

This is where I would make the biggest architectural improvement.

## 4.1 Assessment Type — New

Defines **what kind of assessment is being conducted**.

| Assessment Type | Abbreviation |
|---|---|
| Homework | HW |
| Beginning of Term | BOT |
| Mid-Term | MOT |
| End of Term | EOT |
| Activity of Integration | AoI |
| Class Test | CT |
| Mock Examination | MOCK |
| Project Work | PW |

Schools can create their own assessment types without customising code.

An assessment type should have no fixed contribution to the final mark. That belongs to the assessment policy.

## 4.2 Assessment Group — Existing

Use Assessment Group to organise related assessments hierarchically.

For example:

```text
2026
├── Term 1
│   ├── Beginning of Term Examinations
│   ├── Mid-Term Examinations
│   ├── Continuous Assessments
│   └── End of Term Examinations
├── Term 2
└── Term 3
```

This gives administrators a way to manage an entire examination exercise across subjects and classes.

## 4.3 Assessment Criteria — Existing

Reserve these for the actual marking criteria.

For example, a Physics practical examination:

| Assessment Criteria | Maximum Marks |
|---|---:|
| Apparatus handling | 10 |
| Observation and recording | 20 |
| Data analysis | 30 |
| Interpretation | 25 |
| Conclusion | 15 |
| **Total** | **100** |

An English composition:

| Assessment Criteria | Maximum Marks |
|---|---:|
| Content | 20 |
| Grammar | 15 |
| Organisation | 10 |
| Creativity | 5 |
| **Total** | **50** |

For a simple examination, the teacher should also be able to enter a single total mark without manually configuring detailed criteria.

## 4.4 Assessment Policy — New

This should be the central configuration document for academic calculations.

A school configures its assessment policy once and applies it to the relevant classes.

### Example: O-Level Assessment Policy

| Assessment Type | Aggregation | Contribution |
|---|---|---:|
| Homework | Average | 10% |
| BOT | Single assessment | 20% |
| AoI | Topic average | 20% |
| EOT | Single assessment | 50% |
| **Total** | | **100%** |

### Example: A-Level Assessment Policy

| Assessment Type | Scope | Contribution |
|---|---|---:|
| Homework | Per paper | 10% |
| BOT | Per paper | 20% |
| EOT | Per paper | 50% |
| AoI | Whole subject | 20% |
| **Total** | | **100%** |

Other schools could configure:

```text
BOT     15%
MOT     25%
AoI     20%
EOT     40%
```

No programming required.

### Policy settings

- Applicable classes and academic period.
- Assessment components and weights.
- Paper aggregation.
- Grading scale.
- Missing mark handling.
- Annual result calculation.
- Subject inclusion in averages.
- Points calculation.
- Rounding rules.
- Automatic comment rules.

Policies should be versioned so that changing next year's configuration cannot alter previously published reports.

# 5. Assessment planning

## Assessment Plan — Extend existing

An Assessment Plan should represent **one assessment sitting for a particular group of learners**.

Example:

| Field | Value |
|---|---|
| Assessment Name | S.5 Physics BOT Paper 1 |
| Academic Year | 2026 |
| Academic Term | Term 3 |
| Assessment Group | Term 3 BOT Examinations |
| Assessment Type | BOT |
| Class | S.5 |
| Subject | Physics |
| Paper | Paper 1 |
| Student Group | Physics/S.5/Term 3 |
| Instructor | Mr. James |
| Maximum Marks | 80 |
| Assessment Date | 15 September |
| Marking Deadline | 20 September |
| Grading Scale | Secondary School |

A separate plan is created for Physics Paper 2.

### Multiple homework assignments

```text
Mathematics
├── Homework 01 — Integers
├── Homework 02 — Fractions
├── Homework 03 — Algebra
├── BOT
├── MOT
└── EOT
```

Each assignment has its own marks, date, maximum score and teacher.

The assessment policy determines how they contribute to the report.

## Bulk assessment planning

Creating hundreds of plans manually would be painful.

I recommend an **Assessment Plan Generator**.

The academic coordinator selects:

```text
Academic Year:     2026
Academic Term:     Term 3
Classes:           S.1 – S.6
Assessment Type:   BOT
Assessment Group:  Term 3 BOT
Subjects:          All
Generate Papers:   Yes
```

The system generates the required plans using existing subjects, papers, student groups and teacher assignments.

Teachers can independently create smaller assessments like homework and class tests.

# 6. Competency assessment and AoI

I would adapt the approach already implemented in Educa.

Your existing `Topic Competency Assessment` supports:

- Selecting a Student Group, Course and Topic.
- Fetching eligible enrolled students.
- Setting maximum marks.
- Distinguishing assessed from unassessed learners.
- Validating marks.
- Calculating percentages and grades.
- Handling corrections.

We can build on this.

## Proposed teacher workflow

```text
Select Class
    ↓
Select Subject
    ↓
Select Topic
    ↓
Review Competence Statement
    ↓
Describe Activity of Integration
    ↓
Fetch Students
    ↓
Enter Marks
    ↓
Submit
```

### Example marks entry

**Mathematics → Integers → Activity of Integration**

Maximum marks: 10

| Student | Marks /10 | Score /3 | Descriptor |
|---|---:|---:|---|
| Adam | 7 | 2.1 | Moderate |
| Sarah | 9 | 2.7 | Outstanding |
| John | 5 | 1.5 | Moderate |
| Mary | — | — | Pending |

The system calculates:

\[
\text{AoI Score}=\frac{\text{Marks Obtained}}{\text{Maximum Marks}}\times3
\]

The conversion scale and descriptor thresholds should be configurable.

## Term competency aggregation

| Topic | Score /3 |
|---|---:|
| Integers | 2.1 |
| Fractions | 1.5 |
| Geometry | 1.8 |
| Algebra | 2.1 |
| Sets | 2.1 |
| Statistics | 2.1 |
| **Average** | **1.95** |

Contribution to the final mark:

\[
\frac{1.95}{3}\times20=13
\]

The report can display all topics covered throughout the year while calculating the current term's contribution from that term's assessments.

**Important:** We should avoid maintaining both independent Junior Topic Scores and Topic Competency Assessments as competing sources of marks. One should become the authoritative source.

# 7. Results entry and editing

This is where I would invest heavily in usability.

Teachers should have a central **Marks Entry** workspace.

## 7.1 Teacher dashboard

```text
My Assessments

Assessment                   Entered     Status
────────────────────────────────────────────────────
S.1 Mathematics BOT           45/45      Submitted
S.2 Mathematics BOT           38/42      In Progress
S.5 Mathematics P1 EOT         0/25      Pending
S.1 Integers AoI              42/45      In Progress
```

## 7.2 Marks entry sheet

A spreadsheet-like interface.

**S.5 Physics — Paper 1 — BOT**

| Admission No. | Student | Marks /80 | Percentage | Grade | Status |
|---|---|---:|---:|---|---|
| 001 | Akera | 68 | 85 | A | Assessed |
| 002 | James | 56 | 70 | B | Assessed |
| 003 | Mary | — | — | — | Absent |
| 004 | John | 0 | 0 | E | Assessed |
| 005 | Sarah | — | — | — | Pending |

Features:

- Keyboard navigation.
- Automatic draft saving.
- Copy and paste from Excel.
- Excel import and export.
- Instant validation.
- Automatic percentages and grades.
- Missing marks indicator.
- Bulk submission.
- Teacher comments.

Teachers should never need to open 45 individual Assessment Result documents to enter 45 marks.

## 7.3 Missing marks

This needs explicit handling throughout the system.

| Status | Meaning | Recommended behaviour |
|---|---|---|
| Assessed | Mark recorded, including zero | Include |
| Pending | Mark not entered | Block publication |
| Absent | Learner missed assessment | Apply school policy |
| Exempt | Learner officially excused | Reweight where authorised |
| Not Submitted | Learner failed to submit | Apply school policy |
| Not Applicable | Assessment does not apply | Exclude |

This addresses the ICT homework problem in your example.

**A blank mark must never silently become zero.**

## 7.4 Editing and corrections

I propose this workflow:

```text
Draft
  ↓
Submitted
  ↓
Verified
  ↓
Locked
  ↓
Published
```

| Stage | Editing permission |
|---|---|
| Draft | Subject teacher |
| Submitted | Returned for correction or authorised amendment |
| Verified | Academic coordinator authorisation |
| Locked | Authorised reopening |
| Published | Formal correction and report revision |

Every correction after submission should record:

- Previous mark.
- New mark.
- Reason.
- Person responsible.
- Approval details.
- Date and time.

Affected calculations and report drafts must automatically be flagged for recalculation.

Published reports should retain their original versions.

# 8. Academic performance calculation

I recommend one shared calculation engine for O-Level and A-Level.

The policy determines the calculation.

## O-Level

```text
Homework ────────────── 10 ──┐
BOT ─────────────────── 20 ──┤
Topic AoI Average ───── 20 ──┼── Final /100
EOT ─────────────────── 50 ──┘
```

## A-Level

```text
Paper 1
├── HW     /10
├── BOT    /20
└── EOT    /50
             │
             ├── Weighted Paper Result /80 ──┐
             │                               │
Paper 2      │                               ├── Final /100
├── HW     /10                               │
├── BOT    /20                               │
└── EOT    /50                               │
                                             │
Subject Topic AoI ─────────────────── /20 ───┘
```

### Example: Physics

| Component | Result |
|---|---:|
| Paper 1 | 62.80/80 |
| Paper 2 | 65.20/80 |
| Combined papers | 64.00/80 |
| AoI average | 2.633…/3 |
| AoI contribution | 17.56/20 |
| **Final** | **81.56/100** |
| **Grade** | **B** |

Every calculated result should have a **View Calculation** action.

The academic coordinator should be able to trace any mark back to its original assessment.

### Calculation safeguards

- Component weights must total 100%.
- Maximum marks must be positive.
- Result contributions cannot exceed their configured weights.
- An AoI score of 3/3 must contribute exactly 20/20 under this policy.
- Preserve decimal precision until the configured rounding stage.
- Detect duplicate results.
- Prevent accidental inclusion of assessments from another term.

# 9. Subject classification

A-Level reporting requires another distinction.

| Subject | Classification | Include in average | Include in points |
|---|---|---|---|
| Physics | Principal | Yes | Yes |
| Chemistry | Principal | Yes | Yes |
| Mathematics | Principal | Yes | Yes |
| General Paper | Subsidiary | No | Yes |
| Subsidiary ICT | Subsidiary | No | Yes |
| Turkish | Additional | No | No |

This classification should belong to the learner's applicable programme or subject combination, since the same subject may serve different purposes for different learners.

The points scale and pass thresholds should also be configurable.

We should keep internal school grading separate from any official UNEB certificate calculation.

# 10. Reporting

Junior School should become the main academic reporting application.

## Proposed report structure

```text
Student Term Report
│
├── Student Information
│   ├── Admission Number
│   ├── Class and Stream
│   ├── House
│   └── Subject Combination
│
├── Academic Performance
│   ├── Previous Term Results
│   ├── Paper Results
│   ├── Assessment Components
│   ├── Final Marks and Grades
│   ├── Annual Marks and Grades
│   └── Teacher Comments
│
├── Competency Assessment
│   ├── Topics
│   ├── Competence Statements
│   ├── Generic Skills
│   ├── AoI Scores
│   └── Descriptors
│
├── Project Work
├── Performance Summary
├── Attendance
├── Class Teacher Remarks
├── Academic Coordinator Remarks
├── Head Teacher Remarks
└── Signatures and Stamp
```

Additional reports worth supporting:

- Examination marksheet.
- Subject performance analysis.
- Stream comparison.
- Class broadsheet.
- Missing marks report.
- Teacher assessment completion report.
- Topic competency analysis.
- Learner academic history.
- Annual promotion report.

# 11. What belongs in which application?

I would keep Education responsible for reusable academic functionality and Junior School responsible for secondary school-specific assessment and reporting.

| Functionality | Application | Approach |
|---|---|---|
| Program and Streams | Education | Existing |
| Student Groups | Education | Existing |
| Course | Education | Existing |
| Course Paper | Education | New |
| Topic | Education | Extend |
| Assessment Type | Education | New |
| Assessment Group | Education | Existing |
| Assessment Criteria | Education | Existing |
| Assessment Plan | Education | Extend |
| Assessment Result | Education | Extend |
| Assessment Plan Generator | Education | New or extend existing tooling |
| Marks Entry | Education | Improve existing tooling |
| Grading Scale | Education | Existing |
| Assessment Policy | Junior School | New |
| Topic Competency Assessment | Junior School | Adapt from Educa |
| Project Assessment | Junior School | New or extend existing |
| Subject and term calculations | Junior School | Refactor existing |
| Report approval | Junior School | Extend |
| Report cards | Junior School | Extend |
| Secondary school analytics | Junior School | Extend |

# 12. Proposed implementation sequence

| Phase | Deliverable |
|---|---|
| 1 | Curriculum, papers and subject classifications |
| 2 | Assessment types, groups, policies and grading |
| 3 | Assessment planning and bulk generation |
| 4 | Marks entry, results and corrections |
| 5 | Topic competency assessment and AoI |
| 6 | O-Level and A-Level calculation engine |
| 7 | Report generation, comments and approvals |
| 8 | Analytics, printing and end-to-end verification |

Each phase should be usable and tested before introducing the next.

---

# 13. Let's brainstorm the first decision

Before finalising this architecture, I want us to agree on **how assessments are organised operationally**.

I see two main approaches.

### Option A — Centralised assessment planning

The academic coordinator creates all assessment plans, including homework. Teachers enter results against assigned plans.

**Advantage:** Strong administrative control.

**Disadvantage:** Too much administrative work for everyday classroom assessments.

### Option B — Hybrid assessment planning (Recommended)

```text
Academic Coordinator
├── Configures assessment policies
├── Creates examination groups
├── Generates BOT, MOT and EOT plans
├── Monitors completion
└── Approves results

Subject Teacher
├── Creates homework assessments
├── Creates class tests
├── Conducts topic competency assessments
├── Enters examination marks
└── Submits results
```

The policy controls how all those marks eventually contribute to the report.

**My first question:** Should a teacher be allowed to create as many homework assignments and class tests as needed throughout the term, with the system automatically aggregating them into the configured homework contribution? Or should the school prescribe a fixed number of assessments that every teacher must conduct?

That decision influences assessment planning, missing marks validation and the calculation engine.

*Planning only. No changes made. The proposed calculations use your supplied examples; national assessment rules and the original PDF layouts still require independent verification.*