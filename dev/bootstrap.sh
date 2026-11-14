#!/usr/bin/env bash
set -euo pipefail

site=base-erp.localhost
bench_dir=/home/frappe/benches/frappe-bench
project=/workspace/base-erp
# Every uv install bench runs (including app requirements) honours this file.
# It exists because frappe's google-auth pin and ask_alyf's google-genai floor
# are otherwise unsatisfiable together; see dev/constraints.txt.
export UV_CONSTRAINT="$project/dev/constraints.txt"
git config --global --replace-all safe.directory "$project"
git config --global --replace-all safe.directory "$bench_dir"
: "${MARIADB_ROOT_PASSWORD:?Missing database credential}"
: "${ERP_ADMIN_PASSWORD:?Missing Administrator credential}"

if [ ! -d "$bench_dir/apps/frappe" ]; then
	if [ -e "$bench_dir" ]; then
		echo 'Incomplete bench found. Inspect retained state before continuing.' >&2
		exit 1
	fi
	bench init --python python3.14 --frappe-branch version-16 \
		--skip-redis-config-generation --skip-assets "$bench_dir"
fi
cd "$bench_dir"
for required in env/bin/python Procfile sites/apps.txt; do
	if [ ! -e "$required" ]; then
		echo "Incomplete bench: missing $required. Inspect retained state before continuing." >&2
		exit 1
	fi
done
bench set-config -g db_host mariadb
bench set-config -g redis_cache redis://redis-cache:6379
bench set-config -g redis_queue redis://redis-queue:6379
bench set-config -g redis_socketio redis://redis-queue:6379
# Host port 9000 belongs to the Educa stack; serve socketio on 9001 here. The same
# value is what frappe.boot hands the browser, so both sides agree.
bench set-config -g socketio_port 9001
sed -i '/^redis_/d' Procfile
# The Python reloader imports the whole app twice and watches the Windows bind
# mount; both cost minutes at boot.
sed -i -E 's|^web: .*|web: bench serve --noreload --port 8000|' Procfile
# `bench watch` rebuilds assets on every file touch and competes with the web
# import for the same slow bind mount; assets are built once by `bench build`.
sed -i '/^watch: /d' Procfile

python3 "$project/dev/sync_apps.py"

# erpnext -> hrms -> visitormanagement order is required by their hooks.py.
for app in frappe erpnext hrms uganda_compliance visitormanagement ask_alyf; do
	bench setup requirements "$app"
done
env/bin/python -m pip check

if [ ! -f "sites/$site/site_config.json" ]; then
	if [ -e "sites/$site" ]; then
		echo 'Incomplete site found. Inspect retained state; do not force recreation.' >&2
		exit 1
	fi
	bench new-site "$site" --db-root-password "$MARIADB_ROOT_PASSWORD" \
		--admin-password "$ERP_ADMIN_PASSWORD" --mariadb-user-host-login-scope='%'
fi

read_site_apps() {
	bench --site "$site" list-apps --format json | python3 -c \
		'import json,sys; apps=json.load(sys.stdin)["'"$site"'"]; assert isinstance(apps,list); print("\n".join(apps))'
}
installed_apps=$(read_site_apps)
for app in erpnext hrms uganda_compliance visitormanagement ask_alyf; do
	if ! grep -Fxq "$app" <<< "$installed_apps"; then
		# Only missing apps reach this path; force makes a partial failed install replayable.
		bench --site "$site" install-app --force "$app"
		installed_apps=$(read_site_apps)
	fi
done

bench --site "$site" set-config developer_mode 1
bench --site "$site" enable-scheduler
bench use "$site"
bench build
bench --site "$site" migrate
bench --site "$site" clear-cache
touch "sites/$site/.foundation-ready"
echo 'Bootstrap complete. Run: docker compose restart frappe'
