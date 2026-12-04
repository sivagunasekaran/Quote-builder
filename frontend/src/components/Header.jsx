
function Header({ connected, loading }) {
  return (
    <header className="topbar">
      <div className="topbar-in">
        <div className="brand">
          <h1>Quote Builder</h1>
          <span className="acct">
            Empower Retirement · Schedule 5
          </span>
        </div>

        <div className="proto">
          <span className={`chip ${connected ? "connected" : "hot"}`}>
            {loading
              ? "Connecting to API…"
              : connected
                ? "API connected"
                : "API unavailable"}
          </span>
        </div>
      </div>
    </header>
  );
}

export default Header;
