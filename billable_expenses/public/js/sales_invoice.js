// Copyright (c) 2026, Billable Expenses Contributors and contributors
// For license information, please see license.txt
//
// "Billable Items for this customer" — a QuickBooks-style cards panel on the
// Sales Invoice. Lists this customer's un-billed Billable Charges as cards with
// Add / Add all. Everything is wrapped so a failure here can never break the
// Sales Invoice form.

frappe.ui.form.on("Sales Invoice", {
	refresh(frm) {
		billable_expenses_safe(() => billable_expenses_setup(frm));
	},
	customer(frm) {
		billable_expenses_safe(() => billable_expenses_setup(frm));
	},
});

function billable_expenses_safe(fn) {
	try {
		fn();
	} catch (e) {
		// Never let this feature block the form.
		console.warn("[billable_expenses] panel error:", e);
	}
}

function billable_expenses_setup(frm) {
	// Fallback button — always present, so the feature never depends solely on the panel.
	frm.add_custom_button(
		__("Get Billable Items"),
		() => billable_expenses_fetch(frm),
		__("Billable")
	);

	const field = frm.fields_dict && frm.fields_dict.custom_billable_charges_html;
	if (!field || !field.$wrapper) return;

	if (!frm.doc.customer || frm.doc.docstatus !== 0) {
		field.$wrapper.empty();
		return;
	}
	billable_expenses_fetch(frm);
}

function billable_expenses_fetch(frm) {
	if (!frm.doc.customer) {
		frappe.msgprint(__("Select a customer first."));
		return;
	}
	frappe.call({
		method: "billable_expenses.api.get_billable_charges",
		args: { customer: frm.doc.customer, company: frm.doc.company },
		callback(r) {
			billable_expenses_safe(() =>
				billable_expenses_render(frm, (r && r.message) || [])
			);
		},
	});
}

function billable_expenses_render(frm, charges) {
	const field = frm.fields_dict && frm.fields_dict.custom_billable_charges_html;
	if (!field || !field.$wrapper) return;
	const $w = field.$wrapper;
	$w.empty();

	// Hide anything already added to this invoice.
	const added = new Set(
		(frm.doc.items || []).map((d) => d.custom_billable_charge).filter(Boolean)
	);
	const pending = charges.filter((c) => !added.has(c.name));

	if (!pending.length) {
		$w.html(
			`<div class="text-muted" style="padding:8px 0;">${__(
				"No un-billed billable items for this customer."
			)}</div>`
		);
		return;
	}

	const $panel = $(`
		<div class="billable-expenses-panel" style="border:1px solid var(--border-color);border-radius:8px;padding:10px;">
			<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
				<strong>${__("Billable items for this customer")}</strong>
				<button class="btn btn-xs btn-primary be-add-all">${__("Add all")}</button>
			</div>
			<div class="be-cards"></div>
		</div>
	`);
	const $cards = $panel.find(".be-cards");

	pending.forEach((c) => {
		const amount = format_currency(c.amount, frm.doc.currency);
		const desc = frappe.utils.escape_html(c.description || c.item || "");
		const date = c.charge_date ? frappe.datetime.str_to_user(c.charge_date) : "";
		const $card = $(`
			<div class="be-card" style="border:1px solid var(--border-color);border-radius:6px;padding:8px;margin-bottom:6px;display:flex;justify-content:space-between;align-items:center;gap:8px;">
				<div style="min-width:0;">
					<div style="font-weight:600;">${amount} <span class="text-muted" style="font-weight:400;">· ${frappe.utils.escape_html(
						c.charge_type || ""
					)}</span></div>
					<div class="text-muted" style="white-space:normal;">${desc}</div>
					<div class="text-muted" style="font-size:11px;">${date}</div>
				</div>
				<button class="btn btn-xs btn-default be-add">${__("Add")}</button>
			</div>
		`);
		$card.find(".be-add").on("click", () => {
			billable_expenses_add(frm, c);
		});
		$cards.append($card);
	});

	$panel.find(".be-add-all").on("click", () => {
		pending.forEach((c) => billable_expenses_add(frm, c, true));
		frm.refresh_field("items");
		billable_expenses_fetch(frm);
	});

	$w.append($panel);
}

function billable_expenses_add(frm, charge, bulk) {
	// Guard against double-add.
	const exists = (frm.doc.items || []).some(
		(d) => d.custom_billable_charge === charge.name
	);
	if (exists) {
		if (!bulk) frappe.show_alert(__("Already added"));
		return;
	}

	const row = frm.add_child("items", { item_code: charge.item });
	frm.refresh_field("items");

	// Trigger ERPNext's standard item_code handler so taxes / income account /
	// Item Tax Template load, THEN overwrite with our cost values so GST is
	// applied from the item (none for a non-GST company) while the rate stays at cost.
	const after = () => {
		frappe.model.set_value(row.doctype, row.name, "qty", charge.qty || 1);
		frappe.model.set_value(row.doctype, row.name, "rate", charge.rate || 0);
		if (charge.description) {
			frappe.model.set_value(
				row.doctype,
				row.name,
				"description",
				charge.description
			);
		}
		frappe.model.set_value(
			row.doctype,
			row.name,
			"custom_billable_charge",
			charge.name
		);
		if (!bulk) {
			frm.refresh_field("items");
			billable_expenses_fetch(frm);
		}
	};

	const p = frm.script_manager.trigger("item_code", row.doctype, row.name);
	if (p && p.then) {
		p.then(after);
	} else {
		after();
	}
}
