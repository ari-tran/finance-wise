-- =============================================================
-- Deletes ALL connected banks, for every user, with every account
-- and transaction they imported. Typed-in data (like the demo
-- user's accounts and bills) is not touched.
-- This cannot be undone.
-- Run with:  psql -U postgres -d finance_assistant -f delete_bank_data.sql
-- =============================================================

BEGIN;

-- Imported transactions, plus anything else saved on an imported account.
DELETE FROM transactions
WHERE plaid_transaction_id IS NOT NULL
   OR account_id IN (SELECT id FROM accounts WHERE plaid_account_id IS NOT NULL OR plaid_item_id IS NOT NULL);

-- Imported accounts.
DELETE FROM accounts
WHERE plaid_account_id IS NOT NULL OR plaid_item_id IS NOT NULL;

-- The bank connections.
DELETE FROM plaid_items;

COMMIT;

-- Check: all three should be 0.
SELECT
    (SELECT COUNT(*) FROM plaid_items)                                     AS banks_left,
    (SELECT COUNT(*) FROM accounts WHERE plaid_account_id IS NOT NULL)     AS bank_accounts_left,
    (SELECT COUNT(*) FROM transactions WHERE plaid_transaction_id IS NOT NULL) AS bank_transactions_left;
