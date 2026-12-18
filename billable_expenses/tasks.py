# Copyright (c) 2026, Billable Expenses Contributors and contributors
# For license information, please see license.txt

"""Scheduled generation of recurring Billable Charges.

Runs daily (see hooks.py `scheduler_events`). For each recurring template charge
whose next date has arrived, it creates the period's charge (in arrears) with an
auto-written description. Fail-soft per template.
"""

import datetime

import frappe
from frappe.utils import add_months, flt, getdate, today

MONTHS = [
	"January", "February", "March", "April", "May", "June",
	"July", "August", "September", "October", "November", "December",
]


# ---------------------------------------------------------------------------
# Period labels (India: FY = 1 Apr – 31 Mar; AY = the year after the FY)
# All relative to the generation date, always the PREVIOUS (just-completed) period.
# ---------------------------------------------------------------------------
def month_label(d):
	pm = add_months(getdate(d), -1)
	pm = getdate(pm)
	return f"{MONTHS[pm.month - 1]} {pm.year}"


def fy_quarter_label(d):
	d = getdate(d)
	m = d.month
	# quarter start month for the quarter containing d (FY quarters)
	if 4 <= m <= 6:
		qstart = 4
	elif 7 <= m <= 9:
		qstart = 7
	elif 10 <= m <= 12:
		qstart = 10
	else:  # Jan–Mar
		qstart = 1
	cur_start = datetime.date(d.year, qstart, 1)
	prev_start = getdate(add_months(cur_start, -3))
	prev_end = getdate(add_months(prev_start, 2))
	return f"{MONTHS[prev_start.month - 1]} - {MONTHS[prev_end.month - 1]} {prev_end.year}"


def ay_label(d):
	d = getdate(d)
	fy_start = d.year if d.month >= 4 else d.year - 1
	return f"AY {fy_start}-{str(fy_start + 1)[-2:]}"


def period_label(frequency, d):
	if frequency == "Monthly":
		return month_label(d)
	if frequency == "Quarterly":
		return fy_quarter_label(d)
	if frequency == "Annual":
		return ay_label(d)
	return ""


def advance_date(frequency, d):
	months = {"Monthly": 1, "Quarterly": 3, "Annual": 12}.get(frequency, 1)
	return getdate(add_months(getdate(d), months))


# ---------------------------------------------------------------------------
# Scheduler entry point
# ---------------------------------------------------------------------------
def generate_recurring_charges():
	today_d = getdate(today())
	templates = frappe.get_all("Billable Charge", filters={"is_recurring": 1}, pluck="name")
	for name in templates:
		try:
			_generate_for_template(name, today_d)
		except Exception:
			frappe.log_error(
				title="Billable Expenses: recurring generation failed",
				message=f"{name}\n\n{frappe.get_traceback()}",
			)


def _generate_for_template(name, today_d):
	tpl = frappe.get_doc("Billable Charge", name)
	if not tpl.is_recurring or not tpl.recurring_next_date or not tpl.recurring_frequency:
		return
	if tpl.charge_type == "Expense Recovery":
		return  # Expense Recovery charges are never recurring

	service = frappe.db.get_value("Item", tpl.item, "item_name") or tpl.item
	guard = 0  # catch up on any missed periods, but never loop away

	while getdate(tpl.recurring_next_date) <= today_d and guard < 120:
		guard += 1
		gen_date = getdate(tpl.recurring_next_date)
		if tpl.recurring_end_date and gen_date > getdate(tpl.recurring_end_date):
			break

		label = period_label(tpl.recurring_frequency, gen_date)
		template_text = tpl.recurring_description_template or "{service} for {period}"
		description = template_text.replace("{service}", service).replace("{period}", label)

		already = frappe.db.exists(
			"Billable Charge",
			{
				"source_doctype": "Billable Charge",
				"source_name": tpl.name,
				"description": description,
			},
		)
		if not already:
			status = "Unbilled" if tpl.recurring_mode == "Create automatically" else "Pending Approval"
			child = frappe.get_doc(
				{
					"doctype": "Billable Charge",
					"customer": tpl.customer,
					"charge_type": tpl.charge_type,
					"item": tpl.item,
					"description": description,
					"qty": 1,
					"rate": flt(tpl.rate),
					"charge_date": gen_date,
					"company": tpl.company,
					"cost_center": tpl.cost_center,
					"source_doctype": "Billable Charge",
					"source_name": tpl.name,
					"status": status,
					"is_recurring": 0,
				}
			).insert(ignore_permissions=True)

			if status == "Pending Approval":
				_assign_approvers(child, tpl)

			tpl.db_set("last_generated_on", gen_date)
			tpl.db_set("last_charge", child.name)

		tpl.db_set("recurring_next_date", advance_date(tpl.recurring_frequency, gen_date))
		tpl.reload()


def _assign_approvers(child, tpl):
	users = [r.user for r in (tpl.recurring_approvers or []) if r.user]
	if not users:
		return
	from frappe.desk.form.assign_to import add

	try:
		add(
			{
				"assign_to": users,
				"doctype": "Billable Charge",
				"name": child.name,
				"description": f"Approve recurring billable charge for {child.customer}",
			}
		)
	except Exception:
		frappe.log_error(
			title="Billable Expenses: assign on generate failed",
			message=frappe.get_traceback(),
		)
