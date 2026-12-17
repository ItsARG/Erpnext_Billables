# Copyright (c) 2026, Billable Expenses Contributors and contributors
# For license information, please see license.txt

"""Definitions of the custom fields this app adds to ERPNext core DocTypes.

All fields are prefixed `custom_` so they can never collide with a future
ERPNext field, and every field carries module = "Billable Expenses" so they are
cleanly removed when the app is uninstalled.
"""

MODULE = "Billable Expenses"

CUSTOM_FIELDS = {
	# --- source side: flag a purchased cost as recoverable from a customer ---
	"Purchase Invoice Item": [
		{
			"fieldname": "custom_is_billable",
			"label": "Billable to Customer",
			"fieldtype": "Check",
			"insert_after": "description",
			"in_list_view": 1,
			"module": MODULE,
		},
		{
			"fieldname": "custom_billable_customer",
			"label": "Billable Customer",
			"fieldtype": "Link",
			"options": "Customer",
			"insert_after": "custom_is_billable",
			"depends_on": "custom_is_billable",
			"mandatory_depends_on": "custom_is_billable",
			"in_list_view": 1,
			"module": MODULE,
		},
	],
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
	# --- the "billable items for this customer" panel container ---
	"Sales Invoice": [
		{
			"fieldname": "custom_billable_charges_html",
			"label": "Billable Items for this Customer",
			"fieldtype": "HTML",
			"insert_after": "customer",
			"print_hide": 1,
			"module": MODULE,
		},
	],
}
