// Copyright (c) 2026, Billable Expenses Contributors and contributors
// For license information, please see license.txt

// Same iPhone-style switch as the Billable Charge form (billable_charge.js).
// Kept identical (same style id) so whichever page loads first injects it.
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

// Turn the "Recurring" filter checkbox in the filter bar into the switch.
function be_setup_filter_switch(listview) {
	const field = listview.page && listview.page.fields_dict && listview.page.fields_dict.is_recurring;
	if (!field || !field.$wrapper) return false;
	const $label = field.$wrapper.find(".checkbox label").first();
	if (!$label.length) return false;

	let $sw = $label.find(".be-switch");
	if (!$sw.length) {
		$sw = $('<span class="be-switch"><span class="be-knob"></span></span>');
		$sw.on("click", (e) => {
			e.preventDefault();
			e.stopPropagation();
			field.set_value(field.get_value() ? 0 : 1);
		});
		$label.prepend($sw);
		// keep the switch in step if the filter is changed or cleared elsewhere
		field.$input && field.$input.on("change", () => $sw.toggleClass("on", !!field.get_value()));
	}
	$sw.toggleClass("on", !!field.get_value());
	return true;
}

frappe.listview_settings["Billable Charge"] = {
	add_fields: ["is_recurring"],

	formatters: {
		// Recurring column: green "on" switch for recurring rows, blank otherwise.
		is_recurring(value) {
			if (!value) return "";
			return `<span class="be-switch on" style="cursor:default;margin-right:0;"><span class="be-knob"></span></span>`;
		},
	},

	onload(listview) {
		be_inject_switch_css();
		// standard filters may render a moment after onload
		let tries = 0;
		const t = setInterval(() => {
			if (be_setup_filter_switch(listview) || ++tries > 20) clearInterval(t);
		}, 150);
	},

	refresh(listview) {
		be_inject_switch_css();
		be_setup_filter_switch(listview);
	},
};
