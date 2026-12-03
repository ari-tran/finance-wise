import type { Page } from "../App";

interface NavbarProps {
  page: Page;
  setPage: (page: Page) => void;
  userName: string;
  onLogout: () => void;
}

function Navbar({ page, setPage, userName, onLogout }: NavbarProps) {
  // A nav button that is highlighted when you are on its page.
  const link = (target: Page, label: string) => (
    <button
      className={page === target ? "nav-link active" : "nav-link"}
      onClick={() => setPage(target)}
    >
      {label}
    </button>
  );

  return (
    <nav>
      <button className="logo" onClick={() => setPage("home")}>
        Finance<span>Wise</span>
      </button>

      <div className="nav-links">
        {link("home", "Home")}
        {link("dashboard", "Dashboard")}
        {link("purchase", "Analyze")}
        {link("bank", "Bank")}
        {userName ? (
          <button className="nav-link outline" onClick={onLogout}>
            Log out ({userName})
          </button>
        ) : (
          <button className="nav-link outline" onClick={() => setPage("login")}>
            Log in
          </button>
        )}
      </div>
    </nav>
  );
}

export default Navbar;
