
import { useState } from "react";

export default function QuoteSetup() {
  const [location, setLocation] = useState("Offshore");
  const [startDate, setStartDate] = useState("2026-09-01");
  const [endDate, setEndDate] = useState("2026-12-31");

  return (
    <section className="panel">
      <div className="phead">
        <h2>Quote setup</h2>
        <span className="spacer"></span>
        <span className="note">
          {startDate} → {endDate}
        </span>
      </div>

      <div className="pbody">
        <div className="setup-grid">
          <div className="field">
            <label>ART</label>
            <input defaultValue="ART-2026-001" />
          </div>

          <div className="field">
            <label>Delivery Lead</label>
            <input defaultValue="Jason Barrios" />
          </div>

          <div className="field">
            <label>Location</label>
            <select
              value={location}
              onChange={(e) => setLocation(e.target.value)}
            >
              <option>Offshore</option>
              <option>Onshore</option>
              <option>Nearshore</option>
            </select>
          </div>

          <div className="field">
            <label>Default start</label>
            <input
              type="date"
              value={startDate}
              max={endDate}
              onChange={(e) => setStartDate(e.target.value)}
            />
          </div>

          <div className="field">
            <label>Default end</label>
            <input
              type="date"
              value={endDate}
              min={startDate}
              onChange={(e) => setEndDate(e.target.value)}
            />
          </div>

          <div className="field">
            <label>Rate year</label>
            <select defaultValue="2026">
              <option>2026</option>
              <option>2025</option>
              <option>2024</option>
              <option>2023</option>
            </select>
          </div>
        </div>
      </div>
    </section>
  );
}
