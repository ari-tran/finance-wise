-- =============================================================
-- The main queries the app runs (copied from backend/main.py).
-- %s is where the backend puts a value. Values are always passed
-- separately, never glued into the SQL text.
-- =============================================================


-- ---------- Accounts ----------

-- Sign up
INSERT INTO users (email, password_hash, display_name)
VALUES (%s, %s, %s)
RETURNING id, display_name;

-- Log in (the backend compares the password hash)
SELECT id, display_name, password_hash FROM users WHERE email = %s;


-- ---------- "Can I afford this?" ----------

-- Every number the analysis needs, in one row
SELECT * FROM user_financial_summary WHERE user_id = %s;

-- Save the item. Same name again (any capitals) = update, not a copy.
INSERT INTO saved_items (user_id, name, price, category)
VALUES (%s, %s, %s, %s)
ON CONFLICT (user_id, LOWER(name)) DO UPDATE SET
    price    = EXCLUDED.price,
    category = EXCLUDED.category,
    status   = CASE WHEN saved_items.status = 'removed' THEN 'wanted'
                    ELSE saved_items.status END
RETURNING id;

-- Keep a copy of the answer and the numbers used for it
INSERT INTO purchase_checks (
    user_id, saved_item_id, item_name, price, savings_at_check,
    monthly_income, monthly_bills, monthly_other_spending,
    decision, months_to_save, explanation)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s);


-- ---------- Saved items ----------

-- The "Pick a saved item" list
SELECT id, name, price, category
FROM saved_items
WHERE user_id = %s AND status IN ('wanted', 'saving')
ORDER BY CASE priority WHEN 'high' THEN 1 WHEN 'medium' THEN 2 ELSE 3 END,
         updated_at DESC;

-- Remove from the list (hidden, not erased)
UPDATE saved_items SET status = 'removed' WHERE id = %s AND user_id = %s;


-- ---------- Dashboard ----------

-- Last 10 transactions, with the bill name for bill payments
SELECT t.id, t.txn_date, t.kind, t.merchant, t.category, t.amount, b.name AS bill_name
FROM transactions t
LEFT JOIN bills b ON b.id = t.bill_id
WHERE t.user_id = %s
ORDER BY t.txn_date DESC, t.id DESC
LIMIT 10;

-- Typed-in bills and whether this month's payment is done
SELECT b.id, b.name, b.monthly_amount, b.due_day,
       COALESCE(-SUM(t.amount), 0) >= b.monthly_amount AS is_paid
FROM bills b
LEFT JOIN transactions t
       ON t.bill_id = b.id
      AND t.txn_date >= DATE_TRUNC('month', CURRENT_DATE)
WHERE b.user_id = %s AND b.is_active
GROUP BY b.id
ORDER BY is_paid, b.due_day NULLS LAST;

-- Bills that came from the bank: one row per company from the last 2 months
SELECT MIN(id) AS id,
       merchant AS name,
       (ARRAY_AGG(-amount ORDER BY txn_date DESC))[1] AS monthly_amount,
       MAX(txn_date) AS last_paid,
       BOOL_OR(txn_date >= DATE_TRUNC('month', CURRENT_DATE)) AS is_paid
FROM transactions
WHERE user_id = %s AND kind = 'bill' AND bill_id IS NULL
  AND txn_date >= CURRENT_DATE - 60
GROUP BY merchant
ORDER BY is_paid, monthly_amount DESC;

-- Last 5 purchase checks
SELECT id, item_name, price, decision, months_to_save, created_at
FROM purchase_checks
WHERE user_id = %s
ORDER BY created_at DESC
LIMIT 5;
