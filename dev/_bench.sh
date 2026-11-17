#!/usr/bin/env bash
# Temporary bench runner: elevate to the bench user, run a bench subcommand for the site.
set -euo pipefail
if [ "$(id -u)" = 0 ]; then
	exec sudo -E -H -u frappe bash -lc "exec bash $(printf %q "$0") $(printf '%q ' "$@")"
fi
cd /home/frappe/benches/frappe-bench
exec bench --site base-erp.localhost "$@"
