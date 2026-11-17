#!/usr/bin/env bash
# Prove the approvals setup patch is idempotent on an already-migrated site.
set -euo pipefail
cd /home/frappe/benches/frappe-bench

count_rows() {
	sudo -E -H -u frappe bash -lc "cd /home/frappe/benches/frappe-bench && bench --site base-erp.localhost execute frappe.db.count --args \"['$1']\"" | tail -1
}

run_patch() {
	sudo -E -H -u frappe bash -lc "cd /home/frappe/benches/frappe-bench && bench --site base-erp.localhost execute erpnext.patches.v16_0.setup_document_approvals.execute" | tail -1
}

echo "before logs=$(count_rows 'Approval Log') rules=$(count_rows 'Approval DocType Rule')"
run_patch
run_patch
echo "after logs=$(count_rows 'Approval Log') rules=$(count_rows 'Approval DocType Rule')"
