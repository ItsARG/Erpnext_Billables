# Copyright (c) 2026, Billable Expenses Contributors and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, today

from billable_expenses import expense_entry


class BillableCharge(Document):
	def validate(self):
		self.set_amount()
		self.set_defaults()
		self.validate_recurring()
		expense_entry.validate_charge(self)

	def set_amount(self):
		self.amount = flt(self.qty) * flt(self.rate)

	def set_defaults(self):
		if not self.charge_date:
			self.charge_date = today()
		if not self.company:
			self.company = frappe.defaults.get_user_default("Company") or frappe.db.get_single_value(
				"Global Defaults", "default_company"
			)

	def validate_recurring(self):
		if not self.is_recurring:
			return
		if self.charge_type == "Expense Recovery":
			frappe.throw(_("Expense Recovery charges cannot be recurring. Only Service charges can repeat."))
		if not self.recurring_next_date:
			self.recurring_next_date = self.recurring_start_date
		if (
			self.recurring_end_date
			and self.recurring_start_date
			and self.recurring_end_date < self.recurring_start_date
		):
			frappe.throw(_("Recurring End Date cannot be before the Start Date."))
		# Never leave an approval-mode schedule with no approver: default to the
		# person creating it, so generated charges are always assigned to someone.
		if self.recurring_mode == "Ask for approval" and not self.get("recurring_approvers"):
			self.append("recurring_approvers", {"user": self.owner or frappe.session.user})

	def on_update(self):
		# keep the template assigned to its approvers so they see it
		if self.is_recurring:
			self.assign_users(self.get_approver_users())
		# Expense Recovery: prepare / update / retire the expense Journal Entry
		expense_entry.sync(self)

	def on_trash(self):
		expense_entry.on_trash(self)

	def get_approver_users(self):
		return [r.user for r in (self.recurring_approvers or []) if r.user]

	def assign_users(self, users):
		if not users:
			return
		from frappe.desk.form.assign_to import add

		existing = set(
			frappe.get_all(
				"ToDo",
				filters={
					"reference_type": self.doctype,
					"reference_name": self.name,
					"status": "Open",
				},
				pluck="allocated_to",
			)
		)
		to_add = [u for u in users if u not in existing]
		if not to_add:
			return
		try:
			add(
				{
					"assign_to": to_add,
					"doctype": self.doctype,
					"name": self.name,
					"description": _("Recurring billable charge for {0}").format(self.customer),
				}
			)
		except Exception:
			frappe.log_error(
				title="Billable Expenses: assign approvers failed",
				message=frappe.get_traceback(),
			)

	# --- approve / reject for Pending Approval charges (called from the form) ---
	@frappe.whitelist()
	def approve(self):
		if self.status == "Pending Approval":
			self.db_set("status", "Unbilled")

	@frappe.whitelist()
	def reject(self):
		if self.status == "Pending Approval":
			self.db_set("status", "Cancelled")

	# --- helpers used by the Sales Invoice closeout hooks ---
	def mark_billed(self, sales_invoice: str):
		self.db_set("status", "Billed")
		self.db_set("billed_in_invoice", sales_invoice)
		expense_entry.set_recovered_invoice(self, sales_invoice)

	def mark_unbilled(self):
		self.db_set("status", "Unbilled")
		self.db_set("billed_in_invoice", None)
		expense_entry.set_recovered_invoice(self, None)
