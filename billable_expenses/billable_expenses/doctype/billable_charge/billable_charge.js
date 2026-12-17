// Copyright (c) 2026, Billable Expenses Contributors and contributors
// For license information, please see license.txt

frappe.ui.form.on("Billable Charge", {
	refresh(frm) {
		if (frm.is_new()) return;

		// Duplicate for a new period: copies everything, resets status/links, and
		// drops you on a fresh charge with the description ready to edit (e.g. to
		// change "GST services for March 2026" to "...June 2026").
		frm.add_custom_button(__("Duplicate for New Period"), () => {
			const d = frappe.model.copy_doc(frm.doc);
			d.status = "Unbilled";
			d.billed_in_invoice = null;
			d.source_doctype = null;
			d.source_name = null;
			d.receipt = null;
			d.charge_date = frappe.datetime.get_today();
			frappe.set_route("Form", "Billable Charge", d.name).then(() => {
				setTimeout(() => {
					const f = cur_frm && cur_frm.get_field("description");
					if (f && f.$input) f.$input.focus();
				}, 500);
			});
		});
	},

	item(frm) {
		// Convenience: pull the item's default description if none typed yet. Fail-soft.
		if (frm.doc.item && !frm.doc.description) {
			frappe.db.get_value("Item", frm.doc.item, "description").then((r) => {
				if (r && r.message && r.message.description) {
					frm.set_value("description", r.message.description);
				}
			});
		}
	},
});
