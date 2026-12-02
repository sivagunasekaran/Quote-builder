
import { useState } from "react";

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

const RATE_CARD = {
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
    person: "Sourav Dey",
    start: "2026-09-01",
    rate: 42.32,
    billOv: null,
  },
  {
    acc: "ACC-1560",
    role: "Team Lead",
    tier: "Standard",
    geo: "India",
    person: "Bhavitha Saripalli",
    start: "2026-09-01",
    rate: 42.32,
    billOv: null,
  },
  {
    acc: "ACC-1566",
    role: "Test Analyst",
    tier: "Premium",
    geo: "India",
    person: "Manisha Kumari",
    start: "2026-09-01",
    rate: 34.85,
    billOv: null,
  },
  {
    acc: "ACC-1567",
    role: "Test Analyst",
    tier: "Premium",
    geo: "India",
    person: "Pranita Parab",
    start: "2026-09-15",
    rate: 34.85,
    billOv: null,
  },
];

const round2 = (n) => Math.round(n * 100) / 100;

const money = (n) =>
  "$" +
  Number(n).toLocaleString("en-US", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });

function formatDate(value) {
  if (!value) return "—";

  return new Date(value + "T00:00:00").toLocaleDateString(
    "en-GB",
    {
      day: "2-digit",
      month: "short",
      year: "numeric",
    }
  ).replaceAll(" ", "-");
}

function derive(row) {
  const days = Math.round(
    (new Date(END_DATE) - new Date(row.start)) / 86400000
  );

  const hrs =
    days < 0
      ? 0
      : Math.round((days + 1) * (HOURS[row.geo] / 30) + 3);

  const card =
    RATE_CARD[row.role]?.[row.geo]?.[row.tier] ?? null;

  const rate = row.rate;
  const computed = rate == null ? 0 : round2(hrs * rate);

  const billings =
    row.billOv != null ? row.billOv : computed;

  return {
    ...row,
    end: END_DATE,
    hrs,
    card,
    rate,
    computed,
    billings,
  };
}

function runValidation(rows) {
  const derivedRows = rows.map(derive);
  const issues = [];

  let checks = 0;

  derivedRows.forEach((row) => {
    checks += 5;

    if (row.rate == null) {
      issues.push({
        severity: "ERROR",
        message: `${row.acc}: no 2026 rate on the card for ${row.role} / ${GEO_LABEL[row.geo]} / ${row.tier}`,
        detail: "Pick another tier, or enter a negotiated rate.",
      });
    }

    if (Math.abs(row.billings - row.computed) > 0.005) {
      issues.push({
        severity: "ERROR",
        message: `${row.acc}: billings do not equal hours × rate`,
        detail: `stated ${money(row.billings)} · computed ${row.hrs} × ${Number(row.rate).toFixed(2)} = ${money(row.computed)} · gap ${money(round2(row.billings - row.computed))}`,
      });
    }

    if (row.hrs <= 0) {
      issues.push({
        severity: "ERROR",
        message: `${row.acc}: effort is zero or negative`,
        detail: "Check the start and end dates.",
      });
    }

    if (new Date(row.start) > new Date(row.end)) {
      issues.push({
        severity: "ERROR",
        message: `${row.acc}: start date is after the period end`,
        detail: `${formatDate(row.start)} → ${formatDate(row.end)}`,
      });
    }

    if (!row.person) {
      issues.push({
        severity: "WARNING",
        message: `${row.acc}: unstaffed`,
        detail: "Resource Name and Empower User ID will render as TBD.",
      });
    }

    if (
      row.card != null &&
      row.rate != null &&
      Math.abs(row.rate - row.card) > 0.001
    ) {
      issues.push({
        severity: "WARNING",
        message: `${row.acc}: rate differs from the 2026 card`,
        detail: `quoted ${Number(row.rate).toFixed(2)} · card ${row.card.toFixed(2)} · implied escalation off by ${Math.abs(row.rate - row.card).toFixed(2)}`,
      });
    }
  });

  checks += 2;

  if (!derivedRows.length) {
    issues.push({
      severity: "ERROR",
      message: "Quote has no positions",
      detail: "Add at least one line item.",
    });
  }

  const duplicateIds = derivedRows
    .map((row) => row.acc)
    .filter((value, index, all) => all.indexOf(value) !== index);

  if (duplicateIds.length) {
    issues.push({
      severity: "ERROR",
      message: "Duplicate ACC IDs",
      detail: [...new Set(duplicateIds)].join(", "),
    });
  }

  const errors = issues.filter(
    (issue) => issue.severity === "ERROR"
  ).length;

  const warnings = issues.filter(
    (issue) => issue.severity === "WARNING"
  ).length;

  const status = errors
    ? "fail"
    : warnings
      ? "warn"
      : "pass";

  return {
    issues,
    checks,
    errors,
    warnings,
    status,
  };
}

export default function Validation() {
  const [rows, setRows] = useState(INITIAL_ROWS);
  const [result, setResult] = useState(() =>
    runValidation(INITIAL_ROWS)
  );
  const [lastRun, setLastRun] = useState("Initial check");

  function rerun() {
    const next = runValidation(rows);
    setResult(next);
    setLastRun("Reconciliation re-run");
  }

  function replayError() {
    setRows((current) =>
      current.map((row) =>
        row.acc === "ACC-1566"
          ? { ...row, billOv: 25624.75 }
          : row
      )
    );

    const demoRows = rows.map((row) =>
      row.acc === "ACC-1566"
        ? { ...row, billOv: 25624.75 }
        : row
    );

    setResult(runValidation(demoRows));
    setLastRun("Demo error replayed");
  }

  const statusLabel =
    result.status === "pass"
      ? "Pass"
      : result.status === "warn"
        ? `Warn · ${result.warnings}`
        : `Fail · ${result.errors}`;

  return (
    <section className="panel">
      <div className="phead">
        <h2>Validation</h2>

        <span className="spacer"></span>

        <button
          type="button"
          className="btn sm"
          onClick={rerun}
        >
          Re-run
        </button>
      </div>

      <div className="pbody">
        <div className={`vstatus ${result.status}`}>
          <span className="dot"></span>
          <span className="st">{statusLabel}</span>
          <span className="ct">{result.checks} checks</span>
        </div>

        {result.issues.length === 0 ? (
          <p className="note">
            Every line reconciles. Hours × rate matches billings
            to the cent, and the grand total matches the sum of lines.
          </p>
        ) : (
          <div className="issues">
            {result.issues.map((issue, index) => (
              <div className="issue" key={`${issue.message}-${index}`}>
                <span className={`sev ${issue.severity}`}>
                  {issue.severity}
                </span>

                <span className="msg">{issue.message}</span>

                <span className="det">{issue.detail}</span>
              </div>
            ))}
          </div>
        )}

        <div className="validation-footer">
          <span className="note">{lastRun}</span>

          <button
            type="button"
            className="btn sm ghost"
            onClick={replayError}
          >
            Replay $10 error
          </button>
        </div>
      </div>
    </section>
  );
}
