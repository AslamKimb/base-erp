"""Generate the approvals compatibility patch with LF endings.

Only approvals files and the four integration points are included; unrelated
mode-only changes in the vendored checkout stay out.
"""

import subprocess
from pathlib import Path

APP = Path(".local/bench/frappe-bench/apps/erpnext")
PATCH = Path("dev/patches/erpnext-approvals-v16.patch")

TRACKED = [
	"erpnext/hooks.py",
	"erpnext/modules.txt",
	"erpnext/patches.txt",
	"erpnext/public/js/erpnext.bundle.js",
]
NEW = [
	"erpnext/approvals",
	"erpnext/patches/v16_0/setup_document_approvals.py",
	"erpnext/patches/v16_0/migrate_approval_rule_rosters.py",
	"erpnext/patches/v16_0/update_approval_candidate_indexes.py",
	"erpnext/public/js/approvals/form.js",
]


def git(*args, capture=False):
	return subprocess.run(
		["git", "-C", str(APP), *args],
		check=True,
		capture_output=capture,
		text=False,
	)


git("add", "-N", "--", *NEW)
diff = git(
	"diff",
	"--no-color",
	"--no-ext-diff",
	"--src-prefix=a/",
	"--dst-prefix=b/",
	"--",
	*TRACKED,
	*NEW,
	capture=True,
).stdout
PATCH.write_bytes(diff)
print("patch bytes", len(diff), "crlf", diff.count(b"\r\n"), "files", diff.count(b"\ndiff --git "))
