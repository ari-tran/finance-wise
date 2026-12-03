"""
Demo bank cleanup (Plaid Sandbox only).

Our demo bank user (custom_demo3 at First Gingham Credit Union) has the data
in database/plaid_custom_user.json. Plaid's Sandbox adds its own random
transactions on top (like a $5,000 "MONTHLY PAYCHECK"), and it may rename
things ("TRADER JOE'S" -> "Trader Joe's"). So for the demo bank we only keep
transactions whose amounts are in the file.
"""

import json
import os
from collections import Counter

DEMO_DATA_FILE = os.path.join(os.path.dirname(__file__), "..", "database", "plaid_custom_user.json")

# A bank counts as the demo bank if its name contains this word.
DEMO_BANK_WORD = "gingham"

# Descriptions with these words are monthly bills, whatever Plaid calls them.
DEMO_BILL_WORDS = ["RENT", "INSURANCE", "WIRELESS", "UTILITIES"]


def is_demo_bank(bank_name):
    return DEMO_BANK_WORD in (bank_name or "").lower() and os.path.exists(DEMO_DATA_FILE)


def demo_amounts():
    # How many times each amount appears in the file.
    # Credit card payments are left out (money moving between your own accounts).
    with open(DEMO_DATA_FILE) as f:
        demo_data = json.load(f)
    counts = Counter()
    for account in demo_data.get("override_accounts", []):
        for t in account.get("transactions", []):
            if not t["description"].upper().startswith("PAYMENT TO CREDIT CARD"):
                counts[round(float(t["amount"]), 2)] += 1
    return counts


def keep_demo_transactions(transactions):
    # Keep a transaction only if its amount is still unused in the file.
    counts = demo_amounts()
    kept = []
    for t in sorted(transactions, key=lambda t: str(t["date"])):
        amount = round(t["amount"], 2)
        if counts[amount] > 0:
            counts[amount] -= 1
            kept.append(t)
    # If nothing matched at all, something changed on Plaid's side. Keep everything.
    return kept if kept or not transactions else transactions


def mark_demo_bills(conn, user_id):
    # Make sure rent, insurance, phone, and electric count as bills.
    for word in DEMO_BILL_WORDS:
        conn.execute(
            """
            UPDATE transactions SET kind = 'bill'
            WHERE user_id = %s AND plaid_transaction_id IS NOT NULL
              AND amount < 0 AND UPPER(description) LIKE %s
            """,
            (user_id, f"%{word}%"),
        )
