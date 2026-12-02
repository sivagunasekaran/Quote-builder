
import { useState } from "react";

const PEOPLE = [
  "Sourav Dey",
  "Bhavitha Saripalli",
  "Manisha Kumari",
  "Pranita Parab",
];

const RATES = {
  "Team Lead": {
    India: { Standard: 42.33, Premium: 48.56 },
    US: { Standard: 174.15, Premium: 199.52 },
    Mexico: { Standard: 71.44, Premium: 88.99 },
  },
  Developer: {
    India: { Standard: 32.37, Premium: 36.11 },
    US: { Standard: 139.55, Premium: 161.46 },
    Mexico: { Standard: 67.68, Premium: 76.46 },
  },
  "Senior Developer": {
    India: { Standard: 36.11, Premium: 42.33 },
    US: { Standard: 167.23, Premium: 184.53 },
    Mexico: { Standard: 71.44, Premium: 82.72 },
  },
  "Test Analyst": {
    India: { Standard: 28.64, Premium: 34.86 },
    US: { Standard: 128.02, Premium: 148.78 },
    Mexico: { Standard: 67.68, Premium: 76.46 },
  },
  "Test Lead": {
    India: { Standard: 36.11, Premium: 41.09 },
    US: { Standard: 145.32, Premium: 168.38 },
    Mexico: { Standard: 71.44, Premium: 87.74 },
  },
  "Project Manager": {
    India: { Standard: 43.58 },
    US: { Standard: 179.92 },
    Mexico: { Standard: 82.72 },
  },
  "Business Analyst": {
    India: { Standard: 29.88 },
    US: { Standard: 149.93 },
    Mexico: { Standard: 63.92 },
  },
};

const HOURS = { India: 180, US: 160, Mexico: 170 };

const initialRows = [
  {
    acc: "ACC-1559",
    role: "Team Lead",
    tier: "Standard",
    geo: "India",
    person: "Sourav Dey",
    start: "2026-09-01",
    end: "2026-12-31",
    rate: 42.32,
  },
  {
    acc: "ACC-1560",
    role: "Team Lead",
    tier: "Standard",
    geo: "India",
    person: "Bhavitha Saripalli",
    start: "2026-09-01",
    end: "2026-12-31",
    rate: 42.32,
  },
  {
    acc: "ACC-1566",
    role: "Test Analyst",
    tier: "Premium",
    geo: "India",
    person: "Manisha Kumari",
    start: "2026-09-01",
    end: "2026-12-31",
    rate: 34.85,
  },
  {
    acc: "ACC-1567",
    role: "Test Analyst",
    tier: "Premium",
    geo: "India",
    person: "Pranita Parab",
    start: "2026-09-15",
    end: "2026-12-31",
    rate: 34.85,
  },
];

function calculateHours(start, end, geo) {
  if (!start || !end || end < start) return 0;

  const startDate = new Date(`${start}T00:00:00`);
  const endDate = new Date(`${end}T00:00:00`);

  const days = Math.round(
    (endDate - startDate) / 86400000
  );

  return Math.round((days + 1) * (HOURS[geo] / 30) + 3);
}

function money(value) {
  return "$" + value.toLocaleString("en-US", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });
}

export default function LineItems() {
  const [rows, setRows] = useState(initialRows);

  function updateRow(index, field, value) {
    setRows((current) =>
      current.map((row, i) => {
        if (i !== index) return row;

        const updated = { ...row, [field]: value };

        if (["role", "tier", "geo"].includes(field)) {
          updated.rate =
            RATES[updated.role]?.[updated.geo]?.[updated.tier] ?? 0;
        }

        return updated;
      })
    );
  }

  function addRow() {
    const nextId =
      Math.max(
        1567,
        ...rows.map((r) => Number(r.acc.split("-")[1]))
      ) + 1;

    setRows((current) => [
      ...current,
      {
        acc: `ACC-${nextId}`,
        role: "Developer",
        tier: "Standard",
        geo: "India",
        person: "",
        start: "2026-09-01",
        end: "2026-12-31",
        rate: RATES.Developer.India.Standard,
      },
    ]);
  }

  const calculatedRows = rows.map((row) => {
    const hrs = calculateHours(row.start, row.end, row.geo);
    const billings = hrs * Number(row.rate || 0);

    return { ...row, hrs, billings };
  });

  const grandTotal = calculatedRows.reduce(
    (sum, row) => sum + row.billings,
    0
  );

  return (
    <section className="panel">
      <div className="phead">
        <h2>Line items</h2>
        <span className="spacer"></span>
        <button className="btn sm ghost" onClick={addRow}>
          + Add position
        </button>
      </div>

      <div className="pbody tight">
        <div className="tscroll">
          <table className="lines">
            <thead>
              <tr>
                <th>ACC ID</th>
                <th>Role</th>
                <th>Tier</th>
                <th>Geo</th>
                <th>Resource</th>
                <th>Start Date</th>
                <th>End Date</th>
                <th className="r">Hrs</th>
                <th className="r">Rate</th>
                <th className="r">Billings</th>
                <th></th>
              </tr>
            </thead>

            <tbody>
              {calculatedRows.map((row, index) => (
                <tr key={row.acc}>
                  <td className="acc">{row.acc}</td>

                  <td>
                    <select
                      value={row.role}
                      onChange={(e) =>
                        updateRow(index, "role", e.target.value)
                      }
                    >
                      {Object.keys(RATES).map((role) => (
                        <option key={role}>{role}</option>
                      ))}
                    </select>
                  </td>

                  <td>
                    <select
                      value={row.tier}
                      onChange={(e) =>
                        updateRow(index, "tier", e.target.value)
                      }
                    >
                      <option>Standard</option>
                      <option>Premium</option>
                    </select>
                  </td>

                  <td>
                    <select
                      value={row.geo}
                      onChange={(e) =>
                        updateRow(index, "geo", e.target.value)
                      }
                    >
                      <option value="India">Offshore</option>
                      <option value="US">Onshore</option>
                      <option value="Mexico">Nearshore</option>
                    </select>
                  </td>

                  <td>
                    <select
                      className="w-person"
                      value={row.person}
                      onChange={(e) =>
                        updateRow(index, "person", e.target.value)
                      }
                    >
                      <option value="">TBD — unstaffed</option>
                      {PEOPLE.map((person) => (
                        <option key={person}>{person}</option>
                      ))}
                    </select>
                  </td>

                  <td>
                    <input
                      type="date"
                      className="w-date"
                      value={row.start}
                      max={row.end || undefined}
                      onChange={(e) =>
                        updateRow(index, "start", e.target.value)
                      }
                    />
                  </td>

                  <td>
                    <input
                      type="date"
                      className="w-date"
                      value={row.end}
                      min={row.start || undefined}
                      onChange={(e) =>
                        updateRow(index, "end", e.target.value)
                      }
                    />
                  </td>

                  <td className="num-cell r">{row.hrs}</td>

                  <td className="r">
                    <input
                      className="num w-rate"
                      type="number"
                      step="0.01"
                      value={row.rate}
                      onChange={(e) =>
                        updateRow(index, "rate", e.target.value)
                      }
                    />
                  </td>

                  <td className="num-cell r bill">
                    {money(row.billings)}
                  </td>

                  <td>
                    <button
                      className="rowdel"
                      title="Remove position"
                      onClick={() =>
                        setRows((current) =>
                          current.filter((_, i) => i !== index)
                        )
                      }
                    >
                      ×
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="totalbar">
          <span className="lbl">Grand total</span>
          <span className="sub">
            {rows.length} positions
          </span>
          <span className="val">{money(grandTotal)}</span>
        </div>
      </div>
    </section>
  );
}
