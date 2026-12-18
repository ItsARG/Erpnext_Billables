# Copyright (c) 2026, Billable Expenses Contributors and contributors
# For license information, please see license.txt

"""Definitions of the custom fields this app adds to ERPNext core DocTypes.

All fields are prefixed `custom_` so they can never collide with a future
ERPNext field, and every field carries module = "Billable Expenses" so they are
cleanly removed when the app is uninstalled.
"""

MODULE = "Billable Expenses"

CUSTOM_FIELDS = {
	# --- sales side: hidden back-reference to close out the charge on submit ---
	"Sales Invoice Item": [
		{
			"fieldname": "custom_billable_charge",
			"label": "Billable Charge",
			"fieldtype": "Link",
			"options": "Billable Charge",
			"insert_after": "item_name",
			"read_only": 1,
			"no_copy": 1,
			"print_hide": 1,
			"module": MODULE,
		},
	],
	# --- expense side: links on the Journal Entry the app prepares for an
	#     Expense Recovery charge (shown only on those Journal Entries) ---
	"Journal Entry": [
		{
			"fieldname": "custom_billable_charge",
			"label": "Billable Charge",
			"fieldtype": "Link",
			"options": "Billable Charge",
			"insert_after": "company",
			"read_only": 1,
			"no_copy": 1,
			"depends_on": "custom_billable_charge",
			"module": MODULE,
		},
		{
			"fieldname": "custom_recovered_in_invoice",
			"label": "Recovered in Sales Invoice",
			"fieldtype": "Link",
			"options": "Sales Invoice",
			"insert_after": "custom_billable_charge",
			"read_only": 1,
			"no_copy": 1,
			"allow_on_submit": 1,
			"depends_on": "custom_billable_charge",
			"module": MODULE,
		},
	],
}
# Note: the "billable items" panel is drawn as a right-docked floating panel by
# public/js/sales_invoice.js — it needs no field on the form.
