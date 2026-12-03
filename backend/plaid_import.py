"""
Copies a bank's accounts and transactions from Plaid into our tables.
Used by POST /plaid/import/{user_id} in plaid_routes.py.

Plaid uses positive = money OUT. Our tables use negative = money OUT,
so every amount is flipped when it is saved.
"""

import json

import plaid
from fastapi import HTTPException
from plaid.model.accounts_get_request import AccountsGetRequest
from plaid.model.transactions_sync_request import TransactionsSyncRequest

from plaid_client import plaid_error

# Plaid's detailed categories -> our category names.
DETAILED_CATEGORIES = {
    "INCOME_WAGES": "paycheck",
    "FOOD_AND_DRINK_GROCERIES": "groceries",
    "TRANSPORTATION_GAS": "gas",
    "RENT_AND_UTILITIES_RENT": "housing",
    "RENT_AND_UTILITIES_TELEPHONE": "phone",
    "GENERAL_SERVICES_INSURANCE": "insurance",
}

# Used when the detailed category is not in the list above.
MAIN_CATEGORIES = {
    "INCOME": "income",
    "FOOD_AND_DRINK": "dining",
    "GENERAL_MERCHANDISE": "shopping",
    "ENTERTAINMENT": "entertainment",
    "TRANSPORTATION": "transportation",
    "TRAVEL": "travel",
    "RENT_AND_UTILITIES": "utilities",
    "LOAN_PAYMENTS": "loans",
    "MEDICAL": "medical",
    "PERSONAL_CARE": "personal care",
    "HOME_IMPROVEMENT": "home",
    "BANK_FEES": "fees",
    "GENERAL_SERVICES": "services",
    "GOVERNMENT_AND_NON_PROFIT": "government",
}

# Money moving between your own accounts is not income or spending, so we skip it.
# Example: paying off the credit card. The card purchases are already counted.
SKIP_MAIN_CATEGORIES = ["TRANSFER_IN", "TRANSFER_OUT"]
SKIP_DETAILED_CATEGORIES = ["LOAN_PAYMENTS_CREDIT_CARD_PAYMENT"]


def pick_account_type(plaid_type, plaid_subtype):
    if plaid_type == "credit":
        return "credit"
    if plaid_type == "depository":
        if plaid_subtype in ("checking", "paypal", "cash management", "prepaid"):
            return "checking"
        if plaid_subtype in ("savings", "money market"):
            return "savings"
    return "other"  # loans, investments, CDs


def get_categories(transaction):
    # Returns Plaid's (main, detailed) category, like ("FOOD_AND_DRINK", "FOOD_AND_DRINK_GROCERIES").
    category = transaction.get("personal_finance_category")
    if category is None:
        return "", ""
    return category["primary"], category["detailed"]


def pick_category(main, detailed):
    return DETAILED_CATEGORIES.get(detailed) or MAIN_CATEGORIES.get(main, "other")


def pick_kind(amount, main, detailed):
    # amount is already flipped: positive = money in.
    if amount > 0:
        return "income"
    if main in ("RENT_AND_UTILITIES", "LOAN_PAYMENTS") or detailed == "GENERAL_SERVICES_INSURANCE":
        return "bill"
    return "spending"


def get_plaid_accounts(client, access_token):
    try:
        response = client.accounts_get(AccountsGetRequest(access_token=access_token))
    except plaid.ApiException as error:
        raise plaid_error(error)
    return response["accounts"]


def get_plaid_transactions(client, access_token, cursor):
    # The cursor is a bookmark: Plaid only sends what changed since the last import.
    # Plaid sends up to 500 per page, so keep asking while has_more is True.
    # If the bank's data changes in the middle, Plaid asks us to start over.
    for _ in range(3):
        added, modified, removed = [], [], []
        next_cursor = cursor
        try:
            while True:
                if next_cursor:
                    request = TransactionsSyncRequest(access_token=access_token, cursor=next_cursor, count=500)
                else:
                    request = TransactionsSyncRequest(access_token=access_token, count=500)
                response = client.transactions_sync(request)

                added.extend(response["added"])
                modified.extend(response["modified"])
                removed.extend(response["removed"])
                next_cursor = response["next_cursor"]
                if not response["has_more"]:
                    break
        except plaid.ApiException as error:
            if json.loads(error.body).get("error_code") == "TRANSACTIONS_SYNC_MUTATION_DURING_PAGINATION":
                continue
            raise plaid_error(error)

        status = str(response["transactions_update_status"])
        return added, modified, removed, next_cursor, status

    raise HTTPException(status_code=503, detail="The bank data kept changing. Please try the import again.")


def save_accounts(conn, user_id, bank_id, plaid_accounts):
    # Adds new accounts and updates the balances of ones we already have.
    # Returns {Plaid account id: our account id}.
    account_ids = {}
    for account in plaid_accounts:
        plaid_type = str(account["type"])
        plaid_subtype = str(account["subtype"]) if account["subtype"] else ""

        # Plaid shows money owed on cards and loans as positive. We store it as negative.
        balance = account["balances"]["current"] or 0
        if plaid_type in ("credit", "loan"):
            balance = -balance

        name = account["name"]
        if account["mask"]:
            name = f"{name} ({account['mask']})"  # last 4 digits

        row = conn.execute(
            """
            INSERT INTO accounts (user_id, name, type, balance, plaid_item_id, plaid_account_id)
            VALUES (%s, %s, %s, %s, %s, %s)
            ON CONFLICT (plaid_account_id) DO UPDATE SET
                name    = EXCLUDED.name,
                type    = EXCLUDED.type,
                balance = EXCLUDED.balance
            WHERE accounts.user_id = EXCLUDED.user_id
            RETURNING id
            """,
            (user_id, name[:100], pick_account_type(plaid_type, plaid_subtype),
             round(balance, 2), bank_id, account["account_id"]),
        ).fetchone()
        if row is not None:
            account_ids[account["account_id"]] = row["id"]
    return account_ids


def save_transactions(conn, user_id, account_ids, transactions, is_demo=False):
    # Adds new transactions and updates changed ones.
    # Returns (number saved, number skipped).
    saved = 0
    skipped = 0
    for t in transactions:
        main, detailed = get_categories(t)
        amount = round(-t["amount"], 2)

        # Skip pending ones (the final version comes later), transfers, $0 rows,
        # and unknown accounts. The demo bank was already filtered, and Plaid may
        # call its paychecks "transfers", so transfers are kept there.
        is_transfer = main in SKIP_MAIN_CATEGORIES or detailed in SKIP_DETAILED_CATEGORIES
        if (t["pending"]
                or (is_transfer and not is_demo)
                or amount == 0
                or t["account_id"] not in account_ids):
            # If an older import saved it, remove that copy.
            conn.execute(
                "DELETE FROM transactions WHERE plaid_transaction_id = %s AND user_id = %s",
                (t["transaction_id"], user_id),
            )
            skipped += 1
            continue

        conn.execute(
            """
            INSERT INTO transactions
                (user_id, account_id, kind, amount, txn_date, category,
                 merchant, description, source, plaid_transaction_id)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'import', %s)
            ON CONFLICT (plaid_transaction_id) DO UPDATE SET
                account_id  = EXCLUDED.account_id,
                kind        = EXCLUDED.kind,
                amount      = EXCLUDED.amount,
                txn_date    = EXCLUDED.txn_date,
                category    = EXCLUDED.category,
                merchant    = EXCLUDED.merchant,
                description = EXCLUDED.description
            WHERE transactions.user_id = EXCLUDED.user_id
            """,
            (user_id, account_ids[t["account_id"]], pick_kind(amount, main, detailed),
             amount, t["date"], pick_category(main, detailed),
             (t["merchant_name"] or t["name"])[:150], t["name"], t["transaction_id"]),
        )
        saved += 1
    return saved, skipped


def remove_transactions(conn, user_id, removed):
    # Transactions the bank took back.
    count = 0
    for r in removed:
        result = conn.execute(
            "DELETE FROM transactions WHERE plaid_transaction_id = %s AND user_id = %s",
            (r["transaction_id"], user_id),
        )
        count += result.rowcount
    return count
