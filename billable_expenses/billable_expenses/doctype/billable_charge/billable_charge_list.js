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
};
