-- =============================================================
-- Financial Decision Assistant - Plaid bank connection
-- Run with:  psql -U postgres -d finance_assistant -f plaid.sql
-- Safe to run on your current database: it only ADDS things.
-- It does not erase any data. Running it twice is also fine.
-- (schema.sql runs this same code at the end for fresh builds.)
-- =============================================================


-- -------------------------------------------------------------
-- PLAID_ITEMS: one row per bank the user connects.
-- Plaid calls a bank connection an "Item".
-- access_token is the key that lets OUR backend read that bank.
-- It must never be sent to the browser.
-- (This project only uses the free Sandbox with fake banks. A
-- real app would also encrypt this column.)
-- -------------------------------------------------------------
CREATE TABLE IF NOT EXISTS plaid_items (
    id                SERIAL PRIMARY KEY,
    user_id           INT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    plaid_item_id     VARCHAR(100) NOT NULL UNIQUE,   -- Plaid's id for this bank link
    access_token      VARCHAR(200) NOT NULL,
    institution_name  VARCHAR(150),                   -- e.g. "First Platypus Bank"
    -- Bookmark for /transactions/sync, so each import only gets
    -- NEW transactions. NULL means "never imported yet".
    sync_cursor       TEXT,
    last_synced_at    TIMESTAMPTZ,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_plaid_items_user ON plaid_items(user_id);

DROP TRIGGER IF EXISTS trg_plaid_items_updated ON plaid_items;
CREATE TRIGGER trg_plaid_items_updated BEFORE UPDATE ON plaid_items
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();


-- -------------------------------------------------------------
-- ACCOUNTS: remember which Plaid account a row came from,
-- so importing again UPDATES the balance instead of making a copy.
-- Typed-in accounts keep these columns empty (NULL).
-- -------------------------------------------------------------
ALTER TABLE accounts
    ADD COLUMN IF NOT EXISTS plaid_item_id    INT REFERENCES plaid_items(id) ON DELETE SET NULL,
    ADD COLUMN IF NOT EXISTS plaid_account_id VARCHAR(100) UNIQUE;


-- -------------------------------------------------------------
-- TRANSACTIONS: same idea. Plaid's id stops the same purchase
-- from being saved twice. source = 'import' for these rows.
-- -------------------------------------------------------------
ALTER TABLE transactions
    ADD COLUMN IF NOT EXISTS plaid_transaction_id VARCHAR(100) UNIQUE;
