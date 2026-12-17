# Copyright (c) 2026, Billable Expenses Contributors and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe.utils import flt, today


class BillableCharge(Document):
	def validate(self):
		self.set_amount()
		self.set_defaults()

	def set_amount(self):
		self.amount = flt(self.qty) * flt(self.rate)

	def set_defaults(self):
		if not self.charge_date:
			self.charge_date = today()
		if not self.company:
			self.company = frappe.defaults.get_user_default("Company") or frappe.db.get_single_value(
				"Global Defaults", "default_company"
			)

	# --- helpers used by the Sales Invoice closeout hooks -------------------
	# db_set writes directly (no full re-validate), which is safe to call from
	# inside another document's on_submit / on_cancel.

	def mark_billed(self, sales_invoice: str):
		self.db_set("status", "Billed")
		self.db_set("billed_in_invoice", sales_invoice)

	def mark_unbilled(self):
		self.db_set("status", "Unbilled")
		self.db_set("billed_in_invoice", None)
