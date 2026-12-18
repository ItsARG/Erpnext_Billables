# Copyright (c) 2026, Billable Expenses Contributors and contributors
# For license information, please see license.txt

"""The expense side of an Expense Recovery Billable Charge.

An Expense Recovery charge prepares a **draft Journal Entry** that books the
fee: Dr the expense ledger, Cr the account it was paid from. If "Paid From" is
blank the draft has only the expense line (a "half entry") and ERPNext refuses
to submit it until the payment line is added — debit = credit is only enforced
on submit. The owner checks the draft and submits it.
"""

import frappe
from frappe import _
from frappe.utils import flt, get_link_to_form

MISSING_NOTE = "PAYMENT ACCOUNT MISSING — add the account this was paid from, then Submit. "

# Fields that change the accounting; they are locked once the JE is submitted.
LOCKED_FIELDS = (
	"charge_type",
	"customer",
	"company",
	"qty",
	"rate",
	"amount",
	"charge_date",
	"expense_account",
	"paid_from",
	"cost_center",
)


# ---------------------------------------------------------------------------
# Lookups
# ---------------------------------------------------------------------------
def allowed_paid_from(company):
	"""Every Bank/Cash ledger of the company + the Settings extra list."""
	accounts = set(
		frappe.get_all(
			"Account",
			filters={
				"company": company,
				"is_group": 0,
				"disabled": 0,
				"account_type": ["in", ["Bank", "Cash"]],
			},
			pluck="name",
		)
	)
	extra = frappe.get_all(
		"Billable Paid From Account",
		filters={"parenttype": "Billable Expenses Settings"},
		pluck="account",
	)
	for acc in extra:
		if acc and frappe.db.get_value("Account", acc, "company") == company:
			accounts.add(acc)
	return accounts


def default_expense_account(item, company):
	"""Item's expense account; else its income account if that is an Expense ledger."""
	if not (item and company):
		return None
	d = frappe.db.get_value(
		"Item Default",
		{"parent": item, "company": company},
		["expense_account", "income_account"],
		as_dict=True,
	)
	if not d:
		return None
	if d.expense_account:
		return d.expense_account
	if d.income_account and frappe.db.get_value("Account", d.income_account, "root_type") == "Expense":
		return d.income_account
	return None


def linked_entry(charge):
	"""The charge's Journal Entry doc, or None if missing/cancelled."""
	if not charge.expense_entry or not frappe.db.exists("Journal Entry", charge.expense_entry):
		return None
	je = frappe.get_doc("Journal Entry", charge.expense_entry)
	return None if je.docstatus == 2 else je


# ---------------------------------------------------------------------------
# Called from the Billable Charge controller
# ---------------------------------------------------------------------------
def validate_charge(charge):
	"""Defaults + guards, run in BillableCharge.validate()."""
	if charge.charge_type != "Expense Recovery":
		return

	if not charge.expense_account:
		charge.expense_account = default_expense_account(charge.item, charge.company)

	if charge.paid_from and charge.paid_from not in allowed_paid_from(charge.company):
		frappe.throw(
			_(
				"{0} is not allowed in Paid From. Pick a bank or cash account, or add it under "
				"Billable Expenses Settings → Extra Paid From Accounts."
			).format(frappe.bold(charge.paid_from))
		)

	# Once the expense JE is submitted, the accounting fields are frozen.
	je = linked_entry(charge)
	before = charge.get_doc_before_save()
	if je and je.docstatus == 1 and before and charge.status != "Cancelled":
		changed = [f for f in LOCKED_FIELDS if str(before.get(f) or "") != str(charge.get(f) or "")]
		if changed:
			frappe.throw(
				_(
					"Journal Entry {0} is already submitted, so {1} cannot be changed. "
					"Cancel this charge (which cancels the entry) and create a new one."
				).format(get_link_to_form("Journal Entry", je.name), ", ".join(changed))
			)


def sync(charge):
	"""Create / update / remove the draft JE. Run in BillableCharge.on_update()."""
	je = linked_entry(charge)

	# not (or no longer) an expense recovery → drop a draft we made
	if charge.charge_type != "Expense Recovery":
		if je and je.docstatus == 0:
			_delete_draft(charge, je)
		return

	if charge.status == "Cancelled":
		_retire(charge, je)
		return

	if je and je.docstatus == 1:
		return  # booked; nothing to change

	try:
		if je:
			_update_draft(charge, je)
		else:
			_create_draft(charge)
	except Exception:
		frappe.log_error(
			title="Billable Expenses: expense Journal Entry not prepared",
			message=f"{charge.name}\n\n{frappe.get_traceback()}",
		)
		frappe.msgprint(
			_(
				"The charge was saved, but its expense Journal Entry could not be prepared "
				"(see Error Log). Save the charge again to retry."
			),
			indicator="orange",
			alert=True,
		)


def on_trash(charge):
	je = linked_entry(charge)
	if not je:
		return
	if je.docstatus == 1:
		frappe.throw(
			_("Journal Entry {0} is submitted. Cancel this charge first, then delete it.").format(
				get_link_to_form("Journal Entry", je.name)
			)
		)
	frappe.delete_doc("Journal Entry", je.name, ignore_permissions=True)


def set_recovered_invoice(charge, sales_invoice):
	"""Stamp / clear 'Recovered in Sales Invoice' on the charge's JE."""
	if charge.expense_entry and frappe.db.exists("Journal Entry", charge.expense_entry):
		frappe.db.set_value(
			"Journal Entry",
			charge.expense_entry,
			"custom_recovered_in_invoice",
			sales_invoice,
			update_modified=False,
		)


# ---------------------------------------------------------------------------
# Internals
# ---------------------------------------------------------------------------
def _cost_center(charge):
	return charge.cost_center or frappe.get_cached_value("Company", charge.company, "cost_center")


def _remark(charge):
	item_name = frappe.db.get_value("Item", charge.item, "item_name") or charge.item
	text = _("{0} paid on behalf of {1} — Billable Charge {2}.").format(
		item_name, charge.customer, charge.name
	)
	if charge.description:
		text += " " + frappe.utils.strip_html(charge.description)
	return (MISSING_NOTE if not charge.paid_from else "") + text


def _rows(charge, keep_rows=None):
	amount = flt(charge.amount)
	cc = _cost_center(charge)
	rows = [
		{
			"account": charge.expense_account,
			"debit_in_account_currency": amount,
			"cost_center": cc,
		}
	]
	if charge.paid_from:
		rows.append(
			{
				"account": charge.paid_from,
				"credit_in_account_currency": amount,
				"cost_center": cc,
			}
		)
	elif keep_rows:
		# Paid From still blank on the charge but the user added payment lines
		# straight into the draft — keep them.
		rows.extend(keep_rows)
	return rows


def _apply(charge, je, keep_rows=None):
	je.voucher_type = "Journal Entry"
	je.company = charge.company
	je.posting_date = charge.charge_date
	je.user_remark = _remark(charge)
	je.cheque_no = charge.payment_reference or None
	je.cheque_date = charge.charge_date if charge.payment_reference else None
	je.custom_billable_charge = charge.name
	je.custom_recovered_in_invoice = charge.billed_in_invoice or None
	je.set("accounts", [])
	for row in _rows(charge, keep_rows):
		je.append("accounts", row)


def _create_draft(charge):
	if not (charge.expense_account and flt(charge.amount)):
		return
	je = frappe.new_doc("Journal Entry")
	_apply(charge, je)
	je.insert()
	charge.db_set("expense_entry", je.name, update_modified=False)
	_attach_receipt(charge, je.name)
	frappe.msgprint(
		_("Draft Journal Entry {0} prepared — check it and Submit to book the expense.").format(
			get_link_to_form("Journal Entry", je.name)
		),
		indicator="blue",
		alert=True,
	)


def _update_draft(charge, je):
	keep = None
	if not charge.paid_from:
		keep = [
			{
				"account": r.account,
				"debit_in_account_currency": r.debit_in_account_currency,
				"credit_in_account_currency": r.credit_in_account_currency,
				"cost_center": r.cost_center,
				"party_type": r.party_type,
				"party": r.party,
			}
			for r in je.accounts
			if r.account != charge.expense_account
		]
	_apply(charge, je, keep)
	je.save()
	_attach_receipt(charge, je.name)


def _delete_draft(charge, je):
	frappe.delete_doc("Journal Entry", je.name, ignore_permissions=True)
	charge.db_set("expense_entry", None, update_modified=False)


def _retire(charge, je):
	"""Charge cancelled: delete a draft, cancel a submitted entry."""
	if not je:
		return
	if je.docstatus == 0:
		_delete_draft(charge, je)
		return
	je.flags.from_billable_charge = True
	je.cancel()
	frappe.msgprint(
		_("Journal Entry {0} was cancelled along with this charge.").format(
			get_link_to_form("Journal Entry", je.name)
		),
		indicator="orange",
		alert=True,
	)


def _attach_receipt(charge, je_name):
	if not charge.receipt:
		return
	if frappe.db.exists(
		"File",
		{"attached_to_doctype": "Journal Entry", "attached_to_name": je_name, "file_url": charge.receipt},
	):
		return
	try:
		frappe.get_doc(
			{
				"doctype": "File",
				"file_url": charge.receipt,
				"attached_to_doctype": "Journal Entry",
				"attached_to_name": je_name,
				"is_private": 1 if charge.receipt.startswith("/private/") else 0,
			}
		).insert(ignore_permissions=True)
	except Exception:
		frappe.log_error(
			title="Billable Expenses: receipt not attached to Journal Entry",
			message=frappe.get_traceback(),
		)
