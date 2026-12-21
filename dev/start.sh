#!/usr/bin/env bash
set -euo pipefail

# Runs as root: prepare the bench mount and the one apt package an app declares,
# then drop to the bench user for everything else.
if [ "$(id -u)" = 0 ]; then
	chown frappe:frappe /home/frappe/benches
	if ! command -v rg >/dev/null; then
		# ask_alyf declares ripgrep in [deploy.dependencies.apt]; the bench image has no rg.
		apt-get update -qq && apt-get install -y -qq --no-install-recommends ripgrep
	fi
	if ! command -v pdftoppm >/dev/null; then
		# pdf_forms uses pdf2image for page previews; it needs Poppler at runtime.
		apt-get update -qq && apt-get install -y -qq --no-install-recommends poppler-utils
	fi
	if ! dpkg -s libmagic1 >/dev/null 2>&1; then
		# frappe_social uses python-magic for MIME detection; it needs libmagic at runtime.
		apt-get update -qq && apt-get install -y -qq --no-install-recommends libmagic1
	fi
	# A host reboot can start this container before the database and Redis are
	# listening; Compose health conditions only apply to `compose up`, not restarts.
	# Wait, and fail the container (so it is retried) instead of serving a broken site.
	wait_for() {
		for _ in $(seq 1 90); do
			if (exec 3<>/dev/tcp/$1/$2) 2>/dev/null; then
				return 0
			fi
			sleep 2
		done
		echo "Timed out waiting for $1:$2; restarting container." >&2
		return 1
	}
	wait_for mariadb 3306
	wait_for redis-cache 6379
	wait_for redis-queue 6379
	exec sudo -E -H -u frappe bash -lc 'exec bash /workspace/base-erp/dev/start.sh'
fi

# The Windows bind mount is owned by root inside the container.
git config --global --replace-all safe.directory /workspace/base-erp
git config --global --replace-all safe.directory /home/frappe/benches/frappe-bench

bench_dir=/home/frappe/benches/frappe-bench
if [ -f "$bench_dir/sites/base-erp.localhost/.foundation-ready" ]; then
	cd "$bench_dir"
	exec bench start
fi

echo 'Base ERP bootstrap pending: run dev/bootstrap.sh as the frappe user.'
exec sleep infinity
