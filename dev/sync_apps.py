"""Fetch and select the exact app revisions in dev/versions.json."""

import hashlib
import json
import subprocess
import sys
from pathlib import Path

from prepare_sidebars import generated_paths

PROJECT = Path(__file__).resolve().parents[1]
BENCH = Path("/home/frappe/benches/frappe-bench")
LOCK = PROJECT / "dev" / "versions.json"

# Files that app tooling rewrites inside a vendored checkout. Anything else means a
# human edited an upstream app, which a pin change must not silently discard.
GENERATED = {
	"erpnext": {"banking/yarn.lock", "islands/yarn.lock"},
	"posawesome": {"yarn.lock"},
	"frappoint": {"booking_desk/yarn.lock"},
	"helpdesk": {"yarn.lock", "desk/yarn.lock"},
	"churchit": {"frontend/yarn.lock", "yarn.lock"},
	"education": {
		"yarn.lock",
		"frontend/yarn.lock",
		"education/public/frontend/index.html",
		"education/public/node_modules",
	},
	"nl_school": {"yarn.lock"},
	"healthcare": {"yarn.lock", "healthcare/public/frontend/", "healthcare/public/node_modules"},
	"poultry": {
		"poultry/desktop_icon/flock_operations.json",
		"poultry/desktop_icon/hatchery.json",
		"poultry/desktop_icon/management.json",
		"poultry/desktop_icon/poultry.json",
		"poultry/desktop_icon/poultry_analytics.json",
		"poultry/desktop_icon/poultry_health.json",
		"poultry/desktop_icon/poultry_setup.json",
	},
	"hrms": {
		"hrms/hr/page/organizational_chart/components/ChartCanvas.vue",
		"hrms/hr/page/organizational_chart/components/DirectoryView.vue",
		"hrms/hr/page/organizational_chart/components/EmployeeCard.vue",
		"hrms/hr/page/organizational_chart/components/EmployeePopover.vue",
		"hrms/hr/page/organizational_chart/components/TeamToggle.vue",
		"hrms/hr/page/organizational_chart/components/TreeNode.vue",
		"hrms/hr/page/employee_profile/components/CardEditor.vue",
		"hrms/hr/page/employee_profile/components/DocumentsSection.vue",
		"hrms/hr/page/employee_profile/components/SectionDialog.vue",
		"hrms/hr/page/employee_profile/employee_profile.island.js",
		"hrms/hr/page/employee_profile/employee_profile.vue",
	},
	"builder": {"frontend/yarn.lock", "builder/public/frontend/", "builder/www/_builder.html"},
	"kamra": {"kamra/public/frontend/"},
	"raven": {"yarn.lock", "raven/public/raven/", "raven/www/raven.html"},
	"insights": {"frontend/yarn.lock", "insights/public/frontend/", "insights/public/dist/", "insights/www/_insights.html"},
	"commera": {
		"yarn.lock",
		"dashboard/yarn.lock",
		"commera/builder_plugin/yarn.lock",
		"commera/public/commera/",
		"commera/public/builder_plugins/",
		"commera/public/plugin-host/",
		"commera/public/css/tailwind.css",
		"commera/www/commera.html",
	},
	"frappe_npo": {"frappe_npo/public/node_modules"},
	# Bench's app detector needs modules.txt/patches.txt two levels deep; this
	# repo nests them deeper, so they are symlinked (untracked by design).
	"auto_service_management": {
		"auto_service_management/modules.txt",
		"auto_service_management/patches.txt",
		"auto_service_management/__init__.py",
		"auto_service_management/public",
		"auto_service_management.egg-info/",
		"auto_service_management/auto_service_management/desktop_icon/",
		"auto_service_management/auto_service_management/public/dist/",
	},
	# URY ships no lockfiles; its SPA builds write these inside the checkout.
	"ury": {
		"yarn.lock",
		"urypos/yarn.lock",
		"mosaic/yarn.lock",
		"ury/www/ury.html",
		"ury/www/pos.html",
		"ury/www/urypos.html",
		"ury/www/mosaic.html",
		"ury/www/order.html",
		"ury/www/serve.html",
		"ury/public/ury/",
		"ury/public/pos/",
		"ury/public/urypos/",
		"ury/public/mosaic/",
		"ury/public/order/",
		"ury/public/serve/",
	},
	# The Vite SPA build in frontend/ may write its lockfile.
	"xpos": {"frontend/yarn.lock"},
}

# bench's root `yarn install` writes a lockfile even when upstream does not
# track one; it is tool output, never source.
TOOL_WRITTEN = {"yarn.lock"}


def run(*args: str, cwd: Path | None = None, capture: bool = False) -> str:
	result = subprocess.run(args, cwd=cwd, check=True, text=True, capture_output=capture)
	return result.stdout.strip() if capture else ""


def dirty_paths(app: Path) -> set[str]:
	result = subprocess.run(
		# Executable bits are not source: the Windows bind mount drops them, so a
		# checkout can look dirty while its content matches the pin exactly.
		["git", "-c", "core.fileMode=false", "-C", str(app), "status", "--porcelain", "--untracked-files=all"],
		check=True,
		text=True,
		capture_output=True,
	)
	return {
		path for line in result.stdout.splitlines() if line
		if (path := line[3:]) and "__pycache__/" not in path and not path.endswith(".pyc")
	}


def patch_applied(app: Path, patch: Path) -> bool:
	# --ignore-whitespace: bind-mounted checkouts may hold CRLF while the
	# pinned patch is LF; content is still the patch's.
	if not any(
		line.startswith("+") and not line.startswith("+++")
		for line in patch.read_text(encoding="utf-8", errors="replace").splitlines()
	):
		# A deletion-only patch always "reverses": re-inserting its lines parses
		# even while they are still present. Only the forward check(the lines
		# exist) tells the two states apart.
		forward = subprocess.run(
			["git", "-C", str(app), "apply", "--check", "--ignore-whitespace", str(patch)],
			text=True,
			capture_output=True,
		)
		return forward.returncode != 0
	reverse = subprocess.run(
		["git", "-C", str(app), "apply", "--reverse", "--check", "--ignore-whitespace", str(patch)],
		text=True,
		capture_output=True,
	)
	return reverse.returncode == 0


def main() -> None:
	lock = json.loads(LOCK.read_text(encoding="utf-8"))
	for entry in lock["apps"]:
		name = entry["name"]
		app = BENCH / "apps" / name
		pinned_patches = [(entry["patch"], entry["patch_sha256"])] if entry.get("patch") else []
		pinned_patches.extend((overlay["path"], overlay["sha256"]) for overlay in entry.get("patch_overlays", []))
		patches = []
		for relative_path, expected_hash in pinned_patches:
			patch = PROJECT / relative_path
			if hashlib.sha256(patch.read_bytes()).hexdigest() != expected_hash:
				raise SystemExit(f"Compatibility patch changed: {relative_path}; review and update the source lock.")
			patches.append(patch)
		if not app.is_dir():
			if name == "frappe":
				raise SystemExit("Bench init did not create the Frappe source.")
			# bench get-app installs requirements before it registers the source.
			# Clone here so the Uganda patch can be applied before any dependency install.
			run(
				"git", "clone", "--depth", "1", "--no-tags", "--branch", entry["ref"],
				"--origin", "upstream", entry["repository"], str(app), cwd=BENCH / "apps",
			)
		if patches:
			for patch in reversed(patches):
				if patch_applied(app, patch):
					run("git", "-C", str(app), "apply", "--reverse", "--ignore-whitespace", str(patch))
			# Reversing a patch that added files can leave intent-to-add index
			# entries on this bind mount; drop them without touching the worktree.
			run("git", "-C", str(app), "reset", "--mixed", "HEAD")
		run("git", "-C", str(app), "fetch", "--depth=1", "--no-tags", entry["repository"], entry["commit"])
		fetched = run("git", "-C", str(app), "rev-parse", "FETCH_HEAD^{commit}", capture=True)
		if fetched != entry["commit"]:
			raise SystemExit(
				f"{name} ref {entry['ref']} resolves to {fetched}, expected {entry['commit']}. "
				"Upstream moved: review the new commit, then update dev/versions.json."
			)
		changed_paths = dirty_paths(app)
		navigation_exports = generated_paths(name)
		allowed = GENERATED.get(name, set()) | navigation_exports | TOOL_WRITTEN
		unexpected = {
			path for path in changed_paths
			if path not in allowed and not any(path.startswith(p) for p in allowed if p.endswith("/"))
		}
		if unexpected:
			# A patch left in place (its reverse-check can miss under CRLF
			# bind mounts) owns these files; the sync reapplies it after
			# checkout, so discarding only patch-owned leftovers is safe.
			patched_files = set()
			for patch in patches:
				for line in patch.read_text(encoding="utf-8", errors="replace").splitlines():
					if line.startswith("+++ b/"):
						patched_files.add(line[6:])
			content_changed = set(
				run("git", "-C", str(app), "diff", "--name-only", "--", *sorted(unexpected), capture=True).splitlines()
			)
			discardable = (unexpected & patched_files) | (unexpected - content_changed)
			if discardable:
				# Tolerant: a nested repo inside a build-output dir refuses checkout.
				subprocess.run(["git", "-C", str(app), "checkout", "--", *sorted(discardable)], check=False)
				changed_paths = dirty_paths(app)
				unexpected = {
					path for path in changed_paths
					if path not in allowed and not any(path.startswith(p) for p in allowed if p.endswith("/"))
				}
		if unexpected:
			raise SystemExit(f"Refusing to replace locally changed {name} source: {sorted(unexpected)}")
		actual = run("git", "-C", str(app), "rev-parse", "HEAD", capture=True)
		if actual != entry["commit"]:
			if exports := changed_paths & navigation_exports:
				raise SystemExit(f"Review generated {name} navigation before changing its pin: {sorted(exports)}")
			# Only allowlisted generated files may be present here; unexpected edits already failed above.
			# Force: build outputs are regenerated and must not block the pin checkout.
			run("git", "-C", str(app), "checkout", "--detach", "--force", entry["commit"])
		actual = run("git", "-C", str(app), "rev-parse", "HEAD", capture=True)
		if actual != entry["commit"]:
			raise SystemExit(f"{name} resolved to {actual}, expected {entry['commit']}.")
		for patch in patches:
			if not patch_applied(app, patch):
				run("git", "-C", str(app), "apply", "--check", "--ignore-whitespace", str(patch))
				run("git", "-C", str(app), "apply", "--ignore-whitespace", str(patch))
	# Register only after the locked sources and compatibility patch are in place.
	# BenchApps.sync updates apps.txt/state without invoking the app installer.
	sys.path.insert(0, str(Path.home() / ".bench"))
	from bench.bench import Bench

	Bench(str(BENCH)).apps.sync()
	registered = set((BENCH / "sites" / "apps.txt").read_text(encoding="utf-8").splitlines())
	missing = {entry["name"] for entry in lock["apps"]} - registered
	if missing:
		raise SystemExit(f"Bench source registry is missing locked apps: {sorted(missing)}")
	print("Selected locked upstream commits, applied compatibility patches, and registered Bench sources.")


if __name__ == "__main__":
	main()
