-- =============================================================
-- Financial Decision Assistant - PostgreSQL schema
-- Run with:  psql -d finance_assistant -f schema.sql
-- Safe to re-run: it drops and rebuilds everything.
-- =============================================================

DROP TABLE IF EXISTS purchase_checks CASCADE;
DROP TABLE IF EXISTS saved_items     CASCADE;
DROP TABLE IF EXISTS bills           CASCADE;
DROP TABLE IF EXISTS transactions    CASCADE;
DROP TABLE IF EXISTS accounts        CASCADE;
DROP TABLE IF EXISTS plaid_items     CASCADE;
DROP TABLE IF EXISTS users           CASCADE;
DROP FUNCTION IF EXISTS set_updated_at() CASCADE;

-- Keeps the updated_at column current on every UPDATE.
CREATE FUNCTION set_updated_at() RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;


-- -------------------------------------------------------------
-- USERS: one row per person using the site.
-- -------------------------------------------------------------
CREATE TABLE users (
    id                SERIAL PRIMARY KEY,
    email             VARCHAR(255) NOT NULL UNIQUE,
    password_hash     VARCHAR(255) NOT NULL,          -- never store plain passwords
    display_name      VARCHAR(100),
    monthly_income    NUMERIC(12,2) NOT NULL DEFAULT 0 CHECK (monthly_income >= 0),
    -- Money the user always wants to keep untouched (emergency fund).
    savings_floor     NUMERIC(12,2) NOT NULL DEFAULT 0 CHECK (savings_floor >= 0),
    created_at        TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT NOW()
);


-- -------------------------------------------------------------
-- ACCOUNTS: checking, savings, credit cards, etc.
-- -------------------------------------------------------------
CREATE TABLE accounts (
    id          SERIAL PRIMARY KEY,
    user_id     INT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name        VARCHAR(100) NOT NULL,
    type        VARCHAR(20)  NOT NULL
                CHECK (type IN ('checking', 'savings', 'credit', 'cash', 'other')),
    balance     NUMERIC(12,2) NOT NULL DEFAULT 0,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_accounts_user ON accounts(user_id);


-- -------------------------------------------------------------
-- BILLS: things that MUST be paid every month
-- (rent, phone, insurance, subscriptions, loan payments).
-- Everyday spending (food, shopping, fun) does NOT go here.
-- It is tracked in transactions instead.
-- -------------------------------------------------------------
CREATE TABLE bills (
    id              SERIAL PRIMARY KEY,
    user_id         INT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name            VARCHAR(100) NOT NULL,
    monthly_amount  NUMERIC(12,2) NOT NULL CHECK (monthly_amount > 0),
    category        VARCHAR(50) NOT NULL DEFAULT 'utilities'
                    CHECK (category IN ('housing', 'utilities', 'phone', 'insurance',
                                        'transportation', 'subscriptions', 'loans', 'other')),
    due_day         SMALLINT CHECK (due_day BETWEEN 1 AND 31),
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (user_id, name)
);


-- -------------------------------------------------------------
-- TRANSACTIONS: money in and money out.
-- Rule: amount > 0 means money IN, amount < 0 means money OUT.
-- Every transaction has a "kind":
--   'income'   = money in (paycheck, refund, gift)
--   'bill'     = paying one of the user's bills (bill_id says which)
--   'spending' = everything else: food, shopping, gas, fun
-- 'source' lets a bank import be added later without changes
-- to the analysis code.
-- -------------------------------------------------------------
CREATE TABLE transactions (
    id          SERIAL PRIMARY KEY,
    user_id     INT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    account_id  INT REFERENCES accounts(id) ON DELETE SET NULL,
    kind        VARCHAR(10) NOT NULL DEFAULT 'spending'
                CHECK (kind IN ('income', 'bill', 'spending')),
    bill_id     INT REFERENCES bills(id) ON DELETE SET NULL,
    amount      NUMERIC(12,2) NOT NULL CHECK (amount <> 0),
    txn_date    DATE NOT NULL DEFAULT CURRENT_DATE,
    category    VARCHAR(50) NOT NULL DEFAULT 'other',
    merchant    VARCHAR(150),
    description TEXT,
    source      VARCHAR(20) NOT NULL DEFAULT 'manual'
                CHECK (source IN ('manual', 'import')),
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    -- Income must be positive. Bills and spending must be negative.
    CHECK ((kind = 'income' AND amount > 0) OR (kind <> 'income' AND amount < 0)),
    -- Only bill payments can point to a bill.
    CHECK (bill_id IS NULL OR kind = 'bill')
);
CREATE INDEX idx_txn_user_kind_date ON transactions(user_id, kind, txn_date DESC);
CREATE INDEX idx_txn_user_date ON transactions(user_id, txn_date DESC);
CREATE INDEX idx_txn_user_cat  ON transactions(user_id, category);


-- -------------------------------------------------------------
-- SAVED_ITEMS: items the user wants to buy.
-- The purchase form saves here, so the user can pick the item
-- from a list next time instead of typing it all again.
-- -------------------------------------------------------------
CREATE TABLE saved_items (
    id                SERIAL PRIMARY KEY,
    user_id           INT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name              VARCHAR(150) NOT NULL,
    price             NUMERIC(12,2) NOT NULL CHECK (price > 0),
    category          VARCHAR(50) NOT NULL DEFAULT 'other',
    url               TEXT,
    notes             TEXT,
    priority          VARCHAR(10) NOT NULL DEFAULT 'medium'
                      CHECK (priority IN ('low', 'medium', 'high')),
    target_date       DATE,                       -- "I want this by..."
    status            VARCHAR(20) NOT NULL DEFAULT 'wanted'
                      CHECK (status IN ('wanted', 'saving', 'purchased', 'removed')),
    times_checked     INT NOT NULL DEFAULT 0,     -- how many times analyzed
    last_checked_at   TIMESTAMPTZ,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
-- One saved copy per item name per user (case does not matter).
-- "AirPods" and "airpods" count as the same item.
CREATE UNIQUE INDEX uq_saved_items_user_name
    ON saved_items(user_id, LOWER(name));
CREATE INDEX idx_saved_items_user_status ON saved_items(user_id, status);


-- -------------------------------------------------------------
-- PURCHASE_CHECKS: history of every "Can I afford this?" result.
-- Stores a snapshot of the numbers at that moment, so old
-- results still make sense after the user's money changes.
-- -------------------------------------------------------------
CREATE TABLE purchase_checks (
    id                     SERIAL PRIMARY KEY,
    user_id                INT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    saved_item_id          INT REFERENCES saved_items(id) ON DELETE SET NULL,
    item_name              VARCHAR(150) NOT NULL,
    price                  NUMERIC(12,2) NOT NULL CHECK (price > 0),
    savings_at_check       NUMERIC(12,2) NOT NULL,
    monthly_income         NUMERIC(12,2) NOT NULL,
    monthly_bills          NUMERIC(12,2) NOT NULL,
    monthly_other_spending NUMERIC(12,2) NOT NULL,
    decision               VARCHAR(20) NOT NULL
                           CHECK (decision IN ('buy', 'wait', 'not_recommended')),
    months_to_save         NUMERIC(6,1),          -- NULL if no money left over each month
    explanation            TEXT,
    created_at             TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_checks_user ON purchase_checks(user_id, created_at DESC);


-- updated_at triggers
CREATE TRIGGER trg_users_updated       BEFORE UPDATE ON users       FOR EACH ROW EXECUTE FUNCTION set_updated_at();
CREATE TRIGGER trg_accounts_updated    BEFORE UPDATE ON accounts    FOR EACH ROW EXECUTE FUNCTION set_updated_at();
CREATE TRIGGER trg_bills_updated       BEFORE UPDATE ON bills       FOR EACH ROW EXECUTE FUNCTION set_updated_at();
CREATE TRIGGER trg_saved_items_updated BEFORE UPDATE ON saved_items FOR EACH ROW EXECUTE FUNCTION set_updated_at();


-- -------------------------------------------------------------
-- VIEW: one row per user with the numbers the analysis needs.
-- Bills and other spending are kept SEPARATE, so nothing is
-- counted twice.
--   monthly_bills          = total of active bills (fixed, must pay)
--   monthly_other_spending = average food/shopping/etc. per month,
--                            last 90 days (flexible)
--   bills_paid_this_month  / bills_left_this_month = progress on bills
-- -------------------------------------------------------------
CREATE VIEW user_financial_summary AS
SELECT
    u.id AS user_id,
    u.monthly_income,
    u.savings_floor,
    COALESCE((SELECT SUM(a.balance) FROM accounts a
              WHERE a.user_id = u.id AND a.type IN ('checking', 'savings', 'cash')), 0)
        AS liquid_savings,
    COALESCE((SELECT SUM(b.monthly_amount) FROM bills b
              WHERE b.user_id = u.id AND b.is_active), 0)
        AS monthly_bills,
    COALESCE((SELECT -SUM(t.amount) / 3.0 FROM transactions t
              WHERE t.user_id = u.id AND t.kind = 'spending'
                AND t.txn_date >= CURRENT_DATE - 90), 0)::NUMERIC(12,2)
        AS monthly_other_spending,
    COALESCE((SELECT -SUM(t.amount) FROM transactions t
              WHERE t.user_id = u.id AND t.kind = 'bill'
                AND t.txn_date >= DATE_TRUNC('month', CURRENT_DATE)), 0)
        AS bills_paid_this_month,
    GREATEST(
        COALESCE((SELECT SUM(b.monthly_amount) FROM bills b
                  WHERE b.user_id = u.id AND b.is_active), 0)
      - COALESCE((SELECT -SUM(t.amount) FROM transactions t
                  WHERE t.user_id = u.id AND t.kind = 'bill'
                    AND t.txn_date >= DATE_TRUNC('month', CURRENT_DATE)), 0),
      0) AS bills_left_this_month
FROM users u;


-- -------------------------------------------------------------
-- Plaid bank connection tables and columns.
-- Kept in its own file so it can also be added to a database
-- that already has data. \ir runs a file from this same folder.
-- -------------------------------------------------------------
\ir plaid.sql
