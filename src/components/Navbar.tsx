interface NavbarProps {
    setCurrentPage: (page: string) => void;
    currentPage: string;
    userName: string;
    onLogout: () => void;
  }

  function Navbar({ setCurrentPage, userName, onLogout }: NavbarProps) {
    return (
      <nav>
        <h2>FinanceWise</h2>

        <div>
          <button onClick={() => setCurrentPage("home")}>Home</button>
          <button onClick={() => setCurrentPage("dashboard")}>Dashboard</button>
          {userName ? (
            <button onClick={onLogout}>Log Out ({userName})</button>
          ) : (
            <button onClick={() => setCurrentPage("login")}>Log In</button>
          )}
        </div>
      </nav>
    );
  }

  export default Navbar;
