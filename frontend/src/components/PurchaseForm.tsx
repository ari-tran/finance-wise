import { useEffect, useState, type FormEvent } from "react";
import { API, errorText, getJson, money, postJson, type Decision } from "../api";

interface SavedItem {
  id: number;
  name: string;
  price: number;
  category: string;
}

interface CheckResult {
  answer: string;
  decision: Decision;
  spare_savings: number;
  emergency_cushion: number;
  monthly_leftover: number;
  months_to_save: number | null;
}

const resultTitle: Record<Decision, string> = {
  buy: "Yes, you can buy it",
  wait: "Wait and save",
  not_recommended: "Not recommended",
};

const CATEGORIES = ["Technology", "Clothing", "Food", "Entertainment", "Other"];

interface PurchaseFormProps {
  userId: number | null; // null = not logged in
}

function PurchaseForm({ userId }: PurchaseFormProps) {
  const [itemName, setItemName] = useState("");
  const [price, setPrice] = useState("");
  const [category, setCategory] = useState(CATEGORIES[0]);
  const [savings, setSavings] = useState("");
  const [result, setResult] = useState<CheckResult | null>(null);
  const [error, setError] = useState("");

  const [savedItems, setSavedItems] = useState<SavedItem[]>([]);
  const [selectedId, setSelectedId] = useState("");

  const loggedIn = userId !== null;

  async function loadSavedItems() {
    if (!loggedIn) return;
    try {
      setSavedItems(await getJson(`/saved-items/${userId}`));
    } catch {
      // keep the old list
    }
  }

  useEffect(() => {
    if (userId === null) return;
    getJson(`/saved-items/${userId}`)
      .then(setSavedItems)
      .catch(() => {}); // the form still works without the list
  }, [userId]);

  // Picking a saved item fills in the form.
  function pickSavedItem(id: string) {
    setSelectedId(id);
    const item = savedItems.find((i) => i.id === Number(id));
    if (item) {
      setItemName(item.name);
      setPrice(String(item.price));
      setCategory(CATEGORIES.includes(item.category) ? item.category : "Other");
    }
  }

  async function removeSavedItem() {
    if (!loggedIn || selectedId === "") return;
    await fetch(`${API}/saved-items/${userId}/${selectedId}`, { method: "DELETE" });
    setSelectedId("");
    setItemName("");
    setPrice("");
    loadSavedItems();
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setResult(null);
    setError("");
    try {
      const data = await postJson("/check-purchase", {
        item_name: itemName,
        price: Number(price),
        category,
        // Logged-in users are checked with their real accounts, not a typed number.
        savings: loggedIn ? null : Number(savings),
        user_id: userId,
      });
      setResult(data);
      loadSavedItems(); // the item was just saved
    } catch (err) {
      setError(errorText(err));
    }
  }

  return (
    <div className="page narrow">
      <h1>Should I buy this?</h1>
      <p className="subtitle">Tell us what you want, and we'll check it against your budget.</p>

      <form className="panel" onSubmit={handleSubmit}>
        {!loggedIn && (
          <p className="note">Log in to save items so you don't have to type them again.</p>
        )}

        {savedItems.length > 0 && (
          <div className="field">
            <label>Pick a saved item</label>
            <select value={selectedId} onChange={(e) => pickSavedItem(e.target.value)}>
              <option value="">-- New item --</option>
              {savedItems.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.name} ({money(item.price)})
                </option>
              ))}
            </select>
            {selectedId !== "" && (
              <button type="button" className="link-button" onClick={removeSavedItem}>
                Remove from list
              </button>
            )}
          </div>
        )}

        <div className="field">
          <label>What are you buying?</label>
          <input type="text" value={itemName} onChange={(e) => setItemName(e.target.value)} required />
        </div>

        <div className="field">
          <label>Price</label>
          <input
            type="number"
            step="0.01"
            value={price}
            onChange={(e) => setPrice(e.target.value)}
            required
          />
        </div>

        <div className="field">
          <label>Category</label>
          <select value={category} onChange={(e) => setCategory(e.target.value)}>
            {CATEGORIES.map((c) => (
              <option key={c}>{c}</option>
            ))}
          </select>
        </div>

        {!loggedIn && (
          <div className="field">
            <label>Your Savings</label>
            <input
              type="number"
              step="0.01"
              value={savings}
              onChange={(e) => setSavings(e.target.value)}
              required
            />
          </div>
        )}

        {error && <p className="error">{error}</p>}

        <button type="submit" className="full">Analyze purchase</button>

        {result && (
          <div className={`result ${result.decision}`}>
            {loggedIn && <h3>{resultTitle[result.decision]}</h3>}
            <p>{result.answer}</p>
            {loggedIn && (
              <ul className="facts">
                <li>Spare savings: {money(result.spare_savings)}</li>
                <li>Emergency cushion kept: {money(result.emergency_cushion)} (one month of costs)</li>
                <li>Left over each month: {money(result.monthly_leftover)}</li>
                {result.months_to_save !== null && (
                  <li>Time to save: about {result.months_to_save} months</li>
                )}
              </ul>
            )}
          </div>
        )}
      </form>
    </div>
  );
}

export default PurchaseForm;
