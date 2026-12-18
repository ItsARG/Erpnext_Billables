import frappe


def execute():
	"""The Purchase Invoice route was removed: delete its old custom fields."""
	for name in (
		"Purchase Invoice Item-custom_is_billable",
		"Purchase Invoice Item-custom_billable_customer",
	):
		if frappe.db.exists("Custom Field", name):
			frappe.delete_doc("Custom Field", name, ignore_permissions=True, force=True)
	frappe.clear_cache(doctype="Purchase Invoice Item")
