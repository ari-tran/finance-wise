import "./App.css";
import { useState } from "react";
import Navbar from "./components/Navbar";
import Dashboard from "./components/Dashboard";
import PurchaseForm from "./components/PurchaseForm";

function App() {
  const [currentPage, setCurrentPage] = useState("home");

  return (
    <div>
      <Navbar setCurrentPage={setCurrentPage} currentPage={currentPage} />

      {currentPage === "home" && (
        <main>
          <h1>Make smarter purchase decisions.</h1>
          <p>See how a purchase could affect your finances before you spend.</p>
          <button onClick={() => setCurrentPage("purchase")}>Analyze a Purchase</button>
        </main>
      )}

      {currentPage === "dashboard" && <Dashboard />}

      {currentPage === "purchase" && <PurchaseForm />}
    </div>
  );
}

export default App;