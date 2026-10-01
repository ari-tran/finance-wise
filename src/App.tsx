import "./App.css";
import { useState } from "react";
import Navbar from "./components/Navbar";
import Dashboard from "./components/Dashboard";
import PurchaseForm from "./components/PurchaseForm";
import Login from "./components/Login";

function App() {
  const [currentPage, setCurrentPage] = useState("home");
  // Load the saved name (if any), so a refresh keeps you logged in
  const [userName, setUserName] = useState(localStorage.getItem("userName") || "");

  function handleLogin(name: string) {
    setUserName(name);
    localStorage.setItem("userName", name);
    setCurrentPage("dashboard");
  }

  function handleLogout() {
    setUserName("");
    localStorage.removeItem("userName");
    setCurrentPage("home");
  }

  return (
    <div>
      <Navbar
        setCurrentPage={setCurrentPage}
        currentPage={currentPage}
        userName={userName}
        onLogout={handleLogout}
      />

      {currentPage === "home" && (
        <main>
          <h1>Make smarter purchase decisions.</h1>
          <p>See how a purchase could affect your finances before you spend.</p>
          <button onClick={() => setCurrentPage("purchase")}>Analyze a Purchase</button>
        </main>
      )}

      {currentPage === "dashboard" && <Dashboard />}

      {currentPage === "purchase" && <PurchaseForm />}

      {currentPage === "login" && <Login onLogin={handleLogin} />}
    </div>
  );
}

export default App;
