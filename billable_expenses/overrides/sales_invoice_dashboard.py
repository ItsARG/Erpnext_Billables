# Copyright (c) 2026, Billable Expenses Contributors and contributors
# For license information, please see license.txt

import frappe


def get_dashboard_data(data):
	"""Add a 'Billable Charge' group to the Sales Invoice Connections tab.

	Called via the `override_doctype_dashboards` hook with the existing dashboard
	`data`; we append our link (Billable Charge -> Sales Invoice via billed_in_invoice)
	without disturbing the core links.
	"""
	data = frappe._dict(data or {})
	data.setdefault("transactions", [])
	data.setdefault("non_standard_fieldnames", frappe._dict())

	# Billable Charge points back to the invoice through `billed_in_invoice`.
	data["non_standard_fieldnames"]["Billable Charge"] = "billed_in_invoice"
	data["transactions"].append({"label": "Billable Expenses", "items": ["Billable Charge"]})
	return data
