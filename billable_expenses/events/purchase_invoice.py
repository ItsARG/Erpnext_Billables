# Copyright (c) 2026, Billable Expenses Contributors and contributors
# For license information, please see license.txt

"""Purchase Invoice events.

When a Purchase Invoice is submitted, create a Billable Charge (Expense Recovery,
at cost) for every line flagged `custom_is_billable`, so the cost can later be
recovered on the customer's Sales Invoice. Every handler is wrapped so this app
can never block a Purchase Invoice from being submitted or cancelled.
"""

import frappe
from frappe.utils import flt


def on_submit(doc, method=None):
	try:
		_create_billable_charges(doc)
	except Exception:
		frappe.log_error(
			title="Billable Expenses: PI auto-create failed",
			message=frappe.get_traceback(),
		)


def on_cancel(doc, method=None):
	"""If the purchase is reversed, cancel any still-unbilled charges it spawned."""
	try:
		charges = frappe.get_all(
			"Billable Charge",
			filters={
				"source_doctype": "Purchase Invoice",
				"source_name": doc.name,
				"status": "Unbilled",
			},
			pluck="name",
		)
		for name in charges:
			frappe.db.set_value("Billable Charge", name, "status", "Cancelled")
	except Exception:
		frappe.log_error(
			title="Billable Expenses: PI cancel cleanup failed",
			message=frappe.get_traceback(),
		)


def _create_billable_charges(pi):
	settings = frappe.get_cached_doc("Billable Expenses Settings")
	if not settings.auto_create_on_submit or not settings.watch_purchase_invoice:
		return

	receipt = _first_attachment("Purchase Invoice", pi.name)

	for row in pi.get("items") or []:
		if not row.get("custom_is_billable"):
			continue
		customer = row.get("custom_billable_customer")
		if not customer:
			continue

		# Idempotency guard (e.g. a hook that runs twice): one charge per PI line.
		if frappe.db.exists(
			"Billable Charge",
			{
				"source_doctype": "Purchase Invoice",
				"source_name": pi.name,
				"item": row.item_code,
				"status": ["!=", "Cancelled"],
			},
		):
			continue

		item_code = row.item_code or settings.default_recovery_item
		if not item_code:
			continue

		charge = frappe.get_doc(
			{
				"doctype": "Billable Charge",
				"customer": customer,
				"charge_type": "Expense Recovery",
				"item": item_code,
				"description": row.get("description") or row.get("item_name"),
				"qty": flt(row.qty) or 1,
				"rate": flt(row.rate),  # purchase rate = cost
				"charge_date": pi.posting_date,
				"company": pi.company,
				"cost_center": row.get("cost_center"),
				"source_doctype": "Purchase Invoice",
				"source_name": pi.name,
				"receipt": receipt,
				"status": "Unbilled",
			}
		)
		charge.insert(ignore_permissions=True)


def _first_attachment(doctype, name):
	files = frappe.get_all(
		"File",
		filters={"attached_to_doctype": doctype, "attached_to_name": name},
		fields=["file_url"],
		order_by="creation asc",
		limit=1,
	)
	return files[0].file_url if files else None
