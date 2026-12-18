# Billable Expenses for ERPNext

A lightweight **"billable expenses"** feature for ERPNext (v15 / v16) — the kind QuickBooks,
Zoho Books and Xero have, but which ERPNext core does not
([feature request #50532](https://github.com/frappe/erpnext/issues/50532)).

Mark a **cost you paid on a customer's behalf** (MCA fee, registration charge, …) or a
**service you've done but not billed** as billable to that customer. Later, when you make that
customer's Sales Invoice, a cards panel lists everything pending and you add it with one click —
so nothing gets forgotten.

> **Free to use, change and build on — MIT licensed.**

## What it does

- A **Billable Charge** record = one thing to recover from a customer (a service, or an expense
  paid on their behalf, recovered at cost). It can hold a **PDF receipt** as proof.
- An **Expense Recovery** charge (a fee you paid for the client, e.g. a government filing fee)
  also prepares its own **draft Journal Entry**: Dr the expense ledger, Cr the account it was paid
  from (**Paid From** — a bank, cash, or a partner's current account). Leave Paid From blank and the
  draft is a "half entry" that asks for it; ERPNext won't submit it until the payment line is
  added. You check the draft and **Submit** it. The receipt PDF is attached to the entry too.
- The Journal Entry, the charge and the Sales Invoice that recovers it are linked in each
  document's **Connections** tab.
- On a **Sales Invoice**, pick the customer → a **"Billable items for this customer"** panel shows
  each pending charge as a card with **Add** / **Add all**. Added lines are normal invoice items,
  so GST/tax is applied from each item's own tax template (nothing hardcoded).
- On **submit**, the pulled charges are marked **Billed** (and can't be pulled again); on
  **cancel**, they're released back to Unbilled.
- Report **"Unbilled Billable Charges by Customer"** is your don't-forget list.

## Design goals (why it's safe to install)

- **No ERPNext core files are touched.** It only uses stable, public extension points: custom
  fields (created programmatically, idempotently), `doc_events`, a form script, and one
  whitelisted method.
- All custom fields are `custom_`-prefixed and removed on uninstall — nothing is left behind.
- Every event handler is wrapped so a bug here can **never** block a Sales Invoice or Journal Entry.
- No GL accounts are auto-created (charts differ per company) — you map accounts via each item's
  own income account, exactly as normal ERPNext billing already works.

## Install

```bash
# on your bench
bench get-app https://github.com/ItsARG/Erpnext_Billables.git --branch main
bench --site your-site.local install-app billable_expenses
bench --site your-site.local migrate
bench build --app billable_expenses
```

## Configure

1. Create (or reuse) the income account each recovery item should post to — e.g. an
   "Reimbursable Expenses" / "MCA Fees" income ledger — and set it as the **Default Income Account**
   on the relevant Items. (The app does not create accounts for you.)
2. For Expense Recovery, give each recovery item an expense ledger (Item → Item Defaults →
   Default Expense Account), or the app falls back to the item's income account when that is an
   expense-type ledger. Recovering with the same item then nets the expense to zero.
3. **Billable Expenses Settings → Extra Paid From Accounts:** add any non-bank accounts that may pay
   a fee, e.g. partners' current accounts. Every Bank and Cash account is offered automatically.

## Use

- **Service to bill later:** New → **Billable Charge**, type *Service*, pick the customer, item,
  amount, description.
- **Expense paid on a client's behalf:** New → **Billable Charge**, type *Expense Recovery*, pick
  the customer and item, the amount, **Paid From**, attach the receipt PDF, Save → open the draft
  Journal Entry it prepared and **Submit**. (Expense Recovery charges cannot be recurring.)
- **Billing:** open a new Sales Invoice, pick the customer, use the **Billable items** panel to
  Add / Add all, then submit as usual.

## Recurring charges

A **Service** charge can repeat itself. Turn on the **Recurring** switch and set:
- **Frequency** (Monthly / Quarterly / Annual); each period is charged at the charge's own Rate
- **Start Date** (first generation) and optional **End Date**
- **Mode**: *Ask for approval* (approvers are notified and must click **Approve** each period) or
  *Create automatically*
- **Description Template**, e.g. `{service} for {period}` — `{service}` = item name, `{period}` is
  filled automatically (previous month / previous financial-year quarter / previous Assessment Year,
  India FY = Apr–Mar)
- **Approvers** — the users who are assigned to and can approve each generated charge

A daily scheduler creates the period's charge in arrears. In *Ask for approval* mode it's created
as **Pending Approval** and assigned to the approvers; opening it shows **Approve** / **Reject**.

**Notifications:** generated pending charges use Frappe's standard assignment, so approvers get an
in-app notification. To also receive **WhatsApp** or email, add your own standard **Notification**
rule (Billable Charge, condition `status == "Pending Approval"`). **Email delivery from this app is
untested — enable at your own risk.**

## Uninstall (clean)

```bash
bench --site your-site.local uninstall-app billable_expenses
```

Custom fields are removed automatically; your invoices keep whatever lines were already added.

## Compatibility

Frappe/ERPNext **v15 and v16**. Tested against v16. On a major ERPNext upgrade, run
`bench migrate` (re-syncs the custom fields) and re-run the test suite:

```bash
bench --site your-site.local run-tests --app billable_expenses
```

## License

MIT — see [license.txt](license.txt). Use it, fork it, take any part of it.
