-- =============================================================
-- Sample data for testing and demos.
-- Run AFTER schema.sql:  psql -d finance_assistant -f seed.sql
-- Dates are relative to today, so the "last 90 days" numbers
-- always have data.
-- =============================================================

-- Demo login: demo@ufl.edu / demo123
INSERT INTO users (email, password_hash, display_name, monthly_income, savings_floor) VALUES
  ('demo@ufl.edu', 'd3ad9315b7be5dd53b31a273b3b3aba5defe700808305aa16a3062b76658a791', 'Demo Student', 1800.00, 500.00);

INSERT INTO accounts (user_id, name, type, balance) VALUES
  (1, 'Everyday Checking', 'checking', 1250.00),
  (1, 'Savings',           'savings',  2400.00),
  (1, 'Student Card',      'credit',   -180.00);

-- BILLS: must be paid every month.
INSERT INTO bills (user_id, name, monthly_amount, category, due_day) VALUES
  (1, 'Rent',          750.00, 'housing',       1),   -- id 1
  (1, 'Phone',          45.00, 'phone',        15),   -- id 2
  (1, 'Spotify',        11.99, 'subscriptions', 20),  -- id 3
  (1, 'Car insurance', 110.00, 'insurance',     5);   -- id 4

-- INCOME
INSERT INTO transactions (user_id, account_id, kind, amount, txn_date, category, merchant) VALUES
  (1, 1, 'income', 900.00, CURRENT_DATE - 5,  'paycheck', 'UF Payroll'),
  (1, 1, 'income', 900.00, CURRENT_DATE - 19, 'paycheck', 'UF Payroll'),
  (1, 1, 'income', 900.00, CURRENT_DATE - 33, 'paycheck', 'UF Payroll'),
  (1, 1, 'income', 900.00, CURRENT_DATE - 47, 'paycheck', 'UF Payroll');

-- BILL PAYMENTS: each one points to the bill it paid.
-- Rent and car insurance are already paid this month; phone and Spotify are not yet.
INSERT INTO transactions (user_id, account_id, kind, bill_id, amount, txn_date, category, merchant) VALUES
  (1, 1, 'bill', 1, -750.00, DATE_TRUNC('month', CURRENT_DATE)::DATE,                       'housing',       'Apartment Rent'),
  (1, 1, 'bill', 1, -750.00, (DATE_TRUNC('month', CURRENT_DATE) - INTERVAL '1 month')::DATE, 'housing',       'Apartment Rent'),
  (1, 1, 'bill', 1, -750.00, (DATE_TRUNC('month', CURRENT_DATE) - INTERVAL '2 month')::DATE, 'housing',       'Apartment Rent'),
  (1, 1, 'bill', 4, -110.00, LEAST((DATE_TRUNC('month', CURRENT_DATE) + INTERVAL '4 day')::DATE, CURRENT_DATE), 'insurance',     'Car Insurance'),
  (1, 1, 'bill', 4, -110.00, (DATE_TRUNC('month', CURRENT_DATE) - INTERVAL '1 month' + INTERVAL '4 day')::DATE, 'insurance', 'Car Insurance'),
  (1, 1, 'bill', 2,  -45.00, (DATE_TRUNC('month', CURRENT_DATE) - INTERVAL '1 month' + INTERVAL '14 day')::DATE, 'phone', 'Phone Co'),
  (1, 1, 'bill', 3,  -11.99, (DATE_TRUNC('month', CURRENT_DATE) - INTERVAL '1 month' + INTERVAL '19 day')::DATE, 'subscriptions', 'Spotify');

-- EVERYDAY SPENDING: food, shopping, gas, fun.
INSERT INTO transactions (user_id, account_id, kind, amount, txn_date, category, merchant) VALUES
  (1, 3, 'spending', -64.32, CURRENT_DATE - 2,  'groceries',     'Publix'),
  (1, 3, 'spending', -58.10, CURRENT_DATE - 9,  'groceries',     'Publix'),
  (1, 3, 'spending', -71.45, CURRENT_DATE - 23, 'groceries',     'Aldi'),
  (1, 3, 'spending', -66.20, CURRENT_DATE - 52, 'groceries',     'Publix'),
  (1, 3, 'spending', -12.50, CURRENT_DATE - 3,  'dining',        'Chipotle'),
  (1, 3, 'spending', -24.80, CURRENT_DATE - 11, 'dining',        'Satchel''s Pizza'),
  (1, 3, 'spending', -18.75, CURRENT_DATE - 44, 'dining',        'Starbucks'),
  (1, 3, 'spending', -38.00, CURRENT_DATE - 14, 'gas',           'Shell'),
  (1, 3, 'spending', -41.20, CURRENT_DATE - 41, 'gas',           'Shell'),
  (1, 3, 'spending', -89.99, CURRENT_DATE - 27, 'shopping',      'Target'),
  (1, 3, 'spending', -32.00, CURRENT_DATE - 60, 'entertainment', 'AMC Theatres');

-- Items the user already saved from the purchase form.
INSERT INTO saved_items (user_id, name, price, category, url, notes, priority, target_date) VALUES
  (1, 'iPad Air',          599.00, 'electronics', 'https://www.apple.com/ipad-air/', 'For class notes',      'high',   CURRENT_DATE + 60),
  (1, 'Spring break trip', 450.00, 'travel',      NULL,                              'Split with roommates', 'medium', CURRENT_DATE + 140),
  (1, 'Desk chair',        180.00, 'home',        NULL,                              NULL,                   'low',    NULL);
