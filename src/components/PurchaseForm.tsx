import { useState, type FormEvent } from "react";

function PurchaseForm() {
  const [itemName, setItemName] = useState("");
  const [price, setPrice] = useState("");
  const [category, setCategory] = useState("Technology");
  const [savings, setSavings] = useState("");
  const [answer, setAnswer] = useState("");
  const [error, setError] = useState("");

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setAnswer("");
    setError("");

    try {
      const res = await fetch("http://localhost:8000/check-purchase", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          item_name: itemName,
          price: Number(price),
          category: category,
          savings: Number(savings),
        }),
      });
      const data = await res.json();

      if (!res.ok) {
        setError("Please check your inputs");
        return;
      }

      setAnswer(data.answer);
    } catch {
      setError("Could not connect to the server");
    }
  }

  return (
    <div>
      <h1>Should I Buy This?</h1>

      <form onSubmit={handleSubmit}>
        <div>
          <label>What are you buying?</label>
          <input
            type="text"
            // placeholder="Item Name"
            value={itemName}
            onChange={(e) => setItemName(e.target.value)}
            required
          />
        </div>

        <div>
          <label>Price</label>
          <input
            type="number"
            // placeholder="Item Price"
            value={price}
            onChange={(e) => setPrice(e.target.value)}
            required
          />
        </div>

        <div>
          <label>Category</label>
          <select value={category} onChange={(e) => setCategory(e.target.value)}>
            <option>Technology</option>
            <option>Clothing</option>
            <option>Food</option>
            <option>Entertainment</option>
          </select>
        </div>

        <div>
          <label>Your Savings</label>
          <input
            type="number"
            // placeholder="2000"
            value={savings}
            onChange={(e) => setSavings(e.target.value)}
            required
          />
        </div>

        {error && <p className="error">{error}</p>}

        <button type="submit">Analyze Purchase</button>

        {answer && <p className="answer">{answer}</p>}
      </form>
    </div>
  );
}

export default PurchaseForm;