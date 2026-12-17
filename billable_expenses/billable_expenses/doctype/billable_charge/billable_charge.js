// Copyright (c) 2026, Billable Expenses Contributors and contributors
// For license information, please see license.txt

frappe.ui.form.on("Billable Charge", {
	item(frm) {
		// Convenience: when an item is picked, pull its default description if the
		// user hasn't typed one. Fail-soft — never block the form.
		if (frm.doc.item && !frm.doc.description) {
			frappe.db.get_value("Item", frm.doc.item, "description").then((r) => {
				if (r && r.message && r.message.description) {
					frm.set_value("description", r.message.description);
				}
			});
		}
	},
});
