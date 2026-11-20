#!/usr/bin/env python3
"""Deterministically rebuild and verify the ERPNext approvals v16 patch for the new upstream head.

Read-only with respect to the checkout/site/DB. All scratch state lives under TEMP_ROOT.
No commits, pushes, migrations or live bench changes are performed.

Usage:
    python dev/_rebase_erpnext_patch.py
"""

from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
from difflib import SequenceMatcher
from pathlib import Path

APP = Path(r"D:\Base ERP\.local\bench\frappe-bench\apps\erpnext")
OLD_PIN = "8e10a348daaa93853de8c36dc55ec789a440c219"
NEW_HEAD = "886ab6ae187244e7f1b852393384ab6019d56264"
OLD_PATCH = Path(r"D:\Base ERP\dev\patches\erpnext-approvals-v16.patch")
REBASED_PATCH = Path(r"D:\Base ERP\dev\patches\erpnext-approvals-v16-rebased.patch")
OLD_PATCH_SHA = "8ac143485ed475534ef3957a1ab40dcd3972dbb946caaf3dabffeef1811e5c9c"
TEMP_ROOT = Path(r"C:\Users\user\AppData\Local\Temp\opencode")

CONTEXT_FILES = [
    "erpnext/hooks.py",
    "erpnext/modules.txt",
    "erpnext/patches.txt",
    "erpnext/public/js/erpnext.bundle.js",
]
EXPECTED_FILE_COUNT = 51  # 47 new files + 4 context files


# --------------------------------------------------------------------------- helpers
def run(cmd, cwd=None, input_bytes=None) -> subprocess.CompletedProcess:
    return subprocess.run(
        [str(c) for c in cmd],
        cwd=str(cwd) if cwd else None,
        input=input_bytes,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )


def ok(cond: bool, label: str, detail: str = "") -> bool:
    print(f"[{'PASS' if cond else 'FAIL'}] {label}" + (f" -- {detail}" if detail else ""))
    return cond


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def normalize_lf(root: Path) -> int:
    """Force LF: git archive/checkout on this host emits CRLF; patches are LF."""
    n = 0
    for dirpath, _dirnames, filenames in os.walk(root):
        for name in filenames:
            p = Path(dirpath) / name
            data = p.read_bytes()
            if b"\r\n" in data:
                p.write_bytes(data.replace(b"\r\n", b"\n"))
                n += 1
    return n


def materialize(commit: str, dest: Path) -> Path:
    """Extract exact blobs of a commit into a plain directory, normalized to LF."""
    force_rmtree(dest)
    dest.mkdir(parents=True, exist_ok=True)
    archive = run(["git", "-C", APP, "archive", commit])
    if archive.returncode != 0:
        raise RuntimeError(f"git archive failed: {archive.stderr.decode(errors='replace')}")
    extract = run(["tar", "-x", "-C", dest], input_bytes=archive.stdout)
    if extract.returncode != 0:
        raise RuntimeError(f"tar extract failed: {extract.stderr.decode(errors='replace')}")
    normalize_lf(dest)
    return dest


def make_worktree(commit: str, name: str) -> Path:
    """Create a scratch git worktree at commit; used to prove git-apply behaviour."""
    dest = TEMP_ROOT / name
    force_rmtree(dest)
    res = run(["git", "-C", APP, "worktree", "add", "--detach", dest, commit])
    if res.returncode != 0:
        raise RuntimeError(f"worktree add failed: {res.stderr.decode(errors='replace')}")
    normalize_lf(dest)
    return dest


def force_rmtree(path: Path) -> None:
    if not path.exists():
        return
    # git object files are read-only on Windows; clear attributes before removal
    run(["attrib", "-R", "-H", "-S", "/S", "/D", str(path)])
    for dirpath, dirnames, filenames in os.walk(path):
        for name in filenames + dirnames:
            try:
                os.chmod(os.path.join(dirpath, name), 0o777)
            except OSError:
                pass
    shutil.rmtree(path, ignore_errors=True)
    if path.exists():
        raise RuntimeError(f"could not remove scratch dir: {path}")


def copy_tree(src: Path, dst: Path) -> None:
    force_rmtree(dst)
    shutil.copytree(src, dst)


def git_apply(target: Path, patch: Path, reverse: bool = False, check: bool = False) -> subprocess.CompletedProcess:
    cmd = ["git", "-C", target, "apply"]
    if reverse:
        cmd.append("-R")
    if check:
        cmd.append("--check")
    cmd += ["--unsafe-paths", str(patch)]
    return run(cmd)


def parse_patch(path: Path):
    """Return (all_files, new_files) in patch order; new files have '--- /dev/null'."""
    all_files, new_files = [], []
    current = None
    is_new = False
    for line in path.read_bytes().split(b"\n"):
        if line.startswith(b"diff --git "):
            if current is not None:
                all_files.append(current)
                if is_new:
                    new_files.append(current)
            current = line.decode(errors="replace").split(" b/", 1)[1]
            is_new = False
        elif line == b"--- /dev/null":
            is_new = True
    if current is not None:
        all_files.append(current)
        if is_new:
            new_files.append(current)
    return all_files, new_files


def added_lines(path: Path, base_file: Path, patched_file: Path) -> list[str]:
    """Lines introduced into one context file by the patch (diff vs its base)."""
    before = base_file.read_text(encoding="utf-8").splitlines()
    after = patched_file.read_text(encoding="utf-8").splitlines()
    matcher = SequenceMatcher(None, before, after, autojunk=False)
    return [after[i2] for tag, _i1, _i2, j1, j2 in matcher.get_opcodes()
            if tag in ("insert", "replace") for i2 in range(j1, j2)]


# --------------------------------------------------------------------------- main
def main() -> int:
    TEMP_ROOT.mkdir(parents=True, exist_ok=True)
    results: list[bool] = []
    scratch: list[Path] = []
    worktrees: list[Path] = []

    try:
        # 0. preconditions
        head = run(["git", "-C", APP, "rev-parse", "HEAD"]).stdout.decode().strip()
        results.append(ok(OLD_PATCH.exists(), "old patch exists"))
        results.append(ok(sha256_file(OLD_PATCH) == OLD_PATCH_SHA,
                          "old patch sha256 matches", OLD_PATCH_SHA[:12]))
        results.append(ok(head == OLD_PIN, "app repo at old pin", head[:12]))
        if not all(results):
            return 1

        all_files, new_files = parse_patch(OLD_PATCH)
        results.append(ok(len(all_files) == EXPECTED_FILE_COUNT,
                          "old patch file count", f"{len(all_files)} (new={len(new_files)})"))
        results.append(ok(set(CONTEXT_FILES).issubset(all_files), "4 context files present in patch"))

        # 1. materialize both trees (plain dirs, LF) and apply old patch to old pin
        old_base = materialize(OLD_PIN, TEMP_ROOT / "_rb_old_base")
        new_base = materialize(NEW_HEAD, TEMP_ROOT / "_rb_new_base")
        scratch += [old_base, new_base]

        old_patched_path = TEMP_ROOT / "_rb_old_patched"
        copy_tree(old_base, old_patched_path)
        scratch.append(old_patched_path)
        res = git_apply(old_patched_path, OLD_PATCH)
        normalize_lf(old_patched_path)
        results.append(ok(res.returncode == 0, "old patch applies at OLD pin",
                          res.stderr.decode(errors="replace").strip()[:200]))

        # 2. build rebased patch from NEW head
        repo = TEMP_ROOT / "_rb_repo"
        copy_tree(new_base, repo)
        scratch.append(repo)
        for cmd in (
            ["git", "-C", repo, "init", "-q"],
            ["git", "-C", repo, "config", "core.autocrlf", "false"],
            # tar on Windows drops Unix exec bits; ignore mode-only diffs
            ["git", "-C", repo, "config", "core.filemode", "false"],
            ["git", "-C", repo, "config", "user.email", "rebase@localhost"],
            ["git", "-C", repo, "config", "user.name", "rebase"],
            ["git", "-C", repo, "add", "-A"],
            ["git", "-C", repo, "commit", "-qm", "base"],
        ):
            r = run(cmd)
            if r.returncode != 0:
                raise RuntimeError(f"setup failed: {cmd} -> {r.stderr.decode(errors='replace')}")

        # apply old patch in a plain dir (CRLF/LF independent), then copy result into repo
        plain_new = TEMP_ROOT / "_rb_plain_new"
        copy_tree(new_base, plain_new)
        scratch.append(plain_new)
        res = git_apply(plain_new, OLD_PATCH)
        results.append(ok(res.returncode == 0, "old patch applies at NEW head (plain dir)",
                          res.stderr.decode(errors="replace").strip()[:200]))
        normalize_lf(plain_new)  # git apply uses global core.autocrlf=true when writing
        for rel in all_files:
            src = plain_new / rel
            dst = repo / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)

        # stage everything so new (untracked) files appear in the diff too
        staged = run(["git", "-C", repo, "add", "-A"])
        if staged.returncode != 0:
            raise RuntimeError(f"git add failed: {staged.stderr.decode(errors='replace')}")
        diff = run(["git", "-C", repo, "diff", "--cached", "--binary"])
        if diff.returncode != 0:
            raise RuntimeError(f"git diff failed: {diff.stderr.decode(errors='replace')}")
        rebased_bytes = diff.stdout.replace(b"\r\n", b"\n")
        REBASED_PATCH.write_bytes(rebased_bytes)
        results.append(ok(True, "rebased patch written", str(REBASED_PATCH)))

        # 3. rebased patch checks
        r_all, r_new = parse_patch(REBASED_PATCH)
        results.append(ok(len(r_all) == EXPECTED_FILE_COUNT, "rebased patch file count",
                          f"{len(r_all)} (new={len(r_new)})"))
        results.append(ok(set(r_all) == set(all_files), "rebased patch path set identical"))
        results.append(ok(set(r_new) == set(new_files), "rebased new-file set identical"))
        results.append(ok(b"\r" not in rebased_bytes, "rebased patch is LF-only"))
        results.append(ok(b"old mode" not in rebased_bytes and b"new mode" not in rebased_bytes,
                          "rebased patch has no mode-only entries"))

        check_dir = TEMP_ROOT / "_rb_check"
        copy_tree(new_base, check_dir)
        scratch.append(check_dir)
        res = git_apply(check_dir, REBASED_PATCH, check=True)
        results.append(ok(res.returncode == 0, "rebased patch: git apply --check at NEW head",
                          res.stderr.decode(errors="replace").strip()[:200]))

        res = git_apply(check_dir, REBASED_PATCH)
        results.append(ok(res.returncode == 0, "rebased patch applies at NEW head",
                          res.stderr.decode(errors="replace").strip()[:200]))
        results.append(ok(all((check_dir / f).exists() for f in r_new),
                          "all 47 new files materialized"))

        # reverse apply -> pristine NEW head
        res = git_apply(check_dir, REBASED_PATCH, reverse=True)
        results.append(ok(res.returncode == 0, "rebased patch reverse-applies",
                          res.stderr.decode(errors="replace").strip()[:200]))
        # git apply honours global core.autocrlf=true when writing results; normalize
        # before comparing against the LF-normalized pristine tree.
        normalize_lf(check_dir)
        reverse_ok = True
        for rel in all_files:
            a = check_dir / rel
            b = new_base / rel
            if a.exists() != b.exists() or (a.exists() and a.read_bytes() != b.read_bytes()):
                reverse_ok = False
                print(f"    reverse mismatch: {rel}")
        results.append(ok(reverse_ok, "reverse apply restores exact NEW head bytes"))

        # re-apply forward for the byte comparison
        git_apply(check_dir, REBASED_PATCH)
        normalize_lf(check_dir)

        # 4. byte-for-byte comparison of the 47 new files
        new_file_ok = True
        for rel in new_files:
            a, b = old_patched_path / rel, check_dir / rel
            if not (a.exists() and b.exists()) or a.read_bytes() != b.read_bytes():
                new_file_ok = False
                print(f"    byte mismatch: {rel}")
        results.append(ok(new_file_ok, f"all {len(new_files)} new files byte-identical OLD vs NEW"))

        # 5. semantic comparison of the 4 context files: identical added lines
        # use freshly applied copies
        cmp_new = TEMP_ROOT / "_rb_cmp_new"
        copy_tree(new_base, cmp_new)
        scratch.append(cmp_new)
        git_apply(cmp_new, REBASED_PATCH)
        semantic_ok = True
        for rel in CONTEXT_FILES:
            old_added = added_lines(OLD_PATCH, old_base / rel, old_patched_path / rel)
            new_added = added_lines(REBASED_PATCH, new_base / rel, cmp_new / rel)
            if old_added != new_added:
                semantic_ok = False
                print(f"    added-line mismatch in {rel}")
                print(f"      old: {old_added}")
                print(f"      new: {new_added}")
        results.append(ok(semantic_ok, "4 context files: identical added lines"))

        # 6. scratch worktrees (task requires worktree-based apply/compare path)
        wt_old = make_worktree(OLD_PIN, "_rb_wt_old")
        wt_new = make_worktree(NEW_HEAD, "_rb_wt_new")
        worktrees += [wt_old, wt_new]
        res = git_apply(wt_old, OLD_PATCH)
        results.append(ok(res.returncode == 0, "worktree@OLD pin applies old patch"))
        res = git_apply(wt_new, REBASED_PATCH)
        results.append(ok(res.returncode == 0, "worktree@NEW head applies rebased patch"))
        wt_new_files_ok = all(
            (wt_old / rel).read_bytes() == (wt_new / rel).read_bytes() for rel in new_files
        )
        results.append(ok(wt_new_files_ok, "worktree comparison: 47 new files byte-identical"))

        # 7. final artifact facts
        print(f"\nrebased sha256 = {sha256_file(REBASED_PATCH)}")
        print(f"rebased bytes  = {REBASED_PATCH.stat().st_size}")
        print(f"files          = {len(r_all)} (new={len(r_new)}, context={len(CONTEXT_FILES)})")

        passed = sum(results)
        total = len(results)
        verdict = "PASS" if passed == total else "FAIL"
        print(f"\nSUMMARY: {verdict}  ({passed}/{total} checks passed)")
        return 0 if verdict == "PASS" else 1

    finally:
        for wt in worktrees:
            run(["git", "-C", APP, "worktree", "remove", "--force", wt])
        for d in scratch:
            force_rmtree(d)


if __name__ == "__main__":
    sys.exit(main())
