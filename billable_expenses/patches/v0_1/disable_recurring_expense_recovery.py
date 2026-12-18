import frappe


def execute():
	"""Expense Recovery charges can no longer be recurring."""
	if not frappe.db.has_column("Billable Charge", "is_recurring"):
		return
	frappe.db.sql(
		"""update `tabBillable Charge` set is_recurring = 0
		where charge_type = 'Expense Recovery' and is_recurring = 1"""
	)
