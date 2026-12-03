# FinanceWise – Financial Decision Assistant

A web app that tells you if you can afford a big purchase. It looks at your income, savings, bills, and spending habits, then answers **Buy**, **Wait**, or **Not recommended**. If the answer is Wait, it also says how many months it will take to save.

Built for the WiCSE semester project, Fall 2026.

## Features

- Sign up and log in
- "Should I Buy This?" form that remembers items you checked before
- Purchase analysis that protects your savings floor and this month's unpaid bills
- Dashboard with savings, income, bills, spending, and past checks
- Bank connection with Plaid (Sandbox, fake banks only) to import accounts and transactions

## Tech stack

| Part | Tools |
|---|---|
| Frontend | React + TypeScript (Vite) |
| Backend | Python + FastAPI |
| Database | PostgreSQL |
| Bank data | Plaid API (Sandbox) |

## Folders

```
finance-app/
├── frontend/   React app (pages are in src/components)
├── backend/    FastAPI server
│   ├── main.py          sign up, log in, purchase check, saved items, dashboard
│   ├── analysis.py      the "Can I afford this?" math
│   ├── db.py            database connection
│   ├── plaid_routes.py  bank routes: connect a bank, import its data
│   ├── plaid_import.py  copies Plaid accounts and transactions into our tables
│   ├── plaid_client.py  Plaid keys and connection
│   └── demo_bank.py     keeps only the demo bank's planned data (Sandbox)
└── database/   SQL files (see database/README.md)
```

## How the analysis works

```
left over each month = income - monthly bills - average other spending
spare savings        = savings - savings floor - bills not yet paid this month
emergency cushion    = one month of costs (monthly bills + other spending)
```

- **Buy:** you can pay for it and still keep your emergency cushion.
- **Wait:** you can save the rest in 12 months or less.
- **Not recommended:** saving takes more than 12 months, or nothing is left over each month.

Credit card balances are not counted as savings, because that money is owed.

## Run it on your computer

You need: Node.js, Python 3, and PostgreSQL 16 or newer.

### 1. Database (one time)

```bash
cd database
createdb -U postgres finance_assistant
psql -U postgres -d finance_assistant -f schema.sql
psql -U postgres -d finance_assistant -f seed.sql
```

### 2. Backend

```bash
cd backend
pip install -r requirements.txt
```

Copy `.env.example`, name the copy `.env`, and fill in your database password and Plaid Sandbox keys. Then start the server:

```bash
python -m uvicorn main:app --reload
```

The backend runs at http://localhost:8000. Test pages are at http://localhost:8000/docs.

### 3. Frontend

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the link it shows (usually http://localhost:5173).

## Notes

- `backend/.env` holds secret keys. It is in `.gitignore`, so it is never uploaded to GitHub.
- Plaid runs in Sandbox mode only. No real bank accounts are used. To connect the demo bank, pick **First Gingham Credit Union** and log in with `custom_demo3` / `pass_good`.
- Demo login: `demo@ufl.edu` / `demo123`.
- Passwords are hashed with SHA-256. A real app should use a stronger method like bcrypt.