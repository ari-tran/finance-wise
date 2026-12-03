import type { Page } from "../App";

interface HomeProps {
  setPage: (page: Page) => void;
}

function Home({ setPage }: HomeProps) {
  return (
    <main className="hero">
      <p className="eyebrow">Your money, made simple</p>
      <h1>Make smarter purchase decisions.</h1>
      <p className="subtitle">
        See how a purchase could affect your finances before you spend. We look at your
        income, bills, and savings, then tell you to buy, wait, or skip it.
      </p>
      <div className="hero-buttons">
        <button onClick={() => setPage("purchase")}>Analyze a purchase</button>
        <button className="secondary" onClick={() => setPage("dashboard")}>
          See my dashboard
        </button>
      </div>
    </main>
  );
}

export default Home;
