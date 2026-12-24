# Junior School S1 term reports: from mark entry to issued cards

**P0 covers the complete card.** The registrar confirms the term roster, subject choices and grading policy. Subject teachers enter HW, BOT and EOT marks, topic scores, observations and comments. The report builder combines these with approved prior-term results, project records and additional-language results to draft one learner’s card or a whole stream’s. The class teacher checks the draft and gathers role-specific remarks, approvals and the authorized promotion decision.

**Before issuing any S1 card**, reviewers must verify full coverage of all 12 sample pages: the summary and decisions (p. 1), subject competencies and skills (pp. 2–11), and projects, Turkish, keys and glossary (p. 12). Reconcile calculation discrepancies with the school register and confirm how to handle missing inputs. Keep affected cards in draft until all checks pass. A designated publisher releases approved cards and preserves each issued PDF.

**P1 improves retrieval and reprinting.** Staff can filter reports, inspect a learner’s history and reprint selected issues. Access checks and preservation of issued copies apply from P0.


## Junior School S1: current app

Start with the existing class mark sheet and report preview. The local source shows how teachers can supply marks and generate a PDF. It does not establish that the site keeps an approved copy of each term report.

Paths below start at `.local/bench/frappe-bench/apps/`. **Education** means `education/education/education/doctype/`; **Junior School** means `nl_school/nl_school/`.

| Current capability | Local evidence | Implication for S1 |
|---|---|---|
| Student records and class lists | Education `student/student.json` includes `student_name` and a naming series. `student_group/student_group.json` links year, term, program, batch, course, students and instructors. | Confirm which field holds the school’s admission number and how S1 streams map to groups. A generated record key alone proves neither. |
| Group marks | Education `assessment_result_tool/assessment_result_tool.js` loads learners, saves marks and submits results. `assessment_result/assessment_result.py` checks maximum scores, grades and duplicates. `assessment_result/assessment_result.json` includes a comment and amendment link. | Reuse the result records and validation. Submitting marks and releasing a report need separate decisions. |
| Individual PDF | Junior School `hooks.py:54` registers `public/js/student_report_generation_tool.js`. Its custom print action requires a student, assessment group, program and year. `junior_school_customization/controllers/student_report_generation_tool.py:42–100,278–329` prepares attendance, averages and a PDF from submitted results; term filtering is optional and attendance uses the first student. | Require a term, validate the S1 grading rules and assemble each learner separately. Review access before reusing the controller’s `frappe.get_all` queries. |

**Current attendance behavior.** Junior School `public/js/student_report_generation_tool.js:24-28` requires the academic year. In `junior_school_customization/controllers/student_report_generation_tool.py:207-214`, `if academic_year` takes precedence over `elif academic_term`. With both supplied, the query counts submitted attendance across the full year, even when the report covers one term.

## Proposed delivery order

**P0 - Optional attendance.** The sample does not require attendance. Leave it off by default and skip the query. If enabled, verify the selected term belongs to the selected year and require valid term dates. Query each learner’s submitted attendance from term start through term end inclusive for both single and batch reports. Block generation on invalid dates or a mismatched term; never fall back to year dates.

1. **P0 — Reuse enrollment and assessment modules.** Have the registrar confirm the admission field, S1 program, stream groups, term roster, subject choices and teacher assignments. Reconcile duplicates and missing links before opening entry. Use Program Enrollment and Student Group to derive each learner’s expected subjects. Configure Assessment Plans, assessment groups and grading scales against the approved term policy. Preserve the roster as of the reporting term so transfers do not rewrite history.
2. **P0 — Extend Assessment Result Tool for teachers.** Default to the active year and term. Teachers choose an assigned stream, subject and plan once. Load one row per enrolled learner with existing marks and comments. Support keyboard navigation and spreadsheet paste keyed by admission number. Preview unmatched, repeated and out-of-range rows before saving. Keep zero, missing, absent and exempt distinct; require an approved reason for exceptions. Save drafts, show saved and outstanding counts, flag conflicting edits and resume at incomplete rows. Recheck assignment and values on the server for every row. Submit complete results together and lock them for review.
3. **P0 — Add a Term Report record and extend the generation tool.** From a student, choose **Create term report**. From a stream, choose **Create reports** for selected learners or the full roster. Both actions show the term, eligible count, existing reports and blockers before confirmation. Use the same per-learner builder for both. Pull submitted results and comments automatically. Include attendance only when enabled. Return created, skipped and failed counts with reasons and retry only failures. Enforce one report series per school, student, year and term, with unique revisions even under concurrent retries. Open an existing draft without overwriting comments.
4. **P0 — Add review and publication controls.** Class teachers check subject coverage, totals, remarks and any enabled attendance figures, then send drafts for review. A designated reviewer can return a report with a reason or approve it. A publisher can release approved reports individually or by selection. Recheck permissions, completeness and unchanged source versions at release; changed inputs require fresh review. Freeze the values, grading policy, source references and private PDF. Record actor, time and reason for each transition. For corrections, require a reason, amend the source through its authorized workflow, then create a linked revision and repeat review. Keep the previous issue current until its replacement publishes; retain superseded copies for authorized audit.
5. **P1 — Extend retrieval and printing.** Add a Term Reports list with filters for year, term, program, stream, status and missing subject. Offer **Needs attention**, **Ready to publish** and **Published** views. Open a learner’s history newest term first, with revision, issue date and current status. Reprint the stored issue individually or in a selected batch. Keep drafts visibly marked and separate from issued copies.

## Search and access rules from the first release

Search by exact admission number first, preserving leading zeros, or by case-insensitive name tokens. Show authorized matches with admission number and stream to distinguish shared names. Never auto-select an ambiguous match. If the site lacks a reliable admission field, add a school-scoped unique text field and reconcile existing records before enabling lookup.

**Access gate:** permitted action AND authorized school AND term-specific assignment or verified learner relationship AND permitted report state. Apply this server-side before suggestions, counts, pagination and data retrieval. Subject teachers edit only assigned results; class teachers see their assigned reports. Restrict review and release to designated staff. If family access is enabled, show only the linked learner’s current published issue for each term. Recheck direct links, legacy preview, batch requests, exports and private downloads. Reject mixed-scope selections before processing; return the same empty search response for inaccessible and unknown learners.

## Proposed acceptance tests

Use synthetic S1 rosters across two streams and two terms. These targets require runtime testing.

- **Bulk entry:** Paste 40 rows including a zero, an absence and one excessive score. Flag the exact invalid cell, preserve valid edits after save and reload, and block submission until corrected. A stale second save must overwrite zero newer marks.
- **Creation:** With defaults set, reach a single draft in at most two actions from a student record. For 40 eligible learners including that draft, create 39 and skip one. Repeat twice concurrently: still 40 distinct reports. Compare each learner’s subject totals against the source.
- **Attendance regression:** For one learner in the same academic year, record 12 submitted present days in term 1 and 19 in term 2. Supply both year and term. With attendance enabled, single and batch reports must show 12 and 19 respectively, never 31. Use different totals for the last learner to detect cross-row reuse. With attendance disabled, verify zero attendance queries and no attendance field in the PDF.
- **Publication:** Block every incomplete, returned, changed or unapproved report. Correct one issued mark: require fresh approval, retain two revisions, expose one current issue and reproduce the original PDF byte for byte for authorized audit.
- **Retrieval:** An exact leading-zero lookup finds one authorized learner; a shared name lists both permitted matches. Combined term, stream and status filters match fixture counts. A transferred learner retains both terms in history. Across suggestions, counts, direct URLs, batch operations and downloads, disclose zero unauthorized records and permit zero unauthorized writes.

## Junior School report: capture and print

**Observed:** The supplied PDF shows an S.1 end-of-Term 3 report. Use its 12 pages as a local acceptance sample. **Proposed:** Map the fields below to Junior School only after the school confirms its subjects, terms, scales and signatories. The calculations in `new shool.txt` (phases 3–5) are hypotheses to test.

| PDF evidence | Capture or derive | Print and acceptance check |
|---|---|---|
| p. 1 header | School and report title, class, term, year, learner display name, admission number, stream and house from the reporting-period enrolment. Confirm the meaning of the extra numeric header field before mapping it. | Use the approved school header and learner image if required. Check the enrolment as of issue, including leading zeros in identifiers. |
| p. 1 subject grid | For each enrolled subject, retrieve approved Term 1 and 2 results. Record homework (HW), beginning-of-term test (BOT) and end-of-term exam (EOT) percentages with status. Derive Activity of Integration (AoI), final and yearly marks and both grades. Capture reviewed subject comment and teacher initials separately. | Match the 12 ordered rows, including subjects with missing components. Print weights, abbreviation key and three summary means. Preserve input precision such as English Term 2 at 88.63. |
| p. 1 close | Capture promotion decision, destination class and year, plus class teacher, coordinator and head teacher comments and approvals. | Print approved comments under the correct roles, with space for signatures and stamp. Check that long comments remain visible and promotion requires authorization. |
| pp. 2–8 | Mathematics, English, Biology, Chemistry, Physics, History and Geography respectively. Key each row by subject, term and topic code; capture competency text, topic score, generic skill or learner observation and teacher initials. Derive descriptor from score. | One subject per sample page; expect 14, 9, 7, 8, 8, 6 and 7 topics. Keep term groups visible. Topic code T2 means topic 2; the separate term field controls inclusion. |
| pp. 9–11 | p. 9 Physical Education (6) and Entrepreneurship (5); p. 10 Kiswahili (5) and IRE (3); p. 11 ICT (8). Same topic fields as above. | Restart topic numbering by subject. Across pp. 2–11 expect 86 topic slots and 81 numeric scores. Preserve blank slots for review. Repeat headers on overflow and keep each score beside its own text. |
| p. 12 | Capture each project's sequence, title, objective, remarks, supervisor and score. Capture Turkish separately as an additional language with topic, generic skill and score. Store approved legend and glossary text by policy version. | Sample has three scores of 2.8 and Turkish at 100.0. Print all four separately, the identifier/range/descriptor key, A–E ranges and full grade descriptions, and definitions of competency, descriptor, generic skills, identifier and score. Confirm project scale and inclusion rules before publication. |

## Calculation evidence and discrepancies

**Observed:** Page 1 gives weights of 10%, 20%, 20% and 50%. Page 12 pairs Basic with identifier 1.0 (0.9–1.4), Moderate with 2.0 (1.5–2.4) and Outstanding with 3.0 (2.5–3.0). Its grade key reads A 85–100, B 70–84, C 60–69, D 45–59 and E 0–44.

**Inferred replay:** Average scored Term 3 topics equally within each subject (`a`). Use `F = 0.10 × HW + 0.20 × BOT + 20 × a / 3 + 0.50 × EOT` and `Y = (Term 1 + Term 2 + F) / 3`. Average each measure equally across the 12 grid subjects; exclude projects and Turkish in this test. Keep decimals through aggregation. The replay assumes zero for blank ICT homework and skips the unscored ICT topic solely to test the printed result.

- **Mathematics, pp. 1–2:** `(2.1 + 1.5 + 1.8 + 2.1 + 2.1 + 2.1) / 6 = 1.95`. Display 2.0; use 1.95 for `7.5 + 18.8 + 13 + 42.5 = 81.8 B`. Yearly `(83.7 + 70.2 + 81.8) / 3 = 78.566… → 78.6 B`. Using 2.0 prematurely gives 82.1.
- **ICT, pp. 1 and 11:** BOT 65, AoI 2.2 and EOT 82 contribute `13 + 14.666… + 41 = 68.666…`. Zero homework yields 68.7 C and 78.5 B yearly. An approved exemption with proportional redistribution gives `68.666… / 0.90 = 76.3 B` rounded. The blank alone establishes neither treatment.
- **Row differences, replay versus print:** Biology 80.8 / 80.6 final and 76.6 / 76.5 yearly; Kiswahili 95.3 / 95.1 final and 95.1 / 95.0 yearly; Chemistry 71.1 / 71.0 yearly. Using the printed finals for Biology and Kiswahili reproduces their printed yearly marks. Chemistry still differs. Request source precision, adjustments and calculation order before attributing a cause.

| Measure | Mean of p. 1 displayed subject values | Replay before display rounding | Printed summary |
|---|---:|---:|---:|
| AoI | 28.8 / 12 = 2.40 | 28.65 / 12 = 2.3875 | 2.38 |
| Final | 997.9 / 12 = 83.1583… | 998.28 / 12 = 83.19 | 83.17 |
| Yearly | 990.6 / 12 = 82.55 | 990.87 / 12 = 82.5725 | 82.57 |

The reconstructed AoIs in grid order are 1.95, 2.90, 2.10, 2.50, 2.30, 2.70, 2.55, 2.25, 2.40, 2.40, 2.40 and 2.20. Ordinary nearest rounding gives **2.39**, contrary to the note's claim of a match. Only the replayed yearly mean rounds to its printed summary. Retain discrepancies for reconciliation; avoid corrections designed solely to force a match.

## School decisions and release tests

1. **Completeness:** Require a score or explicit status per expected item. Recorded zero counts where valid. Missing, absent or unsubmitted → hold until the school resolves the status. Exempt or never assigned → apply only an approved exclusion and denominator rule. No eligible inputs → show unavailable. Never silently drop a subject from a summary. Test all branches, including a missing prior term.
2. **Precision and grades:** Proposed default: preserve raw decimal scores, round half up only for display (one decimal for subject AoI, final and yearly; two for summaries), and grade unrounded percentages by descending lower bounds 85, 70, 60, 45 and 0. Confirm treatment of 84.95 displaying as 85.0 before release; show extra precision if needed. Test 84.7 B, 85 A and both sides of every cutoff. Validate percentages within 0–100 and weights totalling 100%. Test topic boundaries 0.9, 1.4, 1.5, 2.4, 2.5 and 3.0; flag finer values between printed bands and scores outside the key pending policy. Confirm whether outcome scores feed each topic and how to aggregate them.
3. **Content review:** Page 11 has scores only at T1, T4 and T7; T5, T6 and T8 contain poetry text. Page 2 T2 pairs integer calculations with writing numbers in words. Route these to subject teachers. Check skill statements against competencies, spelling, abbreviation consistency and the incomplete generic-skills definition on p. 12. Repeated comments provide insufficient evidence for automatic comment thresholds.
4. **Release:** Reviewers reconcile discrepancies against the original register, approve rules and any documented overrides, then preview a de-identified PDF. Check all 12 sample pages, including paired subjects, project blocks, glossary, long text and stamp clearance. Reprint from the approved snapshot and verify identical marks, grades, comments and decisions. Hold publication on unresolved data, missing approval or clipped content.
