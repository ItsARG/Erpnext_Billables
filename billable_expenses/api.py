# Copyright (c) 2026, Billable Expenses Contributors and contributors
# For license information, please see license.txt

import frappe


@frappe.whitelist()
def get_billable_charges(customer: str, company: str | None = None):
	"""Return the Unbilled Billable Charges for a customer.

	Used by the Sales Invoice "Billable Items" cards panel / fallback button.
	Uses get_list so the caller's read permission on Billable Charge is enforced.
	"""
	if not customer:
		return []

	filters = {"customer": customer, "status": "Unbilled"}
	if company:
		filters["company"] = company

	charges = frappe.get_list(
		"Billable Charge",
		filters=filters,
		fields=[
			"name",
			"charge_type",
			"item",
			"description",
			"qty",
			"rate",
			"amount",
			"charge_date",
		],
		order_by="charge_date asc, creation asc",
		limit_page_length=0,
	)

	# add the item's display name for the card
	item_names = {}
	for c in charges:
		if c.item and c.item not in item_names:
			item_names[c.item] = frappe.get_cached_value("Item", c.item, "item_name") or c.item
		c["item_name"] = item_names.get(c.item, c.item)

	return charges


@frappe.whitelist()
@frappe.validate_and_sanitize_search_inputs
def paid_from_query(doctype, txt, searchfield, start, page_len, filters):
	"""Link search for Billable Charge → Paid From: the company's Bank/Cash
	accounts plus Billable Expenses Settings → Extra Paid From Accounts."""
	from billable_expenses.expense_entry import allowed_paid_from

	company = (filters or {}).get("company")
	if not company:
		return []
	txt = (txt or "").lower()
	names = sorted(a for a in allowed_paid_from(company) if txt in a.lower())
	start, page_len = int(start or 0), int(page_len or 20)
	return [[n] for n in names[start : start + page_len]]


@frappe.whitelist()
def default_expense_account(item: str, company: str):
	"""Expense ledger to pre-fill on an Expense Recovery charge."""
	from billable_expenses.expense_entry import default_expense_account as _default

	return _default(item, company)
