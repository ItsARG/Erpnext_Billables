app_name = "billable_expenses"
app_title = "Billable Expenses"
app_publisher = "Billable Expenses Contributors"
app_description = (
    "Mark a cost or service as billable to a customer, then pull it into that "
    "customer's later Sales Invoice. A lightweight 'billable expenses' feature for ERPNext."
)
app_email = "noreply@example.com"
app_license = "mit"

# This app extends ERPNext (Sales Invoice, Journal Entry, Customer, Item).
required_apps = ["erpnext"]

# ---------------------------------------------------------------------------
# Custom fields are created programmatically (idempotent) on install and on
# every migrate, and removed on uninstall. This never edits core DocTypes and
# is the same approach ERPNext/India Compliance use. See install.py.
# ---------------------------------------------------------------------------
after_install = "billable_expenses.install.after_install"
after_migrate = "billable_expenses.install.after_migrate"
before_uninstall = "billable_expenses.install.before_uninstall"

# ---------------------------------------------------------------------------
# Form scripts (the "billable items" cards panel lives here).
# ---------------------------------------------------------------------------
doctype_js = {"Sales Invoice": "public/js/sales_invoice.js"}

# Show linked Billable Charges in the Sales Invoice / Journal Entry "Connections" tabs.
override_doctype_dashboards = {
    "Sales Invoice": "billable_expenses.overrides.sales_invoice_dashboard.get_dashboard_data",
    "Journal Entry": "billable_expenses.overrides.journal_entry_dashboard.get_dashboard_data",
}

# Daily generation of recurring Billable Charges (see tasks.py).
scheduler_events = {
    "daily": [
        "billable_expenses.tasks.generate_recurring_charges",
    ],
}

# ---------------------------------------------------------------------------
# Document events. Every handler is wrapped in try/except internally so this
# app can NEVER block a Sales Invoice or Journal Entry from being saved.
# ---------------------------------------------------------------------------
doc_events = {
    "Journal Entry": {
        "on_submit": "billable_expenses.events.journal_entry.on_submit",
        "on_cancel": "billable_expenses.events.journal_entry.on_cancel",
    },
    "Sales Invoice": {
        "on_submit": "billable_expenses.events.sales_invoice.on_submit",
        "on_cancel": "billable_expenses.events.sales_invoice.on_cancel",
    },
}
