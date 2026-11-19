"""READ-ONLY preflight for the Department-first QMS cutover.

Run from the bench root with bench Python, e.g.::

    bench --site base-erp.localhost python dev/qms_department_first_preflight.py

The site may be given as the first argument or via ``FRAPPE_SITE``; otherwise
``sites/common_site_config.json``'s ``default_site`` is used. This script only
reads the database: it never inserts, updates or deletes anything. It prints a
concise report and exits nonzero when Service values conflict per department.
"""

import json
import os
import sys
from pathlib import Path

import frappe

_TERMINAL_STATUSES = ("Completed", "Canceled")


def _columns(doctype):
	"""Columns present in a table; new fields may not exist before model sync."""
	return set(frappe.db.get_table_columns(doctype) or [])


def _default_site():
	config = Path("sites/common_site_config.json")
	if config.exists():
		return json.loads(config.read_text(encoding="utf-8")).get("default_site")
	return None


def _connect():
	if not getattr(frappe.local, "site", None):
		site = (
			sys.argv[1]
			if len(sys.argv) > 1
			else os.environ.get("FRAPPE_SITE") or _default_site()
		)
		if not site:
			raise SystemExit("No site given: pass a site name or set FRAPPE_SITE")
		frappe.init(site=site)
	if not getattr(frappe.local, "db", None):
		frappe.connect()


def main():
	_connect()
	from qms.patches.v16.department_first_migration import (
		_FIELDS,
		_is_explicit,
		resolve_service_values,
	)

	# 1. Service counts by legacy department (same enabled-only scope as the migration).
	services = frappe.get_all(
		"Service",
		filters={"disabled": 0},
		fields=["legacy_department", *_FIELDS],
		ignore_permissions=True,
	)
	by_department = {}
	for service in services:
		key = service.get("legacy_department") or "(unmapped)"
		by_department.setdefault(key, []).append(service)
	# Departmennt's new columns may not exist yet; missing ones read as empty/unset.
	department_fields = ["name"] + [field for field in _FIELDS if field in _columns("Departmennt")]
	department_values = {
		row.get("name"): row
		for row in frappe.get_all(
			"Departmennt", fields=department_fields, ignore_permissions=True
		)
	}

	print("=== Services by Department ===")
	for department in sorted(by_department):
		print("  {0}: {1}".format(department, len(by_department[department])))
	if not by_department:
		print("  none")

	# 2. Conflicting Service values per department.
	print("=== Conflicting Service values per Department ===")
	conflicts = []
	for department, rows in sorted(by_department.items()):
		if department == "(unmapped)":
			continue
		for field in _FIELDS:
			_, bad = resolve_service_values([row.get(field) for row in rows], field)
			if not bad:
				continue
			current = department_values.get(department, {}).get(field)
			if _is_explicit(current, field):
				continue  # already explicitly set: migration keeps it, so not a blocker
			conflicts.append((department, field, bad))
			print(
				"  {0}.{1}: {2}".format(
					department, field, ", ".join(str(item) for item in bad)
				)
			)
	if not conflicts:
		print("  none")

	# 3. Offices whose department cannot be derived (same rules as the migration).
	print("=== Offices with unmappable department ===")
	office_has_department = "department" in _columns("Office")
	office_fields = ["name", "service", "assigned_ticket"]
	if office_has_department:
		office_fields.insert(1, "department")
	unmappable = []
	for office in frappe.get_all(
		"Office",
		fields=office_fields,
		ignore_permissions=True,
	):
		if office_has_department and office.get("department"):
			continue
		department = None
		if office.get("service"):
			department = frappe.db.get_value("Service", office.get("service"), "legacy_department")
		elif office.get("assigned_ticket"):
			department = frappe.db.get_value("Queue", office.get("assigned_ticket"), "department")
		if not department:
			unmappable.append(office.get("name"))
	print("  count: {0}".format(len(unmappable)))
	for name in unmappable:
		print("  - {0}".format(name))

	# 4. Active Queues still missing waiting_since or department.
	print("=== Active Queues missing waiting_since/department ===")
	queue_has_waiting_since = "waiting_since" in _columns("Queue")
	queue_fields = ["name", "department"]
	if queue_has_waiting_since:
		queue_fields.append("waiting_since")
	missing_waiting_since = []
	missing_department = []
	for queue in frappe.get_all(
		"Queue",
		filters={"status": ["not in", list(_TERMINAL_STATUSES)]},
		fields=queue_fields,
		ignore_permissions=True,
	):
		if not queue_has_waiting_since or not queue.get("waiting_since"):
			missing_waiting_since.append(queue.get("name"))
		if not queue.get("department"):
			missing_department.append(queue.get("name"))
	print("  missing waiting_since: {0}".format(len(missing_waiting_since)))
	print("  missing department: {0}".format(len(missing_department)))

	# 5. Legacy Queue Department Access record count (read-only).
	access_count = frappe.db.count("Queue Department Access")
	print("=== Queue Department Access records ===")
	print("  count: {0}".format(access_count))

	if conflicts:
		raise SystemExit(
			"PREFLIGHT FAILED: {0} conflicting department value(s) detected; "
			"resolve them before running the migration.".format(len(conflicts))
		)
	print("PREFLIGHT OK")


if __name__ == "__main__":
	main()
