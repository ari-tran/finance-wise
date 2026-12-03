# Database

PostgreSQL database for FinanceWise. Users can type in their money data, or import it from a bank with Plaid (Sandbox mode, fake banks only).

## Files

| File | What it does |
|---|---|
| `schema.sql` | Builds all tables, triggers, and the summary view. Running it again **erases all data**. |
| `plaid.sql` | The bank connection table and columns. `schema.sql` runs it at the end. It only adds things, so it is also safe on a database that already has data. |
| `seed.sql` | One demo user (demo@ufl.edu) with accounts, bills, transactions, and saved items. |
| `queries.sql` | The main queries the backend runs, for reference. |
| `delete_bank_data.sql` | Removes every connected bank and everything imported from it. Typed-in data stays. |
| `plaid_custom_user.json` | The fake bank data for the Plaid test user `custom_demo3`. |

## Setup

```bash
createdb -U postgres finance_assistant
psql -U postgres -d finance_assistant -f schema.sql
psql -U postgres -d finance_assistant -f seed.sql
```

Check it worked:

```bash
psql -U postgres -d finance_assistant -c "SELECT * FROM user_financial_summary;"
```

## Tables

- **users** – login info, monthly income, and `savings_floor` (money the user never wants to touch).
- **accounts** – checking, savings, credit, and cash. Money owed (credit cards, loans) is stored as a negative balance.
- **bills** – things that must be paid every month, like rent and phone.
- **transactions** – every money movement. `kind` is `income` (positive), `bill` (negative), or `spending` (negative). The database blocks the wrong sign.
- **saved_items** – items from the purchase form. Status goes `wanted` → `saving` → `purchased`, or `removed` (hidden, not erased).
- **purchase_checks** – every "Can I afford this?" answer, with the numbers used at the time.
- **plaid_items** – one row per connected bank. `access_token` is the backend's key to that bank and is never sent to the browser. `sync_cursor` is a bookmark so each import only gets new transactions.
- **user_financial_summary** (a view) – one row per user with income, savings, monthly bills, average other spending, and this month's unpaid bills.

## How the numbers fit together

Bills and other spending are kept apart, so nothing is counted twice:

```
left over each month = income − monthly bills − other spending
spare savings        = savings − savings floor − bills not paid yet this month
```

Credit card balances are not counted as savings, because that money is owed.

## Bank data

- Plaid uses positive = money out. We use negative = money out, so the backend flips the sign.
- Transfers between your own accounts and credit card payments are skipped. The card purchases are already counted.
- Pending transactions are skipped until Plaid sends the final version.
- Importing again never makes copies: rows are matched on `plaid_account_id` and `plaid_transaction_id`.
- In Sandbox, a user can connect only one bank, because every fake bank sends the same data.
