import { useEffect, useState } from "react";

interface Transaction {
  place: string;
  amount: number;
}

interface DashboardData {
  savings: number;
  monthly_spending: number;
  transactions: Transaction[];
}

function Dashboard() {
  const [data, setData] = useState<DashboardData | null>(null);
  const [error, setError] = useState("");

  // Runs one time, when the Dashboard page opens
  useEffect(() => {
    fetch("http://localhost:8000/dashboard")
      .then((res) => res.json())
      .then((result) => setData(result))
      .catch(() => setError("Could not connect to the server"));
  }, []);

  if (error) {
    return <p className="error">{error}</p>;
  }

  if (data === null) {
    return <p>Loading...</p>;
  }

  return (
    <div>
      <h1>Your Dashboard</h1>

      <div>
        <div>
          <h3>Savings</h3>
          <p>${data.savings.toLocaleString()}</p>
        </div>

        <div>
          <h3>Monthly Spending</h3>
          <p>${data.monthly_spending.toLocaleString()}</p>
        </div>
      </div>

      <h2>Recent Transactions</h2>

      <ul>
        {data.transactions.map((t) => (
          <li key={t.place}>
            {t.place} - ${t.amount.toFixed(2)}
          </li>
        ))}
      </ul>
    </div>
  );
}

export default Dashboard;