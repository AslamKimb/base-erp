"""Generate the QMS compatibility patch with LF endings.

Includes every modified and intent-to-add file under qms/ relative to the pinned
upstream commit, plus the one real root-level content change (pyproject.toml).
Mode-only noise from the working tree is excluded by the narrow pathspec.
Read-only for the site; writes only dev/patches/qms-v16.patch.
"""

import json
import subprocess
from pathlib import Path

APP = Path(".local/bench/frappe-bench/apps/qms")
PATCH = Path("dev/patches/qms-v16.patch")
VERSIONS = Path("dev/versions.json")
PATHS = ("qms", "pyproject.toml")


def git(*args, capture=False):
	return subprocess.run(
		["git", "-C", str(APP), "-c", "core.autocrlf=false", "-c", "core.eol=lf", *args],
		check=True,
		capture_output=capture,
		text=False,
	)


PIN = next(
	app["commit"] for app in json.loads(VERSIONS.read_text(encoding="utf-8"))["apps"]
	if app["name"] == "qms"
)
head = git("rev-parse", "HEAD", capture=True).stdout.decode().strip()
assert head == PIN, f"qms HEAD {head} != pinned {PIN}"

# Mark all untracked files under qms/ intent-to-add so git diff includes them,
# without staging content.
untracked = git("ls-files", "--others", "--exclude-standard", "--", "qms", capture=True).stdout.decode().split()
if untracked:
	git("add", "-N", "--", *untracked)

diff = git(
	"diff", "--no-color", "--no-ext-diff", "--src-prefix=a/", "--dst-prefix=b/",
	"--", *PATHS, capture=True,
).stdout
# Normalize line endings before writing/hashing: Git may check this file out as
# LF while the bench source still carries CRLF, which would break the hash lock.
diff = diff.replace(b"\r\n", b"\n")
PATCH.write_bytes(diff)
print("patch bytes", len(diff), "crlf", diff.count(b"\r\n"), "files", diff.count(b"\ndiff --git ") + (1 if diff.startswith(b"diff --git ") else 0))
