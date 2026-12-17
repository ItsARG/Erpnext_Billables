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
