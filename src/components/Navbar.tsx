interface NavbarProps {
    setCurrentPage: (page: string) => void;
    currentPage: string;
  }
  
  function Navbar({ setCurrentPage, currentPage }: NavbarProps) {
    return (
      <nav>
        <h2>FinanceWise</h2>
  
        <div>
          <button onClick={() => setCurrentPage("home")}>Home</button>
          <button onClick={() => setCurrentPage("dashboard")}>Dashboard</button>
        </div>
      </nav>
    );
  }
  
  export default Navbar;