// Copyright (c) 2026, Billable Expenses Contributors and contributors
// For license information, please see license.txt

frappe.listview_settings["Billable Charge"] = {
	add_fields: ["is_recurring"],

	formatters: {
		// Show the Recurring column as a green pill (instead of a plain tick).
		is_recurring(value) {
			if (!value) return "";
			return `<span style="display:inline-block;padding:1px 10px;border-radius:999px;
				background:#22c55e;color:#fff;font-size:11px;font-weight:600;line-height:17px;
				white-space:nowrap;">Recurring</span>`;
		},
	},

	onload() {
		// Render the "Recurring" standard-filter checkbox as a green/grey toggle switch.
		if (document.getElementById("be-filter-toggle-css")) return;
		const style = document.createElement("style");
		style.id = "be-filter-toggle-css";
		style.textContent = `
		.standard-filter-section [data-fieldname="is_recurring"] input[type="checkbox"]{
			-webkit-appearance:none;appearance:none;width:40px;height:22px;border-radius:22px;
			background:#c4c7cc;position:relative;cursor:pointer;transition:background .15s;
			margin:0 8px 0 0;vertical-align:middle;outline:none;border:none;flex:0 0 auto;}
		.standard-filter-section [data-fieldname="is_recurring"] input[type="checkbox"]::after{
			content:"";position:absolute;top:3px;left:3px;width:16px;height:16px;border-radius:50%;
			background:#fff;box-shadow:0 1px 2px rgba(0,0,0,.3);transition:transform .15s;}
		.standard-filter-section [data-fieldname="is_recurring"] input[type="checkbox"]:checked{background:#22c55e;}
		.standard-filter-section [data-fieldname="is_recurring"] input[type="checkbox"]:checked::after{transform:translateX(18px);}
		.standard-filter-section [data-fieldname="is_recurring"] .checkbox label{display:flex;align-items:center;}
		`;
		document.head.appendChild(style);
	},
};
