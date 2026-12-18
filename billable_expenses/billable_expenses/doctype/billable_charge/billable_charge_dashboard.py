# Copyright (c) 2026, Billable Expenses Contributors and contributors
# For license information, please see license.txt


def get_data():
	"""Billable Charge "Connections": its expense Journal Entry, the Sales Invoice
	that recovered it, and (for a recurring template) the charges it generated."""
	return {
		"fieldname": "source_name",
		"non_standard_fieldnames": {"Billable Charge": "source_name"},
		"internal_links": {
			"Journal Entry": "expense_entry",
			"Sales Invoice": "billed_in_invoice",
		},
		"transactions": [
			{"label": "Accounting", "items": ["Journal Entry"]},
			{"label": "Billing", "items": ["Sales Invoice"]},
			{"label": "Generated (recurring)", "items": ["Billable Charge"]},
		],
	}
