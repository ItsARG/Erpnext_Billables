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

// Banner showing where the expense Journal Entry stands.
function be_expense_banner(frm) {
	if (frm.doc.charge_type !== "Expense Recovery" || !frm.doc.expense_entry) return;
	const je = frm.doc.expense_entry;
	frappe.db.get_value("Journal Entry", je, "docstatus").then((r) => {
		const ds = r && r.message ? r.message.docstatus : null;
		const link = `<a href="/app/journal-entry/${encodeURIComponent(je)}">${je}</a>`;
		if (ds === 1) {
			frm.set_intro(__("Expense booked in Journal Entry {0}.", [link]), "green");
		} else if (ds === 0 && !frm.doc.paid_from) {
			frm.set_intro(__("Draft Journal Entry {0} — add how it was paid (Paid From), then Submit.", [link]), "orange");
		} else if (ds === 0) {
			frm.set_intro(__("Draft Journal Entry {0} — check it and Submit to book the expense.", [link]), "blue");
		}
	});
	frm.add_custom_button(__("Open Journal Entry"), () =>
		frappe.set_route("Form", "Journal Entry", je)
	);
}

function be_fill_expense_account(frm) {
	if (frm.doc.charge_type !== "Expense Recovery" || !frm.doc.item || !frm.doc.company) return;
	if (frm.doc.expense_account) return;
	frappe.call({
		method: "billable_expenses.api.default_expense_account",
		args: { item: frm.doc.item, company: frm.doc.company },
		callback(r) {
			if (r && r.message) frm.set_value("expense_account", r.message);
		},
	});
}

frappe.ui.form.on("Billable Charge", {
	setup(frm) {
		// Paid From: company's bank/cash accounts + Settings extra list
		frm.set_query("paid_from", () => ({
			query: "billable_expenses.api.paid_from_query",
			filters: { company: frm.doc.company },
		}));
		frm.set_query("expense_account", () => ({
			filters: { company: frm.doc.company, root_type: "Expense", is_group: 0 },
		}));
	},

	charge_type(frm) {
		// Expense Recovery can never be recurring
		if (frm.doc.charge_type === "Expense Recovery" && frm.doc.is_recurring) {
			frm.set_value("is_recurring", 0);
		}
		be_fill_expense_account(frm);
	},

	refresh(frm) {
		be_inject_switch_css();
		be_render_switch(frm);
		if (frm.is_new()) return;
		be_expense_banner(frm);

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
		be_fill_expense_account(frm);
		if (frm.doc.item && !frm.doc.description) {
			frappe.db.get_value("Item", frm.doc.item, "description").then((r) => {
				if (r && r.message && r.message.description) {
					frm.set_value("description", r.message.description);
				}
			});
		}
	},
});
