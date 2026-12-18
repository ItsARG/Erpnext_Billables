# Copyright (c) 2026, Billable Expenses Contributors and contributors
# For license information, please see license.txt

import frappe


def get_dashboard_data(data):
	"""Journal Entry "Connections": the Billable Charge it books, and the Sales
	Invoice that recovered that charge. ERPNext ships no Journal Entry dashboard,
	so nothing existing is replaced."""
	data = frappe._dict(data or {})
	data.setdefault("transactions", [])
	data.setdefault("non_standard_fieldnames", frappe._dict())
	data.setdefault("internal_links", frappe._dict())

	data["non_standard_fieldnames"]["Billable Charge"] = "expense_entry"
	data["internal_links"]["Sales Invoice"] = "custom_recovered_in_invoice"
	data["transactions"].append(
		{"label": "Billable Expenses", "items": ["Billable Charge", "Sales Invoice"]}
	)
	return data
