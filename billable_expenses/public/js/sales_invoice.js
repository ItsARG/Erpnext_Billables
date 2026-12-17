// Copyright (c) 2026, Billable Expenses Contributors and contributors
// For license information, please see license.txt
//
// "Billable Items for this customer" — a QuickBooks-style panel docked to the
// right of the Sales Invoice. Lists the customer's un-billed Billable Charges as
// cards with Add / Add all; a card disappears as soon as it is added. Everything
// is wrapped so a failure here can never break the Sales Invoice form.

frappe.ui.form.on("Sales Invoice", {
	refresh(frm) {
		be_safe(() => be_setup(frm));
	},
	customer(frm) {
		be_safe(() => be_setup(frm));
	},
	onload(frm) {
		// remove the panel if the user navigates away from a Sales Invoice
		if (!frappe.be_router_hooked) {
			frappe.be_router_hooked = true;
			frappe.router.on("change", () => {
				const r = frappe.get_route() || [];
				if (!(r[0] === "Form" && r[1] === "Sales Invoice")) be_remove_panel();
			});
		}
	},
});

function be_safe(fn) {
	try {
		fn();
	} catch (e) {
		console.warn("[billable_expenses] panel error:", e);
	}
}

function be_setup(frm) {
	// fallback menu button — the feature never depends solely on the panel
	frm.add_custom_button(
		__("Get Billable Items"),
		() => be_fetch(frm),
		__("Billable")
	);

	if (!frm.doc.customer || frm.doc.docstatus !== 0) {
		be_remove_panel();
		return;
	}
	be_fetch(frm);
}

function be_fetch(frm) {
	if (!frm.doc.customer) {
		frappe.msgprint(__("Select a customer first."));
		return;
	}
	frappe.call({
		method: "billable_expenses.api.get_billable_charges",
		args: { customer: frm.doc.customer, company: frm.doc.company },
		callback(r) {
			be_safe(() => be_render(frm, (r && r.message) || []));
		},
	});
}

function be_panel_el() {
	let el = document.getElementById("billable-expenses-panel");
	if (!el) {
		el = document.createElement("div");
		el.id = "billable-expenses-panel";
		el.style.cssText = [
			"position:fixed",
			"top:80px",
			"right:16px",
			"width:300px",
			"max-height:calc(100vh - 110px)",
			"overflow-y:auto",
			"z-index:4",
			"background:var(--card-bg, #fff)",
			"border:1px solid var(--border-color)",
			"border-radius:10px",
			"box-shadow:0 4px 16px rgba(0,0,0,0.12)",
			"padding:12px",
		].join(";");
		document.body.appendChild(el);
	}
	return el;
}

function be_remove_panel() {
	const el = document.getElementById("billable-expenses-panel");
	if (el) el.remove();
}

function be_render(frm, charges) {
	const added = new Set(
		(frm.doc.items || []).map((d) => d.custom_billable_charge).filter(Boolean)
	);
	const pending = charges.filter((c) => !added.has(c.name));

	if (!pending.length) {
		be_remove_panel();
		return;
	}

	const el = be_panel_el();
	el.innerHTML = "";

	const head = $(`
		<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;gap:8px;">
			<strong style="font-size:13px;">${__("Billable items for this customer")}</strong>
			<div>
				<button class="btn btn-xs btn-primary be-add-all">${__("Add all")}</button>
				<button class="btn btn-xs btn-default be-close" title="${__("Close")}">&times;</button>
			</div>
		</div>
	`);
	$(el).append(head);
	const $cards = $('<div class="be-cards"></div>');
	$(el).append($cards);

	pending.forEach((c) => {
		const amount = format_currency(c.amount, frm.doc.currency);
		const itemName = frappe.utils.escape_html(c.item_name || c.item || "");
		const desc = frappe.utils.escape_html(c.description || "");
		const date = c.charge_date ? frappe.datetime.str_to_user(c.charge_date) : "";
		const $card = $(`
			<div class="be-card" data-charge="${frappe.utils.escape_html(c.name)}"
				style="border:1px solid var(--border-color);border-radius:8px;padding:9px;margin-bottom:8px;">
				<div style="display:flex;justify-content:space-between;gap:8px;align-items:flex-start;">
					<div class="be-card-body" style="min-width:0;cursor:pointer;" title="${__(
						"Open this billable charge"
					)}">
						<div style="font-weight:600;">${amount}
							<span class="text-muted" style="font-weight:400;font-size:11px;">· ${frappe.utils.escape_html(
								c.charge_type || ""
							)}</span>
						</div>
						<div style="font-weight:600;font-size:12px;">${itemName}</div>
						${desc ? `<div class="text-muted" style="font-size:12px;white-space:normal;">${desc}</div>` : ""}
						<div class="text-muted" style="font-size:11px;">${date}</div>
					</div>
					<button class="btn btn-xs btn-default be-add">${__("Add")}</button>
				</div>
			</div>
		`);
		// click the card body → open the Billable Charge in a NEW tab (keeps this draft)
		$card.find(".be-card-body").on("click", () => {
			window.open("/app/billable-charge/" + encodeURIComponent(c.name), "_blank");
		});
		$card.find(".be-add").on("click", () => {
			$card.remove(); // vanish immediately
			be_add(frm, c).then(() => {
				be_remove_empty_rows(frm);
				frm.refresh_field("items");
				if (!$cards.find(".be-card").length) be_remove_panel();
			});
		});
		$cards.append($card);
	});

	head.find(".be-close").on("click", be_remove_panel);
	head.find(".be-add-all").on("click", () => {
		el.querySelectorAll(".be-card").forEach((n) => (n.style.opacity = "0.4"));
		be_add_all(frm, pending);
	});
}

async function be_add_all(frm, charges) {
	for (const c of charges) {
		// eslint-disable-next-line no-await-in-loop
		await be_add(frm, c);
	}
	be_remove_empty_rows(frm);
	frm.refresh_field("items");
	be_remove_panel();
	be_fetch(frm); // refresh in case new charges exist
}

function be_add(frm, charge) {
	return new Promise((resolve) => {
		if (
			(frm.doc.items || []).some((d) => d.custom_billable_charge === charge.name)
		) {
			resolve();
			return;
		}
		const row = frm.add_child("items", { item_code: charge.item });
		const done = () => {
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
			Promise.resolve(
				frappe.model.set_value(
					row.doctype,
					row.name,
					"custom_billable_charge",
					charge.name
				)
			).then(resolve);
		};
		const p = frm.script_manager.trigger("item_code", row.doctype, row.name);
		if (p && p.then) {
			p.then(done);
		} else {
			done();
		}
	});
}

function be_remove_empty_rows(frm) {
	const grid = frm.fields_dict.items && frm.fields_dict.items.grid;
	if (!grid) return;
	(frm.doc.items || []).slice().forEach((row) => {
		if (!row.item_code) {
			const gr = grid.grid_rows_by_docname && grid.grid_rows_by_docname[row.name];
			if (gr && gr.remove) gr.remove();
		}
	});
	frm.refresh_field("items");
}
