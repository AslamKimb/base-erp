"""Generate the visitor-management compatibility patch with LF endings.

Includes every modified and new file under visitormanagement/ relative to the
pinned upstream commit, excluding untracked build/test scratch. Read-only for
the site; writes only dev/patches/visitor-management-v16.patch.
"""

import subprocess
from pathlib import Path

APP = Path(".local/bench/frappe-bench/apps/visitormanagement")
PATCH = Path("dev/patches/visitor-management-v16.patch")


def git(*args, capture=False):
	return subprocess.run(
		["git", "-C", str(APP), "-c", "core.autocrlf=false", "-c", "core.eol=lf", *args],
		check=True,
		capture_output=capture,
		text=False,
	)


# Mark all untracked files under visitormanagement/ intent-to-add so git diff
# includes them, without staging content.
untracked = git("ls-files", "--others", "--exclude-standard", "--", "visitormanagement", capture=True).stdout.decode().split()
if untracked:
	git("add", "-N", "--", *untracked)

diff = git(
	"diff", "--no-color", "--no-ext-diff", "--src-prefix=a/", "--dst-prefix=b/",
	"--", "visitormanagement", capture=True,
).stdout
PATCH.write_bytes(diff)
print("patch bytes", len(diff), "crlf", diff.count(b"\r\n"), "files", diff.count(b"\ndiff --git ") + (1 if diff.startswith(b"diff --git ") else 0))
