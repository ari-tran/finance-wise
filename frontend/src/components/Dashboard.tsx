import { useEffect, useState } from "react";
import { decisionLabel, getJson, money, type Decision } from "../api";

interface Summary {
  liquid_savings: number;
  savings_floor: number;
  bills_left_this_month: number;
  monthly_income: number;
  monthly_bills: number;
  monthly_other_spending: number;
  monthly_leftover: number;
}

interface Transaction {
  id: number;
  txn_date: string;
  merchant: string | null;
  category: string;
  amount: number;
  bill_name: string | null;
}

interface Bill {
  id: number;
  name: string;
  monthly_amount: number;
  due_day: number | null;
  is_paid: boolean;
  last_paid?: string; // only for bills that came from the bank
}

interface Check {
  id: number;
  item_name: string;
  price: number;
  decision: Decision;
  months_to_save: number | null;
}

interface DashboardData {
  summary: Summary;
  transactions: Transaction[];
  bills: Bill[];
  checks: Check[];
}

interface DashboardProps {
  userId: number | null;
}

function Dashboard({ userId }: DashboardProps) {
  const [data, setData] = useState<DashboardData | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    if (userId === null) return;
    getJson(`/dashboard/${userId}`)
      .then(setData)
      .catch(() => setError("Could not load your dashboard"));
  }, [userId]);

  if (userId === null) {
    return (
      <div className="page narrow">
        <h1>Your dashboard</h1>
        <p className="subtitle">Please log in to see your dashboard.</p>
      </div>
    );
  }
  if (error) {
    return (
      <div className="page narrow">
        <p className="error">{error}</p>
      </div>
    );
  }
  if (data === null) {
    return (
      <div className="page narrow">
        <p className="subtitle">Loading...</p>
      </div>
    );
  }

  const s = data.summary;
  const spare = Math.max(s.liquid_savings - s.savings_floor - s.bills_left_this_month, 0);

  return (
    <div className="page">
      <h1>Your dashboard</h1>
      <p className="subtitle">A quick look at where your money stands.</p>

      <div className="cards">
        <div className="card featured">
          <h3>Spare savings</h3>
          <p className="big">{money(spare)}</p>
          <small>Safe to spend after your safety amount and unpaid bills</small>
        </div>
        <div className="card">
          <h3>Total savings</h3>
          <p className="big">{money(s.liquid_savings)}</p>
        </div>
        <div className="card">
          <h3>Left over each month</h3>
          <p className={s.monthly_leftover < 0 ? "big negative" : "big"}>
            {money(s.monthly_leftover)}
          </p>
        </div>
        <div className="card">
          <h3>Monthly income</h3>
          <p className="big">{money(s.monthly_income)}</p>
        </div>
        <div className="card">
          <h3>Monthly bills</h3>
          <p className="big">{money(s.monthly_bills)}</p>
        </div>
        <div className="card">
          <h3>Other spending</h3>
          <p className="big">{money(s.monthly_other_spending)}</p>
          <small>Average of the last 3 months</small>
        </div>
      </div>

      <div className="columns">
        <section className="panel">
          <h2>Recent transactions</h2>
          {data.transactions.length === 0 ? (
            <p className="empty">No transactions yet. Connect a bank on the Bank page.</p>
          ) : (
            <ul className="list">
              {data.transactions.map((t) => (
                <li key={t.id} className="row">
                  <span>
                    <span className="name">{t.bill_name || t.merchant || t.category}</span>
                    <span className="muted small">{t.txn_date}</span>
                  </span>
                  <span className={t.amount < 0 ? "money-out" : "money-in"}>{money(t.amount)}</span>
                </li>
              ))}
            </ul>
          )}
        </section>

        <div className="stack">
          <section className="panel">
            <h2>Bills this month</h2>
            {data.bills.length === 0 ? (
              <p className="empty">No bills yet.</p>
            ) : (
              <ul className="list">
                {data.bills.map((b) => (
                  <li key={b.id} className="row">
                    <span>
                      <span className="name">{b.name}</span>
                      <span className="muted small">
                        {money(b.monthly_amount)}
                        {b.due_day && ` · due day ${b.due_day}`}
                        {b.last_paid && ` · last paid ${b.last_paid}`}
                      </span>
                    </span>
                    <span className={b.is_paid ? "pill buy" : "pill wait"}>
                      {b.is_paid ? "Paid" : "Not paid"}
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </section>

          <section className="panel">
            <h2>Recent purchase checks</h2>
            {data.checks.length === 0 ? (
              <p className="empty">No checks yet.</p>
            ) : (
              <ul className="list">
                {data.checks.map((c) => (
                  <li key={c.id} className="row">
                    <span>
                      <span className="name">{c.item_name}</span>
                      <span className="muted small">
                        {money(c.price)}
                        {c.months_to_save !== null && ` · about ${c.months_to_save} months`}
                      </span>
                    </span>
                    <span className={`pill ${c.decision}`}>{decisionLabel[c.decision]}</span>
                  </li>
                ))}
              </ul>
            )}
          </section>
        </div>
      </div>
    </div>
  );
}

export default Dashboard;
