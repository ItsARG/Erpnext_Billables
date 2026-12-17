# Copyright (c) 2026, Billable Expenses Contributors and contributors
# For license information, please see license.txt

import frappe
from frappe import _


def execute(filters=None):
	filters = filters or {}

	conditions = {"status": "Unbilled"}
	if filters.get("customer"):
		conditions["customer"] = filters["customer"]
	if filters.get("company"):
		conditions["company"] = filters["company"]
	if filters.get("from_date") and filters.get("to_date"):
		conditions["charge_date"] = ["between", [filters["from_date"], filters["to_date"]]]

	rows = frappe.get_list(
		"Billable Charge",
		filters=conditions,
		fields=[
			"name",
			"customer",
			"charge_type",
			"item",
			"description",
			"qty",
			"rate",
			"amount",
			"charge_date",
			"is_recurring",
		],
		order_by="customer asc, charge_date asc",
		limit_page_length=0,
	)

	columns = [
		{"label": _("Charge"), "fieldname": "name", "fieldtype": "Link", "options": "Billable Charge", "width": 150},
		{"label": _("Customer"), "fieldname": "customer", "fieldtype": "Link", "options": "Customer", "width": 180},
		{"label": _("Type"), "fieldname": "charge_type", "fieldtype": "Data", "width": 120},
		{"label": _("Item"), "fieldname": "item", "fieldtype": "Link", "options": "Item", "width": 140},
		{"label": _("Description"), "fieldname": "description", "fieldtype": "Data", "width": 240},
		{"label": _("Qty"), "fieldname": "qty", "fieldtype": "Float", "width": 70},
		{"label": _("Rate"), "fieldname": "rate", "fieldtype": "Currency", "width": 110},
		{"label": _("Amount"), "fieldname": "amount", "fieldtype": "Currency", "width": 120},
		{"label": _("Charge Date"), "fieldname": "charge_date", "fieldtype": "Date", "width": 110},
		{"label": _("Recurring"), "fieldname": "is_recurring", "fieldtype": "Check", "width": 90},
	]

	return columns, rows
