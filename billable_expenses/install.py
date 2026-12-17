# Copyright (c) 2026, Billable Expenses Contributors and contributors
# For license information, please see license.txt

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

from billable_expenses.custom_fields import CUSTOM_FIELDS


def after_install():
	_sync_custom_fields()


def after_migrate():
	# Idempotent: keeps the custom fields in step with the shipped definitions
	# on every `bench migrate`, including after an ERPNext upgrade.
	_sync_custom_fields()


def _sync_custom_fields():
	create_custom_fields(CUSTOM_FIELDS, ignore_validate=True)


def before_uninstall():
	"""Remove this app's custom fields so uninstall leaves core DocTypes clean."""
	for doctype, fields in CUSTOM_FIELDS.items():
		for field in fields:
			name = f"{doctype}-{field['fieldname']}"
			if frappe.db.exists("Custom Field", name):
				frappe.delete_doc("Custom Field", name, ignore_permissions=True, force=True)
	frappe.db.commit()
