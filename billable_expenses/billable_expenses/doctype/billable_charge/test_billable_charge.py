# Copyright (c) 2026, Billable Expenses Contributors and contributors
# For license information, please see license.txt

import frappe
from frappe.tests.utils import FrappeTestCase

from billable_expenses.api import get_billable_charges


def _default_item_group():
	return frappe.db.get_value("Item Group", {"is_group": 0}, "name") or "All Item Groups"


def _ensure_customer(customer_name):
	existing = frappe.db.get_value("Customer", {"customer_name": customer_name})
	if existing:
		return existing
	return frappe.get_doc(
		{"doctype": "Customer", "customer_name": customer_name}
	).insert(ignore_permissions=True).name


def _ensure_item(item_code):
	if frappe.db.exists("Item", item_code):
		return item_code
	return frappe.get_doc(
		{
			"doctype": "Item",
			"item_code": item_code,
			"item_name": item_code,
			"item_group": _default_item_group(),
			"stock_uom": "Nos",
			"is_stock_item": 0,
			"is_sales_item": 1,
		}
	).insert(ignore_permissions=True).name


class TestBillableCharge(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.customer = _ensure_customer("_Test BE Customer")
		cls.item = _ensure_item("_Test BE Item")

	def _make_charge(self, qty=2, rate=250, status="Unbilled"):
		return frappe.get_doc(
			{
				"doctype": "Billable Charge",
				"customer": self.customer,
				"charge_type": "Service",
				"item": self.item,
				"qty": qty,
				"rate": rate,
				"status": status,
			}
		).insert(ignore_permissions=True)

	def test_amount_is_qty_times_rate(self):
		doc = self._make_charge(qty=2, rate=250)
		self.assertEqual(doc.amount, 500)

	def test_mark_billed_and_unbilled(self):
		doc = self._make_charge()
		doc.mark_billed("SINV-TEST-0001")
		doc.reload()
		self.assertEqual(doc.status, "Billed")
		self.assertEqual(doc.billed_in_invoice, "SINV-TEST-0001")

		doc.mark_unbilled()
		doc.reload()
		self.assertEqual(doc.status, "Unbilled")
		self.assertFalse(doc.billed_in_invoice)

	def test_get_billable_charges_excludes_billed(self):
		unbilled = self._make_charge()
		billed = self._make_charge()
		billed.mark_billed("SINV-TEST-0002")

		names = [c.name for c in get_billable_charges(self.customer)]
		self.assertIn(unbilled.name, names)
		self.assertNotIn(billed.name, names)


class TestRecurringPeriods(FrappeTestCase):
	def test_period_labels_for_dec_2026(self):
		import datetime

		from billable_expenses.tasks import ay_label, fy_quarter_label, month_label

		d = datetime.date(2026, 12, 17)
		self.assertEqual(month_label(d), "November 2026")
		self.assertEqual(fy_quarter_label(d), "July - September 2026")
		self.assertEqual(ay_label(d), "AY 2026-27")

	def test_quarter_wrap_to_previous_year(self):
		import datetime

		from billable_expenses.tasks import fy_quarter_label

		# February is in FY-quarter Jan–Mar; previous quarter is Oct–Dec of the prior year
		self.assertEqual(fy_quarter_label(datetime.date(2026, 2, 10)), "October - December 2025")
		# May is in Apr–Jun; previous is Jan–Mar of the same year
		self.assertEqual(fy_quarter_label(datetime.date(2026, 5, 10)), "January - March 2026")


class TestRecurringScheduler(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.customer = _ensure_customer("_Test BE Customer")
		cls.item = _ensure_item("_Test BE Item")

	def test_scheduler_generates_once(self):
		from billable_expenses.tasks import generate_recurring_charges

		tpl = frappe.get_doc(
			{
				"doctype": "Billable Charge",
				"customer": self.customer,
				"charge_type": "Service",
				"item": self.item,
				"qty": 1,
				"rate": 1000,
				"is_recurring": 1,
				"recurring_frequency": "Monthly",
				"recurring_amount": 1000,
				"recurring_mode": "Ask for approval",
				"recurring_start_date": frappe.utils.today(),
				"recurring_description_template": "{service} for {period}",
			}
		).insert(ignore_permissions=True)

		generate_recurring_charges()
		children = frappe.get_all(
			"Billable Charge",
			filters={"source_doctype": "Billable Charge", "source_name": tpl.name},
			fields=["name", "status"],
		)
		self.assertEqual(len(children), 1)
		self.assertEqual(children[0].status, "Pending Approval")

		# idempotent: running again creates no duplicate for the same period
		generate_recurring_charges()
		children2 = frappe.get_all(
			"Billable Charge",
			filters={"source_doctype": "Billable Charge", "source_name": tpl.name},
		)
		self.assertEqual(len(children2), 1)


class TestExpenseRecoveryJournal(FrappeTestCase):
	"""Expense Recovery prepares a draft Journal Entry (Dr expense / Cr paid from)."""

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.customer = _ensure_customer("_Test BE Customer")
		cls.item = _ensure_item("_Test BE Item")
		cls.company = frappe.db.get_single_value("Global Defaults", "default_company") or frappe.get_all(
			"Company", pluck="name", limit=1
		)[0]
		cls.bank = frappe.db.get_value(
			"Account", {"company": cls.company, "account_type": "Bank", "is_group": 0, "disabled": 0}
		)
		cls.expense = frappe.db.get_value(
			"Account", {"company": cls.company, "root_type": "Expense", "is_group": 0, "disabled": 0}
		)

	def _make(self, paid_from=None, rate=500):
		if not (self.bank and self.expense):
			self.skipTest("company has no bank or expense ledger")
		return frappe.get_doc(
			{
				"doctype": "Billable Charge",
				"customer": self.customer,
				"charge_type": "Expense Recovery",
				"item": self.item,
				"company": self.company,
				"qty": 1,
				"rate": rate,
				"expense_account": self.expense,
				"paid_from": paid_from,
			}
		).insert(ignore_permissions=True)

	def test_half_entry_without_paid_from(self):
		c = self._make()
		je = frappe.get_doc("Journal Entry", c.expense_entry)
		self.assertEqual(je.docstatus, 0)
		self.assertEqual(len(je.accounts), 1)
		self.assertEqual(je.accounts[0].account, self.expense)
		self.assertIn("PAYMENT ACCOUNT MISSING", je.user_remark)
		self.assertRaises(frappe.ValidationError, je.submit)  # unbalanced

	def test_balanced_draft_with_paid_from_then_lock(self):
		c = self._make(paid_from=self.bank)
		je = frappe.get_doc("Journal Entry", c.expense_entry)
		self.assertEqual({r.account for r in je.accounts}, {self.expense, self.bank})
		self.assertEqual(je.custom_billable_charge, c.name)
		je.submit()
		c.reload()
		c.rate = 900
		self.assertRaises(frappe.ValidationError, c.save)  # locked after submit

	def test_draft_follows_amount_and_cancel_deletes_draft(self):
		c = self._make(paid_from=self.bank)
		c.rate = 750
		c.save()
		je = frappe.get_doc("Journal Entry", c.expense_entry)
		self.assertEqual(je.total_debit, 750)
		name = je.name
		c.status = "Cancelled"
		c.save()
		self.assertFalse(frappe.db.exists("Journal Entry", name))

	def test_disallowed_paid_from_rejected(self):
		bad = frappe.db.get_value(
			"Account",
			{"company": self.company, "root_type": "Income", "is_group": 0},
		)
		if not bad:
			self.skipTest("no income ledger")
		self.assertRaises(frappe.ValidationError, self._make, bad)

	def test_expense_recovery_cannot_recur(self):
		c = frappe.get_doc(
			{
				"doctype": "Billable Charge",
				"customer": self.customer,
				"charge_type": "Expense Recovery",
				"item": self.item,
				"company": self.company,
				"qty": 1,
				"rate": 100,
				"expense_account": self.expense,
				"is_recurring": 1,
				"recurring_frequency": "Monthly",
				"recurring_start_date": frappe.utils.today(),
			}
		)
		self.assertRaises(frappe.ValidationError, c.insert)

	def test_service_makes_no_journal(self):
		c = frappe.get_doc(
			{
				"doctype": "Billable Charge",
				"customer": self.customer,
				"charge_type": "Service",
				"item": self.item,
				"company": self.company,
				"qty": 1,
				"rate": 100,
			}
		).insert(ignore_permissions=True)
		self.assertFalse(c.expense_entry)
