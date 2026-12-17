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
