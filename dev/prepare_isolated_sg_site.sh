#!/usr/bin/env bash
# Disposable isolated Frappe runtime for the student-group (SG) baseline proof.
#
# Run INSIDE container base-erp-frappe-1 (it is already the frappe container):
#   docker cp "C:\Users\user\AppData\Local\Temp\opencode\sg-baseline\education" base-erp-frappe-1:/tmp/sg-baseline-src/education
#   docker cp "C:\Users\user\AppData\Local\Temp\opencode\sg-baseline\nl_school" base-erp-frappe-1:/tmp/sg-baseline-src/nl_school
#   docker exec -u frappe base-erp-frappe-1 bash /workspace/base-erp/dev/prepare_isolated_sg_site.sh
#
# Guarantees: never writes to the live bench apps (education/nl_school are
# copies; frappe/erpnext are symlinks used read-only), never touches site
# base-erp.localhost (new site = new database), never stops containers.
# Sidebar guard writes land only in the isolated copies.
#
# WORKER REQUIREMENT: migrate's deferred-insert flush (and any non-test
# Program Enrollment enqueue) needs a consumer on this bench's redis DB 15.
# Without one, migrate stalls in the flush loop. Start it before migrate:
#   docker exec -u frappe base-erp-frappe-1 bash -lc \
#     'cd /tmp/sg-bench/sites && PYTHONPATH=/tmp/sg-bench/apps/education:/tmp/sg-bench/apps/nl_school:/tmp/sg-bench/apps/frappe:/tmp/sg-bench/apps/erpnext ../env/bin/python -m frappe.utils.bench_helper frappe worker --queue short,default,long > /tmp/sg-worker.log 2>&1'
# The smoke below sets frappe.in_test=True, so its sync runs inline and
# bypasses the worker; that bypass does NOT cover migrate or Desk submits.
set -euo pipefail

SG_BENCH="${SG_BENCH:-/tmp/sg-bench}"
SITE="${SITE:-sg-test.localhost}"
export SG_BENCH SITE LIVE_BENCH
LIVE_BENCH="${LIVE_BENCH:-/home/frappe/benches/frappe-bench}"
SG_SRC="${SG_SRC:-/tmp/sg-baseline-src}"
PROJECT="${PROJECT:-/workspace/base-erp}"
# Bench .pth entries are app REPO ROOTS (the package dir sits inside), e.g.
# education.pth -> .../apps/education. Isolated repo roots must precede the
# live env's editable finders, and the live apps dir stays off PYTHONPATH.
export PYTHONPATH="$SG_BENCH/apps/education:$SG_BENCH/apps/nl_school:$SG_BENCH/apps/frappe:$SG_BENCH/apps/erpnext"
export PYTHONDONTWRITEBYTECODE=1

: "${MARIADB_ROOT_PASSWORD:?Missing MARIADB_ROOT_PASSWORD in container env}"
: "${ERP_ADMIN_PASSWORD:?Missing ERP_ADMIN_PASSWORD in container env}"

for need in "$SG_SRC/education/education/hooks.py" "$SG_SRC/nl_school/nl_school/hooks.py"; do
	if [ ! -f "$need" ]; then
		echo "BLOCKER: baseline tree missing $need" >&2
		echo "Stage it first (see header docker cp commands)." >&2
		exit 1
	fi
done
# Resumable: a previous interrupted run leaves site/DB state behind; stages
# below skip work already done (existing site, already-installed apps).
# Never resume while a previous bench_helper child from this script is alive.
if pgrep -f "bench_helper frappe --site $SITE" >/dev/null 2>&1; then
	echo "Refusing: a bench_helper for $SITE is already running (pgrep). Wait for it, then rerun." >&2
	exit 1
fi

echo "== skeleton $SG_BENCH (site $SITE)"
mkdir -p "$SG_BENCH/apps" "$SG_BENCH/sites" "$SG_BENCH/config" "$SG_BENCH/logs"
ln -sfn "$LIVE_BENCH/env" "$SG_BENCH/env"
ln -sfn "$LIVE_BENCH/apps/frappe" "$SG_BENCH/apps/frappe"
ln -sfn "$LIVE_BENCH/apps/erpnext" "$SG_BENCH/apps/erpnext"

echo "== baseline trees (pinned + assessment overlay, trees 5172b1c / 6c1dc6f)"
for app in education nl_school; do
	mkdir -p "$SG_BENCH/apps/$app"
	(cd "$SG_SRC/$app" && tar --exclude=.git --exclude=node_modules --exclude=__pycache__ --exclude=.ruff_cache -cf - .) \
		| (cd "$SG_BENCH/apps/$app" && tar -xf -)
done

echo "== overlay current live M1/M2 SG files onto the baseline copies"
LIVE="$LIVE_BENCH/apps"
# Save baseline nl utils before replacing it (merge below needs its old helpers).
cp "$SG_BENCH/apps/nl_school/nl_school/junior_school_customization/utils.py" /tmp/sg-nl-utils-baseline.py

edu_overlay=(
	"education/student_group_sync.py"
	"education/test_student_group_sync.py"
	"education/doctype/student_group/student_group.json"
	"education/doctype/student_group/student_group.js"
	"education/doctype/student_group/student_group.py"
	"education/doctype/student_group_membership_history/__init__.py"
	"education/doctype/student_group_membership_history/student_group_membership_history.json"
	"education/doctype/student_group_membership_history/student_group_membership_history.py"
	"education/doctype/program_enrollment/program_enrollment.json"
	"education/doctype/program_enrollment/program_enrollment.js"
	"education/doctype/program_enrollment_tool/program_enrollment_tool.py"
	"education/doctype/program_enrollment_tool/test_program_enrollment_tool.py"
)
for rel in "${edu_overlay[@]}"; do
	mkdir -p "$SG_BENCH/apps/education/education/$(dirname "$rel")"
	cp "$LIVE/education/education/$rel" "$SG_BENCH/apps/education/education/$rel"
done

nl_overlay=(
	"nl_school/junior_school_customization/utils.py"
	"nl_school/junior_school_customization/doctype/student_transfer/student_transfer.py"
	"nl_school/junior_school_customization/doctype/student_transfer/test_enrollment_moves.py"
	"nl_school/junior_school_customization/doctype/enhanced_program_enrollment_tool/enhanced_program_enrollment_tool.py"
	"nl_school/junior_school_customization/doctype/enhanced_program_enrollment_tool/test_enhanced_program_enrollment_tool.py"
	"nl_school/junior_school_customization/doctype/automated_program_enrollment_tool/automated_program_enrollment_tool.py"
)
for rel in "${nl_overlay[@]}"; do
	mkdir -p "$SG_BENCH/apps/nl_school/$(dirname "$rel")"
	cp "$LIVE/nl_school/$rel" "$SG_BENCH/apps/nl_school/$rel"
done
echo "== merge live Assessment Plan stream field into baseline assessment_plan.json (field-level only)"
"$SG_BENCH/env/bin/python" - <<'PY'
import json, os
from pathlib import Path

live_p = Path(os.environ["LIVE_BENCH"]) / "apps/education/education/education/doctype/assessment_plan/assessment_plan.json"
sg_p = Path(os.environ["SG_BENCH"]) / "apps/education/education/education/doctype/assessment_plan/assessment_plan.json"
live = json.loads(live_p.read_text())
stream = next(f for f in live["fields"] if f["fieldname"] == "stream")
doc = json.loads(sg_p.read_text())
names = [f["fieldname"] for f in doc["fields"]]
if "stream" not in names:
    doc["fields"].insert(names.index("program") + 1, stream)
order = doc.get("field_order", [])
if "stream" not in order:
    order.insert(order.index("program") + 1, "stream")
    doc["field_order"] = order
sg_p.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n")
print(f"assessment_plan merge: fields={len(doc['fields'])} stream_in_fields={'stream' in [f['fieldname'] for f in doc['fields']]} order_after_program={doc['field_order'][doc['field_order'].index('stream')-1]}")
PY
# Kept from baseline on purpose (live versions drop assessment fields/hooks):
# education/hooks.py, doctype/program/program.json,
# doctype/program_enrollment_course/*.json (include_in_average etc.),
# doctype/student_group_instructor/*.json (paper_code), nl_school/hooks.py.

echo "== merges: baseline-only behaviour re-added on top of live M1/M2 files"
"$SG_BENCH/env/bin/python" - <<'PY'
import os
from pathlib import Path

B = Path(os.environ["SG_BENCH"])
# 1) education StudentGroup.validate: restore baseline instructor-paper guard
#    (baseline child doctype still has paper_code; live .py dropped the check).
sg = B / "apps/education/education/education/doctype/student_group/student_group.py"
text = sg.read_text()
guard = (
    "\t\tif any(row.paper_code for row in self.instructors):\n"
    "\t\t\tpapers = {p.paper_code for p in frappe.get_doc(\"Course\", self.course).papers} if self.course else set()\n"
    "\t\t\tfor row in self.instructors:\n"
    "\t\t\t\tif row.paper_code and row.paper_code not in papers:\n"
    "\t\t\t\t\tfrappe.throw(_(\"Instructor paper must belong to the group course.\"))\n"
)
anchor = "\tdef validate(self):\n"
assert anchor in text and "Instructor paper must belong" not in text
sg.write_text(text.replace(anchor, anchor + guard, 1))

# 2) nl_school utils: live file + baseline promote/process helpers (kept so the
#    baseline promotion-rules API still exists next to live M2 helpers).
base = Path("/tmp/sg-nl-utils-baseline.py").read_text()
old = base[base.index("def promote_students_based_on_rules"):base.index("def enroll_students_based_on_promotion")]
nl = B / "apps/nl_school/nl_school/junior_school_customization/utils.py"
text = nl.read_text()
assert "def enrollment_group" in text and "def promote_students_based_on_rules" not in text
nl.write_text(text.replace("def enrollment_group", old + "def enrollment_group", 1))
print("merges ok")
PY
python3 -m py_compile \
	"$SG_BENCH/apps/education/education/education/doctype/student_group/student_group.py" \
	"$SG_BENCH/apps/nl_school/nl_school/junior_school_customization/utils.py" \
	"$SG_BENCH/apps/education/education/education/student_group_sync.py" \
	"$SG_BENCH/apps/nl_school/nl_school/junior_school_customization/doctype/student_transfer/student_transfer.py"
echo "compile ok; education import path check:"
(cd "$SG_BENCH/sites" && "$SG_BENCH/env/bin/python" -c "import education,os; print(education.__file__); assert education.__file__.startswith(os.environ['SG_BENCH']+'/apps/education'), education.__file__")

echo "== site config (live pattern, redis DB 15 isolated, no default site)"
"$SG_BENCH/env/bin/python" - <<PY
import json
from pathlib import Path
cfg = json.loads(Path("$LIVE_BENCH/sites/common_site_config.json").read_text())
cfg.pop("default_site", None)
import re
for key in ("redis_cache", "redis_queue", "redis_socketio"):
	cfg[key] = re.sub(r"/\d*$", "", cfg[key].rstrip("/")) + "/15" if cfg.get(key) else "redis://redis-queue:6379/15"
cfg["db_host"] = "mariadb"
Path("$SG_BENCH/sites/common_site_config.json").write_text(json.dumps(cfg, indent=1))
print("common_site_config written (redis db 15, db_host mariadb, no default_site)")
PY
printf 'frappe\nerpnext\neducation\nnl_school\n' > "$SG_BENCH/sites/apps.txt"

bench_helper() { (cd "$SG_BENCH/sites" && "$SG_BENCH/env/bin/python" -m frappe.utils.bench_helper "$@"); }

echo "== new-site $SITE (frappe only)"
if [ -f "$SG_BENCH/sites/$SITE/site_config.json" ]; then
	echo "site exists, skipping new-site (resume)"
else
	bench_helper frappe new-site "$SITE" \
		--db-host mariadb \
		--db-root-password "$MARIADB_ROOT_PASSWORD" \
		--admin-password "$ERP_ADMIN_PASSWORD" \
		--mariadb-user-host-login-scope='%'
fi

echo "== sidebar guard: prepare (writes exports into isolated copies only)"
(cd "$SG_BENCH" && "$SG_BENCH/env/bin/python" "$PROJECT/dev/prepare_sidebars.py" --site "$SITE")

echo "== install erpnext, education, nl_school (skip already installed)"
for app in erpnext education nl_school; do
	if "$SG_BENCH/env/bin/python" -c "import json,sys; sys.exit(0 if '$app' in json.load(open('$SG_BENCH/sites/$SITE/site_config.json')).get('installed_apps',[]) else 1)"; then
		echo "$app already installed, skipping"
	else
		bench_helper frappe --site "$SITE" install-app --force "$app"
	fi
done

echo "== migrate + sidebar verify + clear-cache"
bench_helper frappe --site "$SITE" migrate
(cd "$SG_BENCH" && "$SG_BENCH/env/bin/python" "$PROJECT/dev/prepare_sidebars.py" --site "$SITE" --verify)
bench_helper frappe --site "$SITE" clear-cache
bench_helper frappe --site "$SITE" set-config developer_mode 1

echo "== smoke"
cat > "$SG_BENCH/smoke_sg.py" <<'PY'
import json
import os
import frappe

frappe.init(site=os.environ.get("SITE", "sg-test.localhost"), sites_path="sites")
frappe.connect()
frappe.set_user("Administrator")
out = {}

for dt in (
    "Program", "Program Stream", "Program Enrollment", "Student Group",
    "Student Group Membership History", "Instructor", "Student",
    "Assessment Plan", "Course Paper", "Topic Competency Assessment",
    "Assessment Policy", "Junior Term Report",
):
    assert frappe.db.exists("DocType", dt), f"missing DocType {dt}"
out["assessment_doctypes_present"] = True

suffix = frappe.generate_hash(length=6)
instr = frappe.get_doc({"doctype": "Instructor", "instructor_name": f"SG Smoke {suffix}",
                        "naming_series": "EDU-INS-.YYYY.-"}).insert(ignore_permissions=True)
out["instructor"] = instr.name

year = frappe.get_doc({"doctype": "Academic Year", "academic_year_name": f"SG Year {suffix}",
                       "year_start_date": "2026-01-01", "year_end_date": "2026-12-31"}).insert(ignore_permissions=True).name
term_doc = frappe.new_doc("Academic Term")
term_doc.academic_year, term_doc.term_name = year, "Term 1"
term_doc.term_start_date, term_doc.term_end_date = "2026-02-01", "2026-04-30"
term = term_doc.insert(ignore_permissions=True).name

def course(name):
    return frappe.get_doc({"doctype": "Course", "course_name": f"{name} {suffix}"}).insert(ignore_permissions=True).name

maths, bio = course("Maths"), course("Biology")
prog = frappe.new_doc("Program")
prog.program_name = f"SG Smoke {suffix}"
for s in ("A", "B"):
    prog.append("streams", {"stream": s})
for c in (maths, bio):
    prog.append("courses", {"course": c, "required": 1})
prog.insert(ignore_permissions=True)
out["program"] = prog.name
out["streams"] = [r.name for r in prog.streams]

student = f"SG-Smoke-{frappe.generate_hash(length=10)}"
frappe.get_doc(dict(doctype="Student", name=student, first_name=student,
                    student_name=student, enabled=1)).db_insert()
out["student"] = student

enr = frappe.new_doc("Program Enrollment")
enr.student, enr.program = student, prog.name
enr.academic_year, enr.academic_term, enr.enrollment_date = year, term, "2026-02-10"
enr.student_batch_name = prog.streams[0].name
for c in (maths, bio):
    enr.append("courses", {"course": c})
frappe.in_test = True  # live M1 sync runs inline in tests instead of RQ
enr.insert(ignore_permissions=True)
enr.submit()
enr.reload()
out["enrollment"] = enr.name
out["group_sync_status"] = enr.get("group_sync_status")

from education.education.student_group_sync import reconcile_student_groups
reconcile_student_groups(academic_year=year)

groups = frappe.get_all("Student Group", filters={"program": prog.name}, fields=[
    "name", "group_based_on", "group_type", "membership_mode", "batch", "course",
    "active_student_count"])
out["group_count"] = len(groups)
out["group_types"] = sorted({g.group_type for g in groups})
out["membership_modes"] = sorted({g.membership_mode for g in groups})
out["groups"] = [g.name for g in groups]
member_rows = frappe.db.count("Student Group Student", {"parent": ["in", [g.name for g in groups]], "student": student})
out["membership_rows_for_student"] = member_rows
history = frappe.db.count("Student Group Membership History", {"student": student, "action": "Joined"})
out["history_joined_rows"] = history

assert out["group_sync_status"] == "Completed", out
assert out["group_count"] == 6, out
assert set(out["group_types"]) == {"Class", "Class + Stream", "Class + Subject", "Class + Stream + Subject"}, out
assert out["membership_modes"] == ["Automatic"], out
assert member_rows == 6 and history >= 6, out
assert all(g.active_student_count == 1 for g in groups), out

frappe.db.commit()
print("SMOKE " + json.dumps(out, sort_keys=True))
PY
(cd "$SG_BENCH" && "$SG_BENCH/env/bin/python" smoke_sg.py)

DB_NAME=$("$SG_BENCH/env/bin/python" -c "import json;print(json.load(open('$SG_BENCH/sites/$SITE/site_config.json'))['db_name'])")
echo "DONE bench=$SG_BENCH site=$SITE db=$DB_NAME"
echo "Cleanup (disposable): docker exec -u frappe base-erp-frappe-1 rm -rf $SG_BENCH; drop DB/user $DB_NAME in mariadb (see header pattern)."
