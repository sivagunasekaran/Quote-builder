
function Header() {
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
          <span className="chip hot">
            Prototype — not wired to CRT
          </span>

          <span className="chip">
            Rate card 2026
          </span>

          <button className="btn sm">
            Replay the $10 error
          </button>
        </div>
      </div>
    </header>
  );
}

export default Header;
