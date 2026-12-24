"""M2 seed: Light Academy S.1 2026 e2e dataset into base-erp.localhost.
Idempotent (get-or-create / skip submitted AR / topic upsert via save_topic_rows).
Run: env/bin/python /tmp/seed_m2_e2e.py  (cwd = bench root, as frappe user)
"""
import json
from unittest.mock import patch

import frappe

SITE = "base-erp.localhost"
SITES_PATH = "/home/frappe/benches/frappe-bench/sites"
DATASET = "/workspace/base-erp/e2e_dataset.json"
YEAR = "2026"
YEARS = {"2026": ("2026-01-05", "2026-12-31"), "2027": ("2027-01-01", "2027-12-31")}
TERMS = {  # label: (start, end)
    "Term 1": ("2026-02-09", "2026-05-15"),
    "Term 2": ("2026-06-01", "2026-08-21"),
    "Term 3": ("2026-09-14", "2026-12-04"),
}
PROGRAM = "O Level"
GRADING_SCALE = "Light Academy Grading Scale"
CRITERIA = ["Homework", "Beginning of Term Test", "End of Term Exam"]
ABBR = {
    "Mathematics": "MAT", "English": "ENG", "Biology": "BIO", "Chemistry": "CHEM",
    "Physics": "PHY", "History": "HIS", "Geography": "GEO",
    "Physical Education": "PE", "Entrepreneurship": "ENT", "Kiswahili": "KIS",
    "I.R.E": "IRE", "ICT": "ICT",
}
STUDENT_SPEC = [  # (full_name, email, custom_student_id)
    ("YAHYA ADAM HASSAN", "yahya.hassan@example.com", "261078"),
    ("AISHA NAMONO", "aisha.namono@example.com", "261079"),
]
REPORTS_USER = "la.reports@example.com"
FAILURES = []


def get_or_create(doctype, filters, values=None):
    name = frappe.db.get_value(doctype, filters, "name")
    if name:
        return frappe.get_doc(doctype, name)
    doc = frappe.new_doc(doctype)
    for k, v in {**filters, **(values or {})}.items():
        setattr(doc, k, v)
    doc.insert()
    return doc


def grading_scale():
    if not frappe.db.exists("Grading Scale", GRADING_SCALE):
        doc = frappe.new_doc("Grading Scale")
        doc.grading_scale_name = GRADING_SCALE
        for grade, thr in {"A": 85, "B": 70, "C": 60, "D": 45, "E": 0}.items():
            doc.append("intervals", {"grade_code": grade, "threshold": thr})
        doc.insert()
        doc.submit()
    else:
        doc = frappe.get_doc("Grading Scale", GRADING_SCALE)
        if doc.docstatus == 0:
            doc.submit()
    return GRADING_SCALE


def assessment_group():
    if frappe.db.exists("Assessment Group", "All Assessment Groups"):
        return "All Assessment Groups"
    frappe.get_doc({"doctype": "Assessment Group",
                    "assessment_group_name": "All Assessment Groups",
                    "is_group": 1}).insert(ignore_mandatory=True)
    return "All Assessment Groups"


def student(email, full_name, custom_id):
    name = (frappe.db.get_value("Student", {"student_email_id": email}, "name")
            or frappe.db.get_value("Student", {"custom_student_id": custom_id}, "name"))
    if name:
        return frappe.get_doc("Student", name)
    parts = full_name.split()
    doc = frappe.new_doc("Student")
    doc.first_name = parts[0]
    if len(parts) > 2 and frappe.get_meta("Student").has_field("middle_name"):
        doc.middle_name = " ".join(parts[1:-1])
    doc.last_name = parts[-1] if len(parts) > 1 else ""
    doc.student_name = full_name
    doc.student_email_id = email
    doc.enabled = 1
    if frappe.get_meta("Student").has_field("custom_student_id"):
        doc.custom_student_id = custom_id
    from education.education.doctype.student.student import Student as StudentDoc
    with patch.object(StudentDoc, "set_missing_customer_details", lambda self: None):
        doc.insert()
    return doc


def student_group(group_name, term_docname, students):
    if frappe.db.exists("Student Group", {"student_group_name": group_name}):
        doc = frappe.get_doc("Student Group", {"student_group_name": group_name})
        have = {r.student for r in doc.get("students", [])}
        missing = [s.name for s in students if s.name not in have]
        if missing:
            for s in students:
                if s.name in missing:
                    doc.append("students", {"student": s.name, "active": 1})
            doc.save(ignore_permissions=True)
        return doc.name
    doc = frappe.new_doc("Student Group")
    doc.student_group_name = group_name
    doc.academic_year = YEAR
    doc.academic_term = term_docname
    doc.group_based_on = "Batch"
    doc.program = PROGRAM
    for s in students:
        doc.append("students", {"student": s.name, "active": 1})
    doc.insert()
    return doc.name


def plan(course, term_label, term_docname, group_name):
    plan_name = f"LA {course} {term_label} 2026"
    existing = frappe.db.get_value("Assessment Plan", {"assessment_name": plan_name}, "name")
    if existing:
        doc = frappe.get_doc("Assessment Plan", existing)
        if not doc.get("assessment_criteria"):
            for c in CRITERIA:
                doc.append("assessment_criteria", {"assessment_criteria": c, "maximum_score": 100})
            doc.save(ignore_permissions=True)
        return existing
    doc = frappe.new_doc("Assessment Plan")
    doc.assessment_name = plan_name
    doc.student_group = group_name
    doc.assessment_group = ASSESS_GROUP
    doc.grading_scale = GRADING_SCALE
    doc.course = course
    doc.program = PROGRAM
    doc.academic_year = YEAR
    doc.academic_term = term_docname
    doc.schedule_date = TERMS[term_label][0]
    doc.from_time = "08:00:00"
    doc.to_time = "10:00:00"
    doc.maximum_assessment_score = 300
    for c in CRITERIA:
        doc.append("assessment_criteria", {"assessment_criteria": c, "maximum_score": 100})
    doc.insert()  # draft, like tests
    return doc.name


def main():
    global ASSESS_GROUP
    frappe.init(site=SITE, sites_path=SITES_PATH)
    frappe.connect()
    frappe.set_user("Administrator")
    with open(DATASET) as f:
        data = json.load(f)

    for yname, (ystart, yend) in YEARS.items():
        get_or_create("Academic Year", {"academic_year_name": yname},
                      {"year_start_date": ystart, "year_end_date": yend})
    frappe.db.commit()

    terms = {}
    for label, (start, end) in TERMS.items():
        t = get_or_create("Academic Term", {"academic_year": YEAR, "term_name": label},
                          {"term_start_date": start, "term_end_date": end})
        terms[label] = t.name
    frappe.db.commit()
    print("TERMS", terms, flush=True)

    get_or_create("Program", {"program_name": PROGRAM})
    subjects = data["subjects"]
    for course in subjects:
        get_or_create("Course", {"course_name": course},
                      {"course_abbreviation": ABBR.get(course, course[:3].upper())})
    grading_scale()
    for c in CRITERIA:
        get_or_create("Assessment Criteria", {"assessment_criteria": c})
    ASSESS_GROUP = assessment_group()
    frappe.db.commit()

    students = {}  # dataset full name -> Student doc
    for full_name, email, custom_id in STUDENT_SPEC:
        students[full_name] = student(email, full_name, custom_id)
    frappe.db.commit()
    for n, s in students.items():
        print("STUDENT", n, "->", s.name, "custom_student_id=", getattr(s, "custom_student_id", None), flush=True)

    groups, plans = {}, {}  # (course, term_label) -> name
    for course in subjects:
        for label in TERMS:
            gname = f"S.1 D {course} {label}"
            groups[(course, label)] = student_group(gname, terms[label], list(students.values()))
            plans[(course, label)] = plan(course, label, terms[label], groups[(course, label)])
    frappe.db.commit()
    print("GROUPS", len(groups), "PLANS", len(plans), flush=True)

    # --- Assessment Results (submitted, skip existing submitted) ---
    has_status = frappe.get_meta("Assessment Result Detail").has_field("custom_assessment_status")
    if not has_status:
        FAILURES.append("Assessment Result Detail has no custom_assessment_status field")
    ar_ok = ar_skip = 0
    for ds in data["students"]:
        stu = students[ds["name"]]
        stu_name = getattr(stu, "student_name", None) or stu.title or ds["name"]
        for course in subjects:
            marks = ds["marks"][course]
            for label in TERMS:
                pl = plans[(course, label)]
                existing = frappe.db.get_value(
                    "Assessment Result",
                    {"student": stu.name, "assessment_plan": pl, "docstatus": 1}, "name")
                if existing:
                    ar_skip += 1
                    continue
                if label == "Term 3":
                    hw = marks.get("hw") or {}
                    hw_val = hw.get("value")
                    scores = [(hw_val if hw_val is not None else 0, hw.get("status") or "scored"),
                              (marks["bot"], "scored"), (marks["eot"], "scored")]
                    comment = marks.get("comment") or ""
                else:
                    target = marks["term1"] if label == "Term 1" else marks["term2"]
                    scores = [(target, "scored")] * 3
                    comment = ""
                try:
                    doc = frappe.new_doc("Assessment Result")
                    doc.student = stu.name
                    doc.student_name = stu_name
                    doc.assessment_plan = pl
                    doc.course = course
                    doc.program = PROGRAM
                    doc.academic_year = YEAR
                    doc.academic_term = terms[label]
                    doc.student_group = groups[(course, label)]
                    doc.assessment_group = ASSESS_GROUP
                    doc.grading_scale = GRADING_SCALE
                    doc.maximum_score = 300
                    doc.comment = comment
                    for crit, (score, status) in zip(CRITERIA, scores):
                        row = {"assessment_criteria": crit, "score": score, "maximum_score": 100}
                        if has_status:
                            row["custom_assessment_status"] = status
                        doc.append("details", row)
                    doc.insert()
                    doc.submit()
                    frappe.db.commit()
                    ar_ok += 1
                except Exception as exc:
                    frappe.db.rollback()
                    msg = f"AR {ds['name']} {course} {label}: {type(exc).__name__}: {exc}"
                    FAILURES.append(msg)
                    print("AR_FAIL", msg, flush=True)
    print("AR created_ok=", ar_ok, "skipped_existing_submitted=", ar_skip, flush=True)

    # --- Topic scores (save_topic_rows, upsert, chunk per student) ---
    from nl_school.junior_school_customization.controllers.assessment_entry import save_topic_rows
    topic_totals = {}
    for ds in data["students"]:
        stu = students[ds["name"]]
        rows = []
        for t in ds["topics"]:
            rows.append({
                "student": stu.name,
                "course": t["course"],
                "academic_year": YEAR,
                "academic_term": terms[t["term_label"]],
                "term_label": t["term_label"],
                "topic_code": t["topic_code"],
                "competency": t.get("competency"),
                "score": t.get("score"),
                "status": t.get("status"),
                "observation": t.get("observation"),
                "initials": t.get("initials"),
            })
        result = save_topic_rows(json.dumps(rows))
        frappe.db.commit()
        topic_totals[ds["name"]] = {"rows_sent": len(rows), "saved": len(result.get("saved", [])),
                                    "errors": result.get("errors", [])}
        print(f"TOPICS {ds['name']}: sent={len(rows)} saved={len(result.get('saved', []))} "
              f"errors={len(result.get('errors', []))} {json.dumps(result.get('errors', []))}", flush=True)

    # --- UI user (two-step password) ---
    user_check = None
    if not frappe.db.exists("User", REPORTS_USER):
        u = frappe.new_doc("User")
        u.email = REPORTS_USER
        u.first_name = "Light Academy"
        u.last_name = "Reports"
        u.enabled = 1
        u.insert(ignore_permissions=True)
        u.add_roles("Academics User", "Education Manager")
        frappe.db.commit()
        u = frappe.get_doc("User", REPORTS_USER)
        if not getattr(u, "new_password", None):
            u.new_password = "LaReports#2026"
            u.save(ignore_permissions=True)
        frappe.db.commit()
    else:
        try:
            from frappe.auth import check_password
            check_password(REPORTS_USER, "LaReports#2026")
        except Exception:
            u = frappe.get_doc("User", REPORTS_USER)
            u.new_password = "LaReports#2026"
            u.save(ignore_permissions=True)
            frappe.db.commit()
    try:
        from frappe.auth import check_password
        user_check = f"check_password OK -> {check_password(REPORTS_USER, 'LaReports#2026')}"
    except Exception as exc:
        user_check = f"check_password FAIL {type(exc).__name__}: {exc}"
        FAILURES.append(user_check)
    u_roles = frappe.get_doc("User", REPORTS_USER).get("roles") if frappe.db.exists("User", REPORTS_USER) else []
    print("USER", REPORTS_USER, "exists=", bool(frappe.db.exists("User", REPORTS_USER)),
          "roles=", [r.role for r in u_roles], user_check, flush=True)

    # --- VERIFY ---
    print("===VERIFY===")
    print("years:", [y for y in YEARS if frappe.db.exists("Academic Year", y)])
    print("terms under 2026:", frappe.db.count("Academic Term", {"academic_year": YEAR}), terms)
    print("courses:", frappe.db.count("Course", {"course_name": ["in", subjects]}))
    all_groups = frappe.get_all("Student Group", filters={"academic_year": YEAR, "program": PROGRAM},
                                fields=["student_group_name"])
    print("S.1 D groups:", sum(1 for g in all_groups if g.student_group_name.startswith("S.1 D ")), "/", len(subjects) * 3)
    all_plans = frappe.get_all("Assessment Plan", filters={"academic_year": YEAR, "program": PROGRAM},
                               fields=["assessment_name"])
    print("LA plans:", sum(1 for p in all_plans if p.assessment_name.startswith("LA ")), "/", len(subjects) * 3)
    for full_name, stu in students.items():
        print(f"{full_name}: AR submitted={frappe.db.count('Assessment Result', {'student': stu.name, 'docstatus': 1})}"
              f" topic_rows={frappe.db.count('Junior Topic Score', {'student': stu.name})}"
              f" (save_topic_rows sent={topic_totals[full_name]['rows_sent']} saved={topic_totals[full_name]['saved']} errors={len(topic_totals[full_name]['errors'])})")
    yahya = students["YAHYA ADAM HASSAN"]
    ymath = frappe.db.get_value("Assessment Result",
                                {"student": yahya.name, "assessment_plan": plans[("Mathematics", "Term 3")], "docstatus": 1}, "name")
    if ymath:
        d = frappe.get_doc("Assessment Result", ymath)
        comps = [(r.assessment_criteria, r.score, r.maximum_score,
                  getattr(r, "custom_assessment_status", None)) for r in d.get("details", [])]
        total = sum(c[1] or 0 for c in comps)
        print(f"Yahya Term3 Mathematics AR={ymath} total={total} pct={total / 300 * 100} components={comps} comment={d.comment!r}")
    aisha = students["AISHA NAMONO"]
    achem = frappe.db.get_value("Assessment Result",
                                {"student": aisha.name, "assessment_plan": plans[("Chemistry", "Term 3")], "docstatus": 1}, "name")
    if achem:
        d = frappe.get_doc("Assessment Result", achem)
        for r in d.get("details", []):
            print(f"Aisha Term3 Chemistry detail {r.assessment_criteria}: score={r.score} status={getattr(r, 'custom_assessment_status', None)!r}")
    print("USER_CHECK", user_check)
    print("FAILURES", json.dumps(FAILURES, indent=2))
    frappe.db.commit()


if __name__ == "__main__":
    main()
