
import { useMemo, useState } from "react";

const END_DATE = "2026-12-31";

const HOURS = {
  India: 180,
  US: 160,
  Mexico: 170,
};

const GEO_LABEL = {
  India: "Offshore",
  US: "Onshore",
  Mexico: "Nearshore",
};

// These are the 2026 card rates for the sample roles in the quote.
const RATES = {
  "Team Lead": {
    India: { Standard: 42.33, Premium: 48.56 },
    US: { Standard: 174.15, Premium: 199.52 },
    Mexico: { Standard: 71.44, Premium: 88.99 },
  },
  "Test Analyst": {
    India: { Standard: 28.64, Premium: 34.86 },
    US: { Standard: 128.02, Premium: 148.78 },
    Mexico: { Standard: 67.68, Premium: 76.46 },
  },
};

const INITIAL_ROWS = [
  {
    acc: "ACC-1559",
    role: "Team Lead",
    tier: "Standard",
    geo: "India",
    start: "2026-09-01",
    rate: 42.32,
  },
  {
    acc: "ACC-1560",
    role: "Team Lead",
    tier: "Standard",
    geo: "India",
    start: "2026-09-01",
    rate: 42.32,
  },
  {
    acc: "ACC-1566",
    role: "Test Analyst",
    tier: "Premium",
    geo: "India",
    start: "2026-09-01",
    rate: 34.85,
  },
  {
    acc: "ACC-1567",
    role: "Test Analyst",
    tier: "Premium",
    geo: "India",
    start: "2026-09-15",
    rate: 34.85,
  },
];

const round2 = (n) => Math.round(n * 100) / 100;

const money = (n) =>
  "$" +
  Math.abs(n).toLocaleString("en-US", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });

const money0 = (n) =>
  "$" + Math.round(n).toLocaleString("en-US");

function hoursFor(start, end, geo) {
  const days = Math.round(
    (new Date(end) - new Date(start)) / 86400000
  );

  if (days < 0) return 0;

  // Original HTML's default AIL convention.
  return Math.round((days + 1) * (HOURS[geo] / 30) + 3);
}

function cardRate(role, geo, tier) {
  return RATES[role]?.[geo]?.[tier] ?? null;
}

function derive(row) {
  const hrs = hoursFor(row.start, END_DATE, row.geo);
  return {
    ...row,
    hrs,
    billings: round2(hrs * row.rate),
  };
}

function getLevers(rows, total, budget) {
  const options = [];

  rows.forEach((row, index) => {
    const current = derive(row);

    // Tier changes
    ["Standard", "Premium"].forEach((tier) => {
      if (tier === row.tier) return;

      const newRate = cardRate(row.role, row.geo, tier);
      if (newRate == null) return;

      const next = {
        ...row,
        tier,
        rate: newRate,
      };

      const nextBillings = derive(next).billings;

      options.push({
        index,
        label: `${row.acc}: ${row.tier} → ${tier}`,
        detail: `${row.role} · ${row.rate.toFixed(2)} → ${newRate.toFixed(2)}/hr`,
        delta: round2(nextBillings - current.billings),
        next,
      });
    });

    // Geography changes
    ["India", "Mexico", "US"].forEach((geo) => {
      if (geo === row.geo) return;

      const newRate = cardRate(row.role, geo, row.tier);
      if (newRate == null) return;

      const next = {
        ...row,
        geo,
        rate: newRate,
      };

      const nextDerived = derive(next);

      options.push({
        index,
        label: `${row.acc}: ${GEO_LABEL[row.geo]} → ${GEO_LABEL[geo]}`,
        detail: `${nextDerived.hrs} hrs × ${newRate.toFixed(2)} (was ${current.hrs} × ${row.rate.toFixed(2)})`,
        delta: round2(nextDerived.billings - current.billings),
        next,
      });
    });

    // Start date changes
    [15, 30].forEach((offset) => {
      const date = new Date(row.start + "T00:00:00");
      date.setDate(date.getDate() + offset);

      const nextStart = [
        date.getFullYear(),
        String(date.getMonth() + 1).padStart(2, "0"),
        String(date.getDate()).padStart(2, "0"),
      ].join("-");

      if (nextStart >= END_DATE) return;

      const next = { ...row, start: nextStart };
      const nextDerived = derive(next);

      options.push({
        index,
        label: `${row.acc}: start +${offset}d`,
        detail: `${nextStart} · ${nextDerived.hrs} hrs (was ${current.hrs})`,
        delta: round2(nextDerived.billings - current.billings),
        next,
      });
    });
  });

  const difference = round2(total - budget);
  const wantedChange = round2(budget - total);

  options.forEach((option) => {
    option.gap = Math.abs(wantedChange - option.delta);
  });

  options.sort((a, b) => a.gap - b.gap);

  const useful = options.filter((option) =>
    difference > 0 ? option.delta < 0 : option.delta > 0
  );

  return (useful.length ? useful : options).slice(0, 5);
}

export default function BudgetWhatIf() {
  const [budgetText, setBudgetText] = useState("105000");
  const [rows, setRows] = useState(INITIAL_ROWS);
  const [message, setMessage] = useState("");

  const budget = Math.max(
    0,
    Number(budgetText.replace(/,/g, "")) || 0
  );

  const calculatedRows = useMemo(
    () => rows.map(derive),
    [rows]
  );

  const total = round2(
    calculatedRows.reduce((sum, row) => sum + row.billings, 0)
  );

  const difference = round2(total - budget);

  const scale = Math.max(total, budget) * 1.12 || 1;
  const quoteWidth = Math.min(100, (total / scale) * 100);
  const targetPosition = Math.min(100, (budget / scale) * 100);

  const levers = useMemo(
    () => getLevers(rows, total, budget),
    [rows, total, budget]
  );

  const status =
    Math.abs(difference) < 0.005
      ? "on"
      : difference > 0
        ? "over"
        : "under";

  function applyLever(lever) {
    setRows((current) =>
      current.map((row, index) =>
        index === lever.index ? lever.next : row
      )
    );

    setMessage(`Applied: ${lever.label}`);
  }

  return (
    <section className="panel">
      <div className="phead">
        <h2>Budget what-if</h2>
      </div>

      <div className="pbody">
        <div className="field budget-field">
          <label htmlFor="target-budget">
            Target budget (USD)
          </label>

          <input
            id="target-budget"
            className="num"
            inputMode="decimal"
            value={budgetText}
            onChange={(e) => {
              setBudgetText(e.target.value);
              setMessage("");
            }}
          />
        </div>

        <div className={`variance ${status}`}>
          <span className="v">
            {difference > 0 ? "+" : difference < 0 ? "−" : ""}
            {money(difference)}
          </span>

          <span className="t">
            {status === "on"
              ? "exactly on budget"
              : status === "over"
                ? "over budget — trim below"
                : "under budget — room to upgrade"}
          </span>
        </div>

        <div className="gauge">
          <div className="gauge-track">
            <div
              className={`gauge-fill ${status}`}
              style={{ width: `${quoteWidth}%` }}
            />

            <div
              className="gauge-target"
              style={{ left: `${targetPosition}%` }}
            />
          </div>

          <div className="gauge-legend">
            <span>$0</span>
            <span>
              Quote {money0(total)} | Target {money0(budget)}
            </span>
          </div>
        </div>

        <div className="phead lever-heading">
          <h2>Levers</h2>
        </div>

        <div className="levers">
          {levers.length === 0 ? (
            <div className="empty">
              No alternative rates on the card for these rows.
            </div>
          ) : (
            levers.map((lever, index) => (
              <button
                className="lever"
                key={`${lever.label}-${index}`}
                onClick={() => applyLever(lever)}
                type="button"
              >
                <span className="lt">{lever.label}</span>

                <span
                  className={`ld ${lever.delta < 0 ? "dn" : "up"}`}
                >
                  {lever.delta < 0 ? "−" : "+"}
                  {money(lever.delta)}
                </span>

                <span className="ls">{lever.detail}</span>
              </button>
            ))
          )}
        </div>

        <p className="note budget-note">
          Each lever recomputes hours and rate. Geography changes both:
          Offshore 180 h/mo, Onshore 160, Nearshore 170. The tool
          proposes; you choose.
        </p>

        {message && (
          <p className="budget-message" role="status">
            {message}
          </p>
        )}
      </div>
    </section>
  );
}
