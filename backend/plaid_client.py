import json
import os

import plaid
from dotenv import load_dotenv
from fastapi import HTTPException
from plaid.api import plaid_api

# Plaid keys are kept in backend/.env (dashboard.plaid.com -> Developers -> Keys).
load_dotenv()
PLAID_CLIENT_ID = os.getenv("PLAID_CLIENT_ID")
PLAID_SECRET = os.getenv("PLAID_SECRET")
PLAID_ENV = os.getenv("PLAID_ENV", "sandbox")


def get_plaid_client():
    # The object we use to talk to Plaid.
    if not PLAID_CLIENT_ID or not PLAID_SECRET:
        raise HTTPException(
            status_code=500,
            detail="Plaid keys are missing. Add PLAID_CLIENT_ID and PLAID_SECRET to backend/.env",
        )
    host = plaid.Environment.Sandbox if PLAID_ENV == "sandbox" else plaid.Environment.Production
    configuration = plaid.Configuration(
        host=host,
        api_key={"clientId": PLAID_CLIENT_ID, "secret": PLAID_SECRET},
    )
    return plaid_api.PlaidApi(plaid.ApiClient(configuration))


def plaid_error(error):
    # Pass Plaid's own error message on, so it shows up in the app.
    info = json.loads(error.body)
    return HTTPException(
        status_code=400,
        detail=f"Plaid error {info['error_code']}: {info['error_message']}",
    )
