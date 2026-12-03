"""
FinanceWise backend: accounts, purchase checks, saved items, and the dashboard.
Bank connection routes (/plaid/...) are in plaid_routes.py.

Run it with:  python -m uvicorn main:app --reload
Try the routes at http://127.0.0.1:8000/docs
"""

import hashlib
from decimal import Decimal

import psycopg
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from analysis import analyze_purchase
from db import get_conn
from plaid_routes import router as plaid_router

app = FastAPI()

# Let the React app (any localhost port) call this server.
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1):\d+",
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(plaid_router)


# ---------- What each request sends ----------

class SignupData(BaseModel):
    name: str
    email: str
    password: str


class LoginData(BaseModel):
    email: str
    password: str


class Purchase(BaseModel):
    item_name: str
    price: float
    category: str
    savings: float | None = None  # typed in by guests (not logged in)
    user_id: int | None = None    # sent when logged in


# ---------- Helpers ----------

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()


def get_bank_bills(conn, user_id):
    # Bills that came from the bank (they have no row in the bills table).
    # One row per company from the last 2 months: latest amount, last paid date,
    # and whether it has been paid this month.
    return conn.execute(
        """
        SELECT MIN(id) AS id,
               merchant AS name,
               (ARRAY_AGG(-amount ORDER BY txn_date DESC))[1] AS monthly_amount,
               NULL::int AS due_day,
               MAX(txn_date) AS last_paid,
               BOOL_OR(txn_date >= DATE_TRUNC('month', CURRENT_DATE)) AS is_paid
        FROM transactions
        WHERE user_id = %s AND kind = 'bill' AND bill_id IS NULL
          AND txn_date >= CURRENT_DATE - 60
        GROUP BY merchant
        ORDER BY is_paid, monthly_amount DESC
        """,
        (user_id,),
    ).fetchall()


def get_summary(conn, user_id):
    # All the numbers the analysis needs, in one dict.
    row = conn.execute(
        "SELECT * FROM user_financial_summary WHERE user_id = %s", (user_id,)
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="User not found")
    # PostgreSQL returns money as Decimal. Plain numbers are easier to do math with.
    summary = {k: float(v) if isinstance(v, Decimal) else v for k, v in row.items()}

    # Bank users never type in their income or bills,
    # so use the average of the last 3 months of bank transactions instead.
    if not summary["monthly_income"] or not summary["monthly_bills"]:
        averages = conn.execute(
            """
            SELECT COALESCE( SUM(amount) FILTER (WHERE kind = 'income'), 0) / 3.0 AS income,
                   COALESCE(-SUM(amount) FILTER (WHERE kind = 'bill'),   0) / 3.0 AS bills
            FROM transactions
            WHERE user_id = %s AND txn_date >= CURRENT_DATE - 90
            """,
            (user_id,),
        ).fetchone()
        if not summary["monthly_income"]:
            summary["monthly_income"] = round(float(averages["income"]), 2)
        if not summary["monthly_bills"]:
            summary["monthly_bills"] = round(float(averages["bills"]), 2)
            # Bank bills not paid yet this month still need to be covered.
            unpaid = sum(b["monthly_amount"] for b in get_bank_bills(conn, user_id) if not b["is_paid"])
            summary["bills_left_this_month"] = round(float(unpaid), 2)

    summary["monthly_leftover"] = round(
        summary["monthly_income"] - summary["monthly_bills"] - summary["monthly_other_spending"], 2
    )
    return summary


# ---------- Sign up and log in ----------

@app.post("/signup")
def signup(data: SignupData):
    try:
        with get_conn() as conn:
            user = conn.execute(
                """
                INSERT INTO users (email, password_hash, display_name)
                VALUES (%s, %s, %s)
                RETURNING id, display_name
                """,
                (data.email.lower(), hash_password(data.password), data.name),
            ).fetchone()
    except psycopg.errors.UniqueViolation:
        raise HTTPException(status_code=400, detail="That email is already used")
    return {"name": user["display_name"], "user_id": user["id"]}


@app.post("/login")
def login(data: LoginData):
    with get_conn() as conn:
        user = conn.execute(
            "SELECT id, display_name, password_hash FROM users WHERE email = %s",
            (data.email.lower(),),
        ).fetchone()
    if user is None or user["password_hash"] != hash_password(data.password):
        raise HTTPException(status_code=401, detail="Wrong email or password")
    return {"name": user["display_name"], "user_id": user["id"]}


# ---------- "Can I afford this?" ----------

def guest_check(purchase):
    # Guests only give us their savings, so we cannot check bills or income.
    if purchase.savings is None:
        raise HTTPException(status_code=400, detail="Please enter your savings")

    result = analyze_purchase(purchase.price, 0, 0, 0, purchase.savings)
    if result["decision"] == "buy":
        left = purchase.savings - purchase.price
        result["explanation"] = (
            f"You can afford this. After buying it you still have ${left:,.2f} "
            "of spare savings. Log in to also check your bills and spending."
        )
    else:
        result["decision"] = "wait"
        result["explanation"] = (
            f"You need to save ${purchase.price - purchase.savings:,.2f} more first. "
            "Log in to get a full plan that uses your income and bills."
        )
    return result


def save_check(conn, user_id, purchase, summary, result):
    # Save the item. If an item with the same name exists (any capitals), update it.
    item = conn.execute(
        """
        INSERT INTO saved_items (user_id, name, price, category)
        VALUES (%s, %s, %s, %s)
        ON CONFLICT (user_id, LOWER(name)) DO UPDATE SET
            price    = EXCLUDED.price,
            category = EXCLUDED.category,
            status   = CASE WHEN saved_items.status = 'removed' THEN 'wanted'
                            ELSE saved_items.status END
        RETURNING id
        """,
        (user_id, purchase.item_name.strip(), purchase.price, purchase.category),
    ).fetchone()

    # Keep a copy of the answer and the numbers used for it.
    conn.execute(
        """
        INSERT INTO purchase_checks (
            user_id, saved_item_id, item_name, price, savings_at_check,
            monthly_income, monthly_bills, monthly_other_spending,
            decision, months_to_save, explanation)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """,
        (user_id, item["id"], purchase.item_name.strip(), purchase.price, summary["liquid_savings"],
         summary["monthly_income"], summary["monthly_bills"], summary["monthly_other_spending"],
         result["decision"], result["months_to_save"], result["explanation"]),
    )

    # Count the check. A "wait" answer moves the item to "saving".
    conn.execute(
        """
        UPDATE saved_items
        SET times_checked   = times_checked + 1,
            last_checked_at = NOW(),
            status          = CASE WHEN %s = 'wait' AND status = 'wanted' THEN 'saving'
                                   ELSE status END
        WHERE id = %s AND user_id = %s
        """,
        (result["decision"], item["id"], user_id),
    )


@app.post("/check-purchase")
def check_purchase(purchase: Purchase):
    if purchase.price <= 0:
        raise HTTPException(status_code=400, detail="Price must be more than 0")

    if purchase.user_id is None:
        result = guest_check(purchase)
    else:
        with get_conn() as conn:
            summary = get_summary(conn, purchase.user_id)
            result = analyze_purchase(
                price=purchase.price,
                income=summary["monthly_income"],
                monthly_bills=summary["monthly_bills"],
                monthly_other_spending=summary["monthly_other_spending"],
                liquid_savings=summary["liquid_savings"],
                savings_floor=summary["savings_floor"],
                bills_left_this_month=summary["bills_left_this_month"],
            )
            save_check(conn, purchase.user_id, purchase, summary, result)

    return {"item": purchase.item_name, "answer": result["explanation"], **result}


# ---------- Saved items ----------

@app.get("/saved-items/{user_id}")
def get_saved_items(user_id: int):
    # Fills the "Pick a saved item" list on the purchase form.
    with get_conn() as conn:
        return conn.execute(
            """
            SELECT id, name, price, category
            FROM saved_items
            WHERE user_id = %s AND status IN ('wanted', 'saving')
            ORDER BY CASE priority WHEN 'high' THEN 1 WHEN 'medium' THEN 2 ELSE 3 END,
                     updated_at DESC
            """,
            (user_id,),
        ).fetchall()


@app.delete("/saved-items/{user_id}/{item_id}")
def remove_saved_item(user_id: int, item_id: int):
    # Hides the item from the list. It stays in the database.
    with get_conn() as conn:
        result = conn.execute(
            "UPDATE saved_items SET status = 'removed' WHERE id = %s AND user_id = %s",
            (item_id, user_id),
        )
    if result.rowcount == 0:
        raise HTTPException(status_code=404, detail="Item not found")
    return {"message": "Item removed"}


# ---------- Dashboard ----------

@app.get("/dashboard/{user_id}")
def dashboard(user_id: int):
    with get_conn() as conn:
        summary = get_summary(conn, user_id)

        transactions = conn.execute(
            """
            SELECT t.id, t.txn_date, t.kind, t.merchant, t.category, t.amount,
                   b.name AS bill_name
            FROM transactions t
            LEFT JOIN bills b ON b.id = t.bill_id
            WHERE t.user_id = %s
            ORDER BY t.txn_date DESC, t.id DESC
            LIMIT 10
            """,
            (user_id,),
        ).fetchall()

        # Typed-in bills, and whether this month's payment is done.
        bills = conn.execute(
            """
            SELECT b.id, b.name, b.monthly_amount, b.due_day,
                   COALESCE(-SUM(t.amount), 0) >= b.monthly_amount AS is_paid
            FROM bills b
            LEFT JOIN transactions t
                   ON t.bill_id = b.id
                  AND t.txn_date >= DATE_TRUNC('month', CURRENT_DATE)
            WHERE b.user_id = %s AND b.is_active
            GROUP BY b.id
            ORDER BY is_paid, b.due_day NULLS LAST
            """,
            (user_id,),
        ).fetchall()
        if not bills:
            bills = get_bank_bills(conn, user_id)

        checks = conn.execute(
            """
            SELECT id, item_name, price, decision, months_to_save, created_at
            FROM purchase_checks
            WHERE user_id = %s
            ORDER BY created_at DESC
            LIMIT 5
            """,
            (user_id,),
        ).fetchall()

    # FastAPI turns Decimal into numbers and dates into text on its own.
    return {"summary": summary, "transactions": transactions, "bills": bills, "checks": checks}
