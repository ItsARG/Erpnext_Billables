// Copyright (c) 2026, Billable Expenses Contributors and contributors
// For license information, please see license.txt

function be_inject_switch_css() {
	if (document.getElementById("be-switch-css")) return;
	const style = document.createElement("style");
	style.id = "be-switch-css";
	style.textContent = `
	[data-fieldname="is_recurring"] .checkbox .input-area{display:none !important;}
	.be-switch{display:inline-block;width:42px;height:24px;border-radius:24px;background:#c4c7cc;
		position:relative;cursor:pointer;vertical-align:middle;margin-right:10px;transition:background .15s;flex:0 0 auto;}
	.be-switch .be-knob{position:absolute;top:3px;left:3px;width:18px;height:18px;border-radius:50%;
		background:#fff;box-shadow:0 1px 2px rgba(0,0,0,.35);transition:transform .15s;}
	.be-switch.on{background:#22c55e;}
	.be-switch.on .be-knob{transform:translateX(18px);}
	[data-fieldname="is_recurring"] .checkbox label{display:flex;align-items:center;}
	`;
	document.head.appendChild(style);
}

// Render the is_recurring checkbox as a green/grey toggle switch.
function be_render_switch(frm) {
	const f = frm.fields_dict.is_recurring;
	if (!f || !f.$wrapper) return;
	const $label = f.$wrapper.find(".checkbox label").first();
	if (!$label.length) return;
	let $sw = $label.find(".be-switch");
	if (!$sw.length) {
		$sw = $('<span class="be-switch"><span class="be-knob"></span></span>');
		$sw.on("click", (e) => {
			e.preventDefault();
			e.stopPropagation();
			if (frm.doc.docstatus !== 0 && false) return;
			frm.set_value("is_recurring", frm.doc.is_recurring ? 0 : 1);
		});
		$label.prepend($sw);
	}
	$sw.toggleClass("on", !!frm.doc.is_recurring);
}

frappe.ui.form.on("Billable Charge", {
	refresh(frm) {
		be_inject_switch_css();
		be_render_switch(frm);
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

		// Duplicate for a new period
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
					const fl = cur_frm && cur_frm.get_field("description");
					if (fl && fl.$input) fl.$input.focus();
				}, 500);
			});
		});
	},

	is_recurring(frm) {
		be_render_switch(frm);
	},

	item(frm) {
		if (frm.doc.item && !frm.doc.description) {
			frappe.db.get_value("Item", frm.doc.item, "description").then((r) => {
				if (r && r.message && r.message.description) {
					frm.set_value("description", r.message.description);
				}
			});
		}
	},
});
