# Copyright (c) 2026, Billable Expenses Contributors and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document


class BillableExpensesSettings(Document):
	pass


def get_settings() -> "BillableExpensesSettings":
	"""Cached accessor for the single Settings document."""
	return frappe.get_cached_doc("Billable Expenses Settings")
