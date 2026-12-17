// Copyright (c) 2026, Billable Expenses Contributors and contributors
// For license information, please see license.txt

// Render the "Make this a recurring charge" checkbox as a green/grey toggle switch.
function be_inject_toggle_css() {
	if (document.getElementById("be-toggle-css")) return;
	const css = `
	[data-fieldname="is_recurring"] .checkbox input[type="checkbox"]{
		-webkit-appearance:none;appearance:none;width:40px;height:22px;border-radius:22px;
		background:#b5b9c0;position:relative;cursor:pointer;transition:background .2s;vertical-align:middle;margin:0 8px 0 0;outline:none;border:none;flex:0 0 auto;}
	[data-fieldname="is_recurring"] .checkbox input[type="checkbox"]::after{
		content:"";position:absolute;top:2px;left:2px;width:18px;height:18px;border-radius:50%;
		background:#fff;transition:transform .2s;box-shadow:0 1px 2px rgba(0,0,0,.3);}
	[data-fieldname="is_recurring"] .checkbox input[type="checkbox"]:checked{background:#22c55e;}
	[data-fieldname="is_recurring"] .checkbox input[type="checkbox"]:checked::after{transform:translateX(18px);}
	[data-fieldname="is_recurring"] .checkbox label{display:flex;align-items:center;}
	`;
	const style = document.createElement("style");
	style.id = "be-toggle-css";
	style.textContent = css;
	document.head.appendChild(style);
}

frappe.ui.form.on("Billable Charge", {
	refresh(frm) {
		be_inject_toggle_css();
		if (frm.is_new()) return;

		// Approve / Reject a pending recurring charge
		if (frm.doc.status === "Pending Approval") {
			frm
				.add_custom_button(__("Approve"), () => {
					frm.call("approve").then(() => frm.reload_doc());
				})
				.addClass("btn-primary");
			frm.add_custom_button(__("Reject"), () => {
				frappe.confirm(__("Reject this billable charge?"), () => {
					frm.call("reject").then(() => frm.reload_doc());
				});
			});
		}

		// Duplicate for a new period: copies everything, resets status/links, and
		// drops you on a fresh charge with the description ready to edit.
		frm.add_custom_button(__("Duplicate for New Period"), () => {
			const d = frappe.model.copy_doc(frm.doc);
			d.status = "Unbilled";
			d.billed_in_invoice = null;
			d.source_doctype = null;
			d.source_name = null;
			d.receipt = null;
			d.is_recurring = 0;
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
