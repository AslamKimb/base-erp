#!/usr/bin/env python3
"""Repair portal pages that are broken by cross-app customisations.

Run inside the bench:

    cd /home/frappe/benches/frappe-bench
    env/bin/python /workspace/base-erp/dev/fix_portal_pages.py

Idempotent. Currently fixes:

* `Issue.package` (a Parcel link added by cargo_management with
  `in_list_view = 1`): the Issues Web Form list includes every `in_list_view`
  field of Issue, then asks for Parcel link options even though Parcel is not a
  field of that form, raising "You don't have permission to access the Parcel
  DocType." Hiding the column from list view keeps the field usable on the form.
"""

import frappe


def fix_issue_parcel_column():
	fields = frappe.get_all(
		"Custom Field",
		filters={"dt": "Issue", "fieldname": "package"},
		fields=["name", "in_list_view"],
	)
	for field in fields:
		if field.in_list_view:
			frappe.db.set_value("Custom Field", field.name, "in_list_view", 0)
			print(f"hid Issue.package from list view ({field.name})")
		else:
			print(f"Issue.package already hidden ({field.name})")


def main():
	frappe.init(site="base-erp.localhost", sites_path="sites")
	frappe.connect()
	fix_issue_parcel_column()
	frappe.db.commit()
	frappe.clear_cache()


if __name__ == "__main__":
	main()
