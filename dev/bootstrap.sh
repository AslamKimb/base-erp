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
# Realtime auth fetches the web server from inside the container; the public
# hostname does not resolve there, so point it at container loopback.
bench set-config -g webserver_host 127.0.0.1
# Register the dedicated AI queue so `bench worker --queue ai` and enqueue(queue="ai") validate.
bench set-config -g -p workers '{"ai": {"timeout": 1500}}'
sed -i '/^redis_/d' Procfile
# The Python reloader imports the whole app twice and watches the Windows bind
# mount; both cost minutes at boot.
sed -i -E 's|^web: .*|web: bench serve --noreload --port 8000|' Procfile
# `bench watch` rebuilds assets on every file touch and competes with the web
# import for the same slow bind mount; assets are built once by `bench build`.
sed -i '/^watch: /d' Procfile
# One worker serves short, then default, then long: a backlogged default queue
# starves long jobs (AI turns, reports). Give long its own worker.
grep -q '^worker-long:' Procfile || echo 'worker-long: bench worker --queue long 1>> logs/worker-long.log 2>> logs/worker-long.error.log' >> Procfile
grep -q '^worker-ai:' Procfile || echo 'worker-ai: bench worker --queue ai 1>> logs/worker-ai.log 2>> logs/worker-ai.error.log' >> Procfile

python3 "$project/dev/sync_apps.py"

# qms imports gTTS while its Queue controller loads. gTTS 2.3.2 declares
# click<8.2, which no Frappe 16 bench can satisfy (frappe pins Click~=8.4.1) and
# which its library code never uses, so install it without dependency resolution;
# its only other requirement, requests, is already in the env.
uv pip install --quiet --no-deps gTTS==2.3.2 --python env/bin/python
# Cargo Management imports easypost when its Parcel controller loads.
uv pip install --quiet easypost==10.6.0 --python env/bin/python

# erpnext -> hrms -> visitormanagement order is required by their hooks.py.
for app in frappe erpnext hrms vuna_transport uganda_compliance visitormanagement ask_alyf qms nest_qms posawesome xpos expense_claudion payments telephony crm frappe_social utility_billing kamra helpdesk healthcare lending churchit poultry livestock_management agriculture forecourt education library_management frappe_npo nl_school frappoint vsd_fleet_ms cargo_management tailoring_management ury digital_jamath builder commera raven insights auto_service_management frappe_sign ampower_form_builder; do
	bench setup requirements "$app"
done
# pdf_forms pins pymupdf<2, but ask_alyf and pymupdf4llm 2.1 need PyMuPDF 2.x here.
# Install only pdf2image (pure Python); PyMuPDF 2.1 and Pillow are already present.
uv pip install --quiet pdf2image --python env/bin/python
# Apart from that one metadata conflict, the environment must be self-consistent.
pip_report=$(env/bin/python -m pip check 2>&1 || true)
unexplained=$(printf '%s\n' "$pip_report" \
	| grep -v '^gtts 2\.3\.2 has requirement click' \
	| grep -v '^No broken requirements found\.$' || true)
if [ -n "$unexplained" ]; then
	printf '%s\n' "$unexplained" >&2
	exit 1
fi

if [ ! -f "sites/$site/site_config.json" ]; then
	if [ -e "sites/$site" ]; then
		echo 'Incomplete site found. Inspect retained state; do not force recreation.' >&2
		exit 1
	fi
	bench new-site "$site" --db-root-password "$MARIADB_ROOT_PASSWORD" \
		--admin-password "$ERP_ADMIN_PASSWORD" --mariadb-user-host-login-scope='%'
fi

env/bin/python "$project/dev/prepare_sidebars.py" --site "$site"

read_site_apps() {
	bench --site "$site" list-apps --format json | python3 -c \
		'import json,sys; apps=json.load(sys.stdin)["'"$site"'"]; assert isinstance(apps,list); print("\n".join(apps))'
}
installed_apps=$(read_site_apps)
# CRM must be installed before Utility Billing: Utility Billing declares crm as
# a dependency and its hooks expect the CRM DocTypes to exist at install time.
for app in erpnext hrms vuna_transport uganda_compliance visitormanagement ask_alyf pdf_forms qms nest_qms posawesome xpos expense_claudion payments telephony crm frappe_social utility_billing kamra helpdesk healthcare lending churchit poultry livestock_management agriculture forecourt education library_management frappe_npo nl_school frappoint vsd_fleet_ms cargo_management tailoring_management ury digital_jamath builder commera raven insights auto_service_management frappe_sign ampower_form_builder; do
	if ! grep -Fxq "$app" <<< "$installed_apps"; then
		# Only missing apps reach this path; force makes a partial failed install replayable.
		bench --site "$site" install-app --force "$app"
		installed_apps=$(read_site_apps)
	fi
done

bench --site "$site" set-config developer_mode 1
bench --site "$site" enable-scheduler
bench use "$site"
# CRM's Vue frontend is not built by `bench build`; without it /crm 404s.
if [ -d apps/crm/frontend ]; then
	(cd apps/crm/frontend && yarn install --frozen-lockfile --ignore-scripts --non-interactive && yarn build)
fi
# URY's SPAs are not built by `bench build` either; without them its routes 404.
if [ -d apps/ury/frontend ]; then
	(
		cd apps/ury
		yarn install --non-interactive --ignore-scripts
		for d in frontend pos self-order serve; do (cd "$d" && yarn build); done
		(cd urypos && yarn install --non-interactive --ignore-scripts && yarn build)
		(cd mosaic && yarn install --non-interactive --ignore-scripts && yarn build)
	)
fi
# builder/raven/insights/commera SPAs need explicit builds too.
if [ -d apps/builder/frontend ]; then
	(git -C apps/builder submodule update --init --recursive
	 cd apps/builder && yarn install --non-interactive --ignore-scripts && (cd frontend && yarn build))
fi
if [ -d apps/raven/apps/web ]; then
	(cd apps/raven && yarn install --non-interactive --ignore-scripts && (cd apps/web && yarn build))
fi
if [ -d apps/insights/frontend ]; then
	(git -C apps/insights submodule update --init --recursive
	 cd apps/insights && yarn install --non-interactive --ignore-scripts && (cd frontend && yarn build && yarn build:islands))
fi
if [ -d apps/commera/dashboard ]; then
	(cd apps/commera && yarn install --non-interactive --ignore-scripts && yarn build)
fi
# XPOS's Vue SPA is not built by `bench build`; /xpos serves xpos/www/xpos.html
# with assets under xpos/public/xpos.
if [ -d apps/xpos/frontend ]; then
	(cd apps/xpos/frontend && yarn install --non-interactive --ignore-scripts && yarn build)
fi
bench build
bench --site "$site" migrate
# Deployment-owned app: namespaces every app's website pages (see dev/base_routes).
BENCH="$bench_dir" REPO="$project" SITE="$site" bash "$project/dev/install_base_routes.sh"
env/bin/python "$project/dev/fix_portal_pages.py"
env/bin/python "$project/dev/prepare_sidebars.py" --site "$site" --verify
bench --site "$site" clear-cache
touch "sites/$site/.foundation-ready"
echo 'Bootstrap complete. Run: docker compose restart frappe'
