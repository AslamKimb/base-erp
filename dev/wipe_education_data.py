"""Delete the education and junior school data on one site.

Usage (inside the frappe container, from the bench directory):

    env/bin/python /workspace/base-erp/dev/wipe_education_data.py base-erp.localhost

Keeps Academic Year and Academic Term so a new term can be enrolled straight away.
Deletes permanently (no Deleted Document copy) and also removes the User accounts
linked from the deleted Student records.
"""

import sys

import frappe

WIPE_DOCTYPES = [
	"Junior Topic Score",
	"Junior Term Report",
	"Assessment Result",
	"Assessment Plan",
	"Student Group",
	"Student",
	"Guardian",
	"Assessment Criteria",
	"Assessment Group",
	"Grading Scale",
	"Course",
	"Program",
]
KEEP_DOCTYPES = ["Academic Year", "Academic Term"]


def count(doctype):
	return frappe.db.count(doctype)


def run(site="base-erp.localhost"):
	frappe.init(site=site, sites_path="sites")
	frappe.connect()
	frappe.set_user("Administrator")

	print("before:", {dt: count(dt) for dt in WIPE_DOCTYPES})
	print("keep:", {dt: count(dt) for dt in KEEP_DOCTYPES})

	student_users = frappe.get_all(
		"Student", filters={"user": ["!=", ""]}, pluck="user"
	)

	deleted = {}
	for doctype in WIPE_DOCTYPES:
		names = frappe.get_all(doctype, pluck="name")
		submittable = frappe.get_meta(doctype).is_submittable
		for name in names:
			if submittable and frappe.db.get_value(doctype, name, "docstatus") == 1:
				frappe.get_doc(doctype, name).cancel()
			frappe.delete_doc(
				doctype,
				name,
				ignore_permissions=True,
				force=True,
				delete_permanently=True,
			)
		deleted[doctype] = len(names)

	deleted_users = []
	for user in student_users:
		if user == "Administrator" or not frappe.db.exists("User", user):
			continue
		frappe.delete_doc("User", user, ignore_permissions=True, force=True)
		deleted_users.append(user)

	frappe.db.commit()

	print("deleted:", deleted)
	print("deleted users:", len(deleted_users))
	print("after:", {dt: count(dt) for dt in WIPE_DOCTYPES})
	print("keep after:", {dt: count(dt) for dt in KEEP_DOCTYPES})
	return deleted


if __name__ == "__main__":
	run(sys.argv[1] if len(sys.argv) > 1 else "base-erp.localhost")
