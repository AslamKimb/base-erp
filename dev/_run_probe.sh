#!/usr/bin/env bash
# Temporary runtime probe: run one Python file inside the bench process.
set -euo pipefail
: "${APPROVALS_TEST_SITE:?Set APPROVALS_TEST_SITE to base-erp.localhost}"
if [[ "$APPROVALS_TEST_SITE" != "base-erp.localhost" ]]; then
	echo "Refusing unexpected site" >&2
	exit 1
fi
if [ "$(id -u)" = 0 ]; then
	exec sudo -E -H -u frappe bash -lc "exec bash $(printf %q "$0") $(printf %q "$1")"
fi
cd /home/frappe/benches/frappe-bench
exec bench --site "$APPROVALS_TEST_SITE" execute "(__import__('runpy').run_path('$1'), None)[1]"
