import os

import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row

# The database address is kept in backend/.env so the password is not in the code.
load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL")


def get_conn():
    # Each row comes back as a dict, like {"id": 1, "name": "iPad"}.
    # Used with "with get_conn() as conn:", which saves the changes at the end
    # (or undoes all of them if something fails).
    return psycopg.connect(DATABASE_URL, row_factory=dict_row)
