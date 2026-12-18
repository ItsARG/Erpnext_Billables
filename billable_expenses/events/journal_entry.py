# Copyright (c) 2026, Billable Expenses Contributors and contributors
# For license information, please see license.txt

"""Journal Entry events for the expense side of an Expense Recovery charge.
Wrapped so they can never block a Journal Entry."""

import frappe


def _charge(doc):
	name = doc.get("custom_billable_charge")
	if name and frappe.db.exists("Billable Charge", name):
		return frappe.get_doc("Billable Charge", name)
	return None


def on_submit(doc, method=None):
	"""If the charge's Paid From was left blank, take it from the credit line the
	user added to the draft, so the charge shows how it was paid."""
	try:
		charge = _charge(doc)
		if not charge or charge.paid_from:
			return
		for row in doc.accounts:
			if row.credit_in_account_currency and row.account != charge.expense_account:
				charge.db_set("paid_from", row.account, update_modified=False)
				break
	except Exception:
		frappe.log_error(title="Billable Expenses: JE submit sync failed", message=frappe.get_traceback())


def on_cancel(doc, method=None):
	"""JE cancelled: unlink it so the next save of the charge prepares a fresh draft."""
	try:
		charge = _charge(doc)
		if charge and charge.expense_entry == doc.name:
			charge.db_set("expense_entry", None, update_modified=False)
	except Exception:
		frappe.log_error(title="Billable Expenses: JE cancel sync failed", message=frappe.get_traceback())
