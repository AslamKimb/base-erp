#!/usr/bin/env bash
# Install (or refresh) the deployment-owned `base_routes` app in the dev bench.
#
# Run inside the deployment container:
#   bash /workspace/base-erp/dev/install_base_routes.sh
#
# The bench CLI is not installed in this image, so the app is installed through
# frappe.installer directly. Idempotent: re-running syncs the source and skips
# the install when it is already on the site.

set -euo pipefail

BENCH="${BENCH:-/home/frappe/benches/frappe-bench}"
REPO="${REPO:-/workspace/base-erp}"
SITE="${SITE:-base-erp.localhost}"

APP_SRC="$REPO/dev/base_routes"
APP_DST="$BENCH/apps/base_routes"

if [ ! -d "$APP_SRC" ]; then
	echo "missing app source: $APP_SRC" >&2
	exit 1
fi

echo "==> syncing $APP_SRC -> $APP_DST"
rm -rf "$APP_DST"
cp -a "$APP_SRC" "$APP_DST"

echo "==> registering bench app inventory"
if ! grep -qxF base_routes "$BENCH/sites/apps.txt"; then
	# apps.txt is not guaranteed to end with a newline.
	[ -n "$(tail -c1 "$BENCH/sites/apps.txt")" ] && echo >> "$BENCH/sites/apps.txt"
	echo base_routes >> "$BENCH/sites/apps.txt"
fi

echo "==> making the app importable in the bench env"
PYVER="$(ls "$BENCH/env/lib" | head -1)"
echo "$APP_DST" > "$BENCH/env/lib/$PYVER/site-packages/base_routes.pth"

echo "==> installing on $SITE (if needed)"
cd "$BENCH"
env/bin/python - "$SITE" <<'PY'
import sys

import frappe

site = sys.argv[1]
frappe.init(site=site, sites_path="sites")
frappe.connect()
frappe.set_user("Administrator")

if "base_routes" in frappe.get_installed_apps():
	print("base_routes already installed")
else:
	from frappe.installer import install_app

	install_app("base_routes", verbose=True)
	frappe.db.commit()
	print("installed base_routes")
PY

echo "==> done. Restart the container so the running workers load the new hooks."
