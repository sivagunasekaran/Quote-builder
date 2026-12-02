
import { useState } from "react";

const END_DATE = "2026-12-31";

const people = {
  "Sourav Dey": {
    uid: "dysrvg",
    cc: "20214338",
    ccName: "Workplace Solutions",
    dl: "Jason Barrios",
    pm: "Shweta Jha",
  },
  "Bhavitha Saripalli": {
    uid: "BHVSRP",
    cc: "20571007",
    ccName: "SPS",
    dl: "Garry Kindred",
    pm: "Adam Ross",
  },
  "Manisha Kumari": {
    uid: "MNSJRR",
    cc: "20214338",
    ccName: "Workplace Solutions",
    dl: "Jason Barrios",
    pm: "Shweta Jha",
  },
  "Pranita Parab": {
    uid: "",
    cc: "20214338",
    ccName: "Workplace Solutions",
    dl: "Jason Barrios",
    pm: "Shweta Jha",
  },
};

const rows = [
  {
    acc: "ACC-1559",
    role: "Team Lead",
    geo: "Offshore",
    person: "Sourav Dey",
    start: "2026-09-01",
    rate: 42.32,
  },
  {
    acc: "ACC-1560",
    role: "Team Lead",
    geo: "Offshore",
    person: "Bhavitha Saripalli",
    start: "2026-09-01",
    rate: 42.32,
  },
  {
    acc: "ACC-1566",
    role: "Test Analyst",
    geo: "Offshore",
    person: "Manisha Kumari",
    start: "2026-09-01",
    rate: 34.85,
  },
  {
    acc: "ACC-1567",
    role: "Test Analyst",
    geo: "Offshore",
    person: "Pranita Parab",
    start: "2026-09-15",
    rate: 34.85,
  },
];

const columns = [
  ["acc", "ACC ID", "ACC ID"],
  ["role", "Role", "Role"],
  ["geo", "Location", "Location"],
  ["person", "Resource Name", "Resource"],
  ["uid", "Empower User ID", "User ID"],
  ["start", "Start Date", "Start"],
  ["end", "End Date", "End"],
  ["hrs", "Effort (Hrs)", "Effort"],
  ["rate", "Bill Rate", "Bill Rate"],
  ["billings", "Billings", "Billings"],
  ["cc", "Cost Centre", "Cost Centre"],
  ["ccName", "Cost Centre Name", null],
  ["dl", "DL", "DL"],
  ["pm", "Project Manager", "PM"],
];

const money = (value) =>
  "$" +
  Number(value).toLocaleString("en-US", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });

const formatDate = (value) => {
  const date = new Date(value + "T00:00:00");
  return date
    .toLocaleDateString("en-GB", {
      day: "2-digit",
      month: "short",
      year: "numeric",
    })
    .replaceAll(" ", "-");
};

const escapeHTML = (value) =>
  String(value ?? "").replace(/[&<>"']/g, (char) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;",
  })[char]);

function getRows() {
  return rows.map((row) => {
    const person = people[row.person];
    const days =
      Math.round(
        (new Date(END_DATE) - new Date(row.start)) / 86400000
      ) + 1;

    const hrs = Math.round(days * 6 + 3);

    return {
      ...row,
      ...person,
      end: END_DATE,
      hrs,
      billings: hrs * row.rate,
    };
  });
}

function buildEmailTable(template) {
  const data = getRows();
  const cols = columns.filter(
    (column) => template === "internal" || column[2] !== null
  );

  const headingIndex = template === "internal" ? 1 : 2;
  const total = data.reduce((sum, row) => sum + row.billings, 0);

  const thStyle =
    "background:#4472C4;color:white;font-weight:bold;padding:6px 8px;border:1px solid #2F5496;text-align:left;white-space:nowrap;";

  const tdStyle =
    "padding:5px 8px;border:1px solid #D6DCE4;vertical-align:top;";

  const totalStyle =
    "background:#2F5496;color:white;font-weight:bold;padding:6px 8px;border:1px solid #2F5496;";

  let html =
    '<table style="border-collapse:collapse;font-family:Calibri,Arial,sans-serif;font-size:11px;">';

  if (template === "ail") {
    const title =
      "Jason Barrios-ART-2026-001 - Offshore - 01-Sep-2026 to 31-Dec-2026";

    html += `<tr><td colspan="${cols.length}" style="${totalStyle}font-size:12px;">${escapeHTML(title)}</td></tr>`;
  }

  html += "<tr>";

  cols.forEach((column) => {
    html += `<th style="${thStyle}">${escapeHTML(column[headingIndex])}</th>`;
  });

  html += "</tr>";

  data.forEach((row, index) => {
    const background = index % 2 ? "background:#D9E2F3;" : "";

    html += `<tr style="${background}">`;

    cols.forEach((column) => {
      const key = column[0];
      let value = row[key];

      if (key === "start" || key === "end") {
        value = formatDate(value);
      } else if (key === "rate" || key === "billings") {
        value = money(value);
      } else if (value === null || value === undefined || value === "") {
        value = "TBD";
      }

      const numeric = ["hrs", "rate", "billings"].includes(key);

      html += `<td style="${tdStyle}${numeric ? "text-align:right;" : ""}${background}">${escapeHTML(value)}</td>`;
    });

    html += "</tr>";
  });

  const billingIndex = cols.findIndex(
    (column) => column[0] === "billings"
  );

  html += `<tr>
    <td colspan="${billingIndex}" style="${totalStyle}text-align:right;">Grand Total</td>
    <td style="${totalStyle}text-align:right;">${money(total)}</td>
    <td colspan="${cols.length - billingIndex - 1}" style="${totalStyle}"></td>
  </tr>`;

  html += "</table>";

  return html;
}

export default function EmailPreview() {
  const [template, setTemplate] = useState("ail");
  const [message, setMessage] = useState("");

  const data = getRows();
  const total = data.reduce((sum, row) => sum + row.billings, 0);

  const metadata =
    template === "ail"
      ? [
          ["To", "AIL_Legal@accenture.com"],
          ["Cc", "Venkat Yendluri; Kate Leith; Martin Ferreyra"],
          [
            "Subject",
            `Price Quote — Empower Retirement — ART-2026-001 — ${money(total)}`,
          ],
          ["Columns", "13 · Cost Centre Name dropped · title row added"],
        ]
      : [
          [
            "To",
            "Bhaskar Naidu; Soumya Neelakanta; Ricardo Martinez",
          ],
          ["Cc", "Venkat Yendluri"],
          [
            "Subject",
            "Extension quote for review — ART-2026-001 — 4 positions",
          ],
          ["Columns", "14 · full internal set"],
        ];

  async function copyTable() {
    try {
      await navigator.clipboard.writeText(buildEmailTable(template));
      setMessage("Table HTML copied — paste into Outlook.");
    } catch {
      setMessage("Copy blocked by browser. Please select the table instead.");
    }
  }

  return (
    <section className="panel">
      <div className="phead">
        <h2>Email preview</h2>

        <span className="spacer"></span>

        <div className="tabs">
          <button
            type="button"
            aria-pressed={template === "internal"}
            onClick={() => {
              setTemplate("internal");
              setMessage("");
            }}
          >
            Internal · 14 col
          </button>

          <button
            type="button"
            aria-pressed={template === "ail"}
            onClick={() => {
              setTemplate("ail");
              setMessage("");
            }}
          >
            AIL · 13 col
          </button>
        </div>
      </div>

      <dl className="mailmeta">
        {metadata.map(([label, value]) => (
          <div className="mailmeta-row" key={label}>
            <dt>{label}</dt>
            <dd>{value}</dd>
          </div>
        ))}
      </dl>

      <div className="stage">
        <div
          className="sheet"
          dangerouslySetInnerHTML={{
            __html: buildEmailTable(template),
          }}
        />
      </div>

      <div className="actions">
        <button
          className="btn primary"
          onClick={() =>
            setMessage(
              "Prototype — the real build opens this as an Outlook draft for you to send."
            )
          }
        >
          Open as Outlook draft
        </button>

        <button className="btn" onClick={copyTable}>
          Copy table HTML
        </button>

        <span className="note">
          Nothing sends from here. Review and send from Outlook.
        </span>
      </div>

      {message && (
        <div className="email-message" role="status">
          {message}
        </div>
      )}
    </section>
  );
}
