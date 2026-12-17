# Copyright (c) 2026, Billable Expenses Contributors and contributors
# For license information, please see license.txt

"""Sales Invoice events — close out Billable Charges when the invoice that
recovers them is submitted, and release them if that invoice is cancelled.
This is the double-billing guard. Wrapped so it can never block the invoice.
"""

import frappe


def on_submit(doc, method=None):
	for row in doc.get("items") or []:
		charge = row.get("custom_billable_charge")
		if not charge:
			continue
		try:
			if not frappe.db.exists("Billable Charge", charge):
				continue
			bc = frappe.get_doc("Billable Charge", charge)
			if bc.status != "Billed":
				bc.mark_billed(doc.name)
		except Exception:
			frappe.log_error(
				title="Billable Expenses: SI submit closeout failed",
				message=frappe.get_traceback(),
			)


def on_cancel(doc, method=None):
	for row in doc.get("items") or []:
		charge = row.get("custom_billable_charge")
		if not charge:
			continue
		try:
			if not frappe.db.exists("Billable Charge", charge):
				continue
			bc = frappe.get_doc("Billable Charge", charge)
			if bc.billed_in_invoice == doc.name:
				bc.mark_unbilled()
		except Exception:
			frappe.log_error(
				title="Billable Expenses: SI cancel release failed",
				message=frappe.get_traceback(),
			)
