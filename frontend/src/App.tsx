import { useState } from "react";
import "./App.css";
import ConnectBank from "./components/ConnectBank";
import Dashboard from "./components/Dashboard";
import Home from "./components/Home";
import Login from "./components/Login";
import Navbar from "./components/Navbar";
import PurchaseForm from "./components/PurchaseForm";

export type Page = "home" | "dashboard" | "purchase" | "bank" | "login";

function App() {
  const [page, setPage] = useState<Page>("home");

  // Saved in the browser so a refresh keeps you logged in.
  const [userName, setUserName] = useState(localStorage.getItem("userName") || "");
  const [userId, setUserId] = useState<number | null>(
    localStorage.getItem("userId") ? Number(localStorage.getItem("userId")) : null
  );

  function handleLogin(name: string, id: number) {
    setUserName(name);
    setUserId(id);
    localStorage.setItem("userName", name);
    localStorage.setItem("userId", String(id));
    setPage("dashboard");
  }

  function handleLogout() {
    setUserName("");
    setUserId(null);
    localStorage.removeItem("userName");
    localStorage.removeItem("userId");
    setPage("home");
  }

  return (
    <div>
      <Navbar page={page} setPage={setPage} userName={userName} onLogout={handleLogout} />

      {page === "home" && <Home setPage={setPage} />}
      {page === "dashboard" && <Dashboard userId={userId} />}
      {page === "purchase" && <PurchaseForm userId={userId} />}
      {page === "bank" && <ConnectBank userId={userId} />}
      {page === "login" && <Login onLogin={handleLogin} />}
    </div>
  );
}

export default App;
