"""
Bank connection routes (/plaid/...).

Connecting a bank:
  1. React asks for a link_token                -> POST /plaid/link-token
  2. React opens Plaid's pop-up with it. The user picks a bank and logs in.
  3. Plaid gives React a public_token, and React sends it here
                                                -> POST /plaid/exchange
  4. We trade it for an access_token and save it in plaid_items.
     The access_token never leaves the server.

Importing:  POST /plaid/import/{user_id}  copies accounts and transactions
into our tables (see plaid_import.py). Running it again never makes copies.
"""

import plaid
from fastapi import APIRouter, HTTPException
from plaid.model.country_code import CountryCode
from plaid.model.item_public_token_exchange_request import ItemPublicTokenExchangeRequest
from plaid.model.link_token_create_request import LinkTokenCreateRequest
from plaid.model.link_token_create_request_user import LinkTokenCreateRequestUser
from plaid.model.products import Products
from pydantic import BaseModel

from db import get_conn
from demo_bank import is_demo_bank, keep_demo_transactions, mark_demo_bills
from plaid_client import PLAID_ENV, get_plaid_client, plaid_error
from plaid_import import (
    get_plaid_accounts,
    get_plaid_transactions,
    remove_transactions,
    save_accounts,
    save_transactions,
)

router = APIRouter(prefix="/plaid")


class UserIdData(BaseModel):
    user_id: int


class ExchangeData(BaseModel):
    user_id: int
    public_token: str
    institution_name: str | None = None  # from Plaid's pop-up


def check_user_exists(user_id):
    with get_conn() as conn:
        user = conn.execute("SELECT id FROM users WHERE id = %s", (user_id,)).fetchone()
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")


def check_can_add_bank(user_id, institution_name):
    with get_conn() as conn:
        banks = conn.execute(
            "SELECT institution_name FROM plaid_items WHERE user_id = %s", (user_id,)
        ).fetchall()

    # In Sandbox every fake bank sends the same fake data, so a second bank
    # would look like copies. Only one bank is allowed there.
    if PLAID_ENV == "sandbox" and banks:
        raise HTTPException(
            status_code=400,
            detail="In Sandbox you can connect only one bank. Use Import to get new transactions.",
        )
    # The same bank twice would save every transaction twice.
    if institution_name and any(b["institution_name"] == institution_name for b in banks):
        raise HTTPException(
            status_code=400,
            detail=f"You already connected {institution_name}. Use Import to get new transactions.",
        )


@router.post("/link-token")
def create_link_token(data: UserIdData):
    check_user_exists(data.user_id)
    request = LinkTokenCreateRequest(
        client_name="Financial Decision Assistant",
        language="en",
        country_codes=[CountryCode("US")],
        user=LinkTokenCreateRequestUser(client_user_id=str(data.user_id)),
        products=[Products("transactions")],
    )
    try:
        response = get_plaid_client().link_token_create(request)
    except plaid.ApiException as error:
        raise plaid_error(error)
    return {"link_token": response["link_token"]}


@router.post("/exchange")
def exchange_public_token(data: ExchangeData):
    check_user_exists(data.user_id)
    check_can_add_bank(data.user_id, data.institution_name)

    try:
        response = get_plaid_client().item_public_token_exchange(
            ItemPublicTokenExchangeRequest(public_token=data.public_token)
        )
    except plaid.ApiException as error:
        raise plaid_error(error)

    with get_conn() as conn:
        bank = conn.execute(
            """
            INSERT INTO plaid_items (user_id, plaid_item_id, access_token, institution_name)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (plaid_item_id) DO UPDATE SET
                access_token     = EXCLUDED.access_token,
                institution_name = EXCLUDED.institution_name
            RETURNING id, institution_name
            """,
            (data.user_id, response["item_id"], response["access_token"], data.institution_name),
        ).fetchone()

    # The access_token is not sent back. It stays on the server.
    return {"message": "Bank connected", "bank_id": bank["id"], "bank_name": bank["institution_name"]}


@router.get("/banks/{user_id}")
def get_banks(user_id: int):
    with get_conn() as conn:
        return conn.execute(
            """
            SELECT id, institution_name, last_synced_at, created_at
            FROM plaid_items
            WHERE user_id = %s
            ORDER BY created_at
            """,
            (user_id,),
        ).fetchall()


@router.post("/import/{user_id}")
def import_from_banks(user_id: int):
    with get_conn() as conn:
        banks = conn.execute(
            "SELECT id, access_token, institution_name, sync_cursor FROM plaid_items WHERE user_id = %s",
            (user_id,),
        ).fetchall()
    if not banks:
        raise HTTPException(status_code=404, detail="No connected banks. Connect one first.")

    client = get_plaid_client()
    totals = {"accounts_saved": 0, "transactions_saved": 0, "transactions_removed": 0, "transactions_skipped": 0}
    results = []

    for bank in banks:
        # Get everything from Plaid first...
        plaid_accounts = get_plaid_accounts(client, bank["access_token"])
        added, modified, removed, next_cursor, status = get_plaid_transactions(
            client, bank["access_token"], bank["sync_cursor"]
        )

        # ...then save it all at once. If anything fails, nothing is saved,
        # and the next import starts again from the old cursor.
        with get_conn() as conn:
            account_ids = save_accounts(conn, user_id, bank["id"], plaid_accounts)

            transactions = added + modified
            demo = PLAID_ENV == "sandbox" and is_demo_bank(bank["institution_name"])
            if demo:
                transactions = keep_demo_transactions(transactions)
            saved, skipped = save_transactions(conn, user_id, account_ids, transactions, demo)
            if demo:
                mark_demo_bills(conn, user_id)

            removed_count = remove_transactions(conn, user_id, removed)
            conn.execute(
                "UPDATE plaid_items SET sync_cursor = %s, last_synced_at = NOW() WHERE id = %s",
                (next_cursor, bank["id"]),
            )

        totals["accounts_saved"] += len(account_ids)
        totals["transactions_saved"] += saved
        totals["transactions_removed"] += removed_count
        totals["transactions_skipped"] += skipped

        # Right after connecting, Plaid may still be loading the bank's history.
        note = "Done"
        if status == "NOT_READY":
            note = "Plaid is still loading this bank's transactions. Run the import again in a minute."
        results.append({"bank_name": bank["institution_name"], "note": note})

    return {"message": "Import finished", **totals, "banks": results}
