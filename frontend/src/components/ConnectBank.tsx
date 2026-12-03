import { useEffect, useState } from "react";
import { usePlaidLink, type PlaidLinkError, type PlaidLinkOnSuccessMetadata } from "react-plaid-link";
import { errorText, getJson, postJson } from "../api";

interface Bank {
  id: number;
  institution_name: string | null;
  last_synced_at: string | null;
}

interface ConnectBankProps {
  userId: number | null; // null = not logged in
}

// Steps:
//   1. Get a link_token from the backend when the page opens.
//   2. "Connect a bank" opens Plaid's pop-up with it.
//   3. After the user logs in, Plaid gives us a public_token.
//   4. The backend trades it for an access_token and saves the bank.
//   5. Import the bank's accounts and transactions.
function ConnectBank({ userId }: ConnectBankProps) {
  const [linkToken, setLinkToken] = useState<string | null>(null);
  const [banks, setBanks] = useState<Bank[]>([]);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function getLinkToken() {
    if (userId === null) return;
    try {
      const data = await postJson("/plaid/link-token", { user_id: userId });
      setLinkToken(data.link_token);
    } catch (err) {
      setError(errorText(err));
    }
  }

  async function loadBanks() {
    if (userId === null) return;
    try {
      setBanks(await getJson(`/plaid/banks/${userId}`));
    } catch {
      // The list just stays empty.
    }
  }

  // When the page opens: get a link_token and the list of banks.
  useEffect(() => {
    if (userId === null) return;
    postJson("/plaid/link-token", { user_id: userId })
      .then((data) => setLinkToken(data.link_token))
      .catch((err) => setError(errorText(err)));
    getJson(`/plaid/banks/${userId}`)
      .then(setBanks)
      .catch(() => {});
  }, [userId]);

  async function importData() {
    if (userId === null) return;
    setBusy(true);
    setError("");
    setMessage("Importing from your bank...");
    try {
      const data = await postJson(`/plaid/import/${userId}`);
      let text = `Imported ${data.accounts_saved} accounts and ${data.transactions_saved} transactions.`;
      if (data.transactions_removed > 0) {
        text += ` Removed ${data.transactions_removed} the bank took back.`;
      }
      for (const bank of data.banks) {
        if (bank.note !== "Done") text += ` ${bank.note}`;
      }
      setMessage(text);
      loadBanks(); // updates "Last import"
    } catch (err) {
      setMessage("");
      setError(errorText(err));
    } finally {
      setBusy(false);
    }
  }

  // Plaid calls this after the user picks a bank and logs in.
  async function handleSuccess(publicToken: string | null, metadata: PlaidLinkOnSuccessMetadata) {
    if (userId === null || publicToken === null) return;
    setError("");
    setMessage("Saving your bank...");
    try {
      await postJson("/plaid/exchange", {
        user_id: userId,
        public_token: publicToken,
        institution_name: metadata.institution?.name ?? null,
      });
      loadBanks();
      getLinkToken(); // each link_token works only once
      await importData();
    } catch (err) {
      setMessage("");
      setError(errorText(err));
    }
  }

  // Plaid calls this when the pop-up closes. plaidError is null if the user just closed it.
  function handleExit(plaidError: PlaidLinkError | null) {
    if (plaidError) setError(plaidError.display_message || plaidError.error_message);
  }

  // "ready" turns true once Plaid's pop-up has loaded.
  const { open, ready } = usePlaidLink({
    token: linkToken,
    onSuccess: handleSuccess,
    onExit: handleExit,
  });

  if (userId === null) {
    return (
      <section className="page narrow">
        <h1>Your bank</h1>
        <p className="subtitle">Log in to connect a bank.</p>
      </section>
    );
  }

  return (
    <section className="page narrow">
      <h1>Your bank</h1>
      <p className="subtitle">
        Connect a bank to bring in your accounts and spending. This is Plaid's test mode, so only
        fake banks work. Pick <b>First Gingham Credit Union</b> and log in with{" "}
        <b>custom_demo3</b> and password <b>pass_good</b>.
      </p>

      <div className="center">
        <button onClick={() => open()} disabled={!ready || busy}>
          Connect a bank
        </button>
      </div>

      {error && <p className="error">{error}</p>}
      {message && <p className="note">{message}</p>}

      <section className="panel">
        <h2>Connected banks</h2>
        {banks.length === 0 ? (
          <p className="empty">No banks connected yet.</p>
        ) : (
          <>
            <ul className="list">
              {banks.map((bank) => (
                <li key={bank.id} className="row">
                  <span>{bank.institution_name || "Bank"}</span>
                  <span className="muted">
                    {bank.last_synced_at
                      ? `Last import: ${new Date(bank.last_synced_at).toLocaleString()}`
                      : "Not imported yet"}
                  </span>
                </li>
              ))}
            </ul>
            <button className="secondary" onClick={importData} disabled={busy}>
              {busy ? "Importing..." : "Import new transactions"}
            </button>
          </>
        )}
      </section>
    </section>
  );
}

export default ConnectBank;
