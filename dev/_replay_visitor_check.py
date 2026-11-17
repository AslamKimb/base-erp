"""Fresh-worktree replay proof for the visitor-management patch.

Applies dev/patches/visitor-management-v16.patch to a pristine worktree at the
pinned upstream commit and byte-compares every patched file against the live
checkout. Read-only for the live tree.
"""

import hashlib
import re
import subprocess
import sys
import tempfile
from pathlib import Path

APP = Path(".local/bench/frappe-bench/apps/visitormanagement")
PATCH = Path("dev/patches/visitor-management-v16.patch")
PIN = "ce8f7479789c97609f819b9b502bc8eb117bb46d"


def git(app, *args):
	return subprocess.run(
		["git", "-C", str(app), "-c", "core.autocrlf=false", "-c", "core.eol=lf", *args],
		check=True, capture_output=True, text=False,
	)


patch = PATCH.read_bytes()
names = re.findall(rb"^diff --git a/(\S+) b/", patch, re.M)
print("patch files", len(names), "sha256", hashlib.sha256(patch).hexdigest())

with tempfile.TemporaryDirectory(prefix="vreplay-") as tmp:
	wt = Path(tmp) / "wt"
	git(APP, "worktree", "add", "--detach", str(wt), PIN)
	try:
		git(wt, "apply", "--check", str(PATCH.resolve()))
		git(wt, "apply", str(PATCH.resolve()))
		git(wt, "apply", "--reverse", "--check", str(PATCH.resolve()))
		print("apply clean, reverse-check clean")
		bad = []
		for name in names:
			rel = name.decode()
			live = (APP / rel).read_bytes()
			replayed = (wt / rel).read_bytes()
			if live != replayed:
				bad.append(rel)
		print("byte-identical", len(names) - len(bad), "/", len(names))
		if bad:
			print("MISMATCH:", *bad, sep="\n")
			sys.exit(1)
	finally:
		subprocess.run(["git", "-C", str(APP), "worktree", "remove", "--force", str(wt)], check=True, capture_output=True)
print("REPLAY OK")
