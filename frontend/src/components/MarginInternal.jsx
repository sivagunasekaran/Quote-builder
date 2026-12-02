
const END_DATE = "2026-12-31";

const HOURS_PER_MONTH = {
  India: 180,
  US: 160,
  Mexico: 170,
};

const SAMPLE_ROWS = [
  {
    acc: "ACC-1559",
    role: "Team Lead",
    geo: "India",
    start: "2026-09-01",
    rate: 42.32,
  },
  {
    acc: "ACC-1560",
    role: "Team Lead",
    geo: "India",
    start: "2026-09-01",
    rate: 42.32,
  },
  {
    acc: "ACC-1566",
    role: "Test Analyst",
    geo: "India",
    start: "2026-09-01",
    rate: 34.85,
  },
  {
    acc: "ACC-1567",
    role: "Test Analyst",
    geo: "India",
    start: "2026-09-15",
    rate: 34.85,
  },
];

const round2 = (value) => Math.round(value * 100) / 100;

const money = (value) =>
  "$" +
  Number(value).toLocaleString("en-US", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });

function calculateHours(row) {
  const days = Math.round(
    (new Date(END_DATE) - new Date(row.start)) / 86400000
  );

  if (days < 0) return 0;

  // AIL convention from the original HTML.
  return Math.round(
    (days + 1) * (HOURS_PER_MONTH[row.geo] / 30) + 3
  );
}

function calculateMargin() {
  const rows = SAMPLE_ROWS.map((row) => {
    const hrs = calculateHours(row);
    const payroll = round2(row.rate * 0.55 * hrs);
    const billings = round2(row.rate * hrs);

    return {
      ...row,
      hrs,
      payroll,
      billings,
    };
  });

  const billings = round2(
    rows.reduce((sum, row) => sum + row.billings, 0)
  );

  const payroll = round2(
    rows.reduce((sum, row) => sum + row.payroll, 0)
  );

  const totalHours = rows.reduce(
    (sum, row) => sum + row.hrs,
    0
  );

  const weightedRate =
    totalHours > 0
      ? rows.reduce(
          (sum, row) => sum + row.rate * row.hrs,
          0
        ) / totalHours
      : 0;

  const targetLCR = round2(weightedRate * 0.55);

  const cci =
    billings > 0
      ? ((billings - payroll) / billings) * 100
      : null;

  return {
    rows,
    billings,
    payroll,
    targetLCR,
    cci,
  };
}

export default function MarginInternal() {
  const result = calculateMargin();

  return (
    <section className="panel">
      <div className="phead">
        <h2>Margin · internal</h2>
      </div>

      <div className="pbody">
        <div className="locked">
          <b>Never leaves this screen</b>
          LCR, payroll and CCI are Accenture-confidential.
          The row model behind both templates has no fields
          for them, so they cannot render into an outbound email.
        </div>

        <div className="kv">
          <span className="k">Billings</span>
          <span className="v">{money(result.billings)}</span>
        </div>

        <div className="kv">
          <span className="k">Target LCR (55%)</span>
          <span className="v">{money(result.targetLCR)}/hr</span>
        </div>

        <div className="kv">
          <span className="k">Payroll cost</span>
          <span className="v">{money(result.payroll)}</span>
        </div>

        <div className="kv">
          <span className="k">CCI %</span>
          <span className="v">
            {result.cci === null
              ? "—"
              : `${result.cci.toFixed(1)}%`}
          </span>
        </div>

        <p className="note margin-note">
          CCI lands on 45.0% for every quote — that is the
          formula being circular, not the deal being identical.
          Needs either contract revenue or actual payroll to
          mean anything.
        </p>
      </div>
    </section>
  );
}
