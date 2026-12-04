import { useState } from "react";

const money = (value) =>
  value == null
    ? "—"
    : `$${Number(value).toLocaleString("en-US", {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2,
      })}`;

function rowFromLine(line, businessSectionId) {
  return {
    ...line,
    business_section_id: line.business_section_id || businessSectionId,
    role_id: String(line.role_id || ""),
    tier_id: line.tier_id ? String(line.tier_id) : "",
    geo_location_id: line.geo_location_id
      ? String(line.geo_location_id)
      : "",
    employee_id: line.employee_id ? String(line.employee_id) : "",
    previewRate: null,
    dirty: false,
  };
}

export default function LineItems({
  quote,
  lines,
  roles,
  employees,
  tiers,
  geoLocations,
  businessSections,
  rateCards = [],
  selectedBusinessSection,
  defaultBusinessSectionId,
  onAdd,
  onSave,
  onDelete,
  onRatePreview,
  busy,
}) {
  const [rows, setRows] = useState([]);
  const editable = quote?.status === "DRAFT";
  const defaultSection = selectedBusinessSection || businessSections[0];
  const [initialRows] = useState(() =>
    lines.map((line) => rowFromLine(line, defaultBusinessSectionId)),
  );
  const displayedRows = rows.length > 0 ? rows : initialRows;

  function updateRow(index, field, value) {
    const updated = { ...displayedRows[index], [field]: value, dirty: true };
    if (field === "business_section_id" && !sectionSupportsTiers(value)) {
      updated.tier_id = "";
    }

    setRows((current) => {
      const source = current.length > 0 ? current : initialRows;
      return source.map((row, rowIndex) =>
        rowIndex === index ? updated : row,
      );
    });

    if (
      ["role_id", "tier_id", "geo_location_id", "business_section_id"].includes(
        field,
      ) &&
      updated.role_id &&
      updated.geo_location_id &&
      (!sectionSupportsTiers(updated.business_section_id) ||
        updated.tier_id) &&
      quote?.rate_card_year
    ) {
      onRatePreview(updated).then((rateCard) => {
        if (!rateCard) return;
        setRows((current) =>
          current.map((row, rowIndex) =>
            rowIndex === index
              ? { ...row, previewRate: rateCard.bill_rate }
              : row,
          ),
        );
      });
    }
  }

  function sectionSupportsTiers(sectionId) {
    return businessSections.find(
      (section) => section.id === Number(sectionId),
    )?.supports_tiers;
  }

  function addPosition() {
    if (!roles.length || !geoLocations.length || !rateCards.length) return;
    const defaultRateCard =
      rateCards.find(
        (rateCard) =>
          rateCard.business_section_id === defaultSection?.id,
      ) || rateCards[0];
    const rateCardSection = businessSections.find(
      (section) => section.id === defaultRateCard.business_section_id,
    );
    onAdd({
      role_id: defaultRateCard.role_id,
      business_section_id: defaultRateCard.business_section_id,
      geo_location_id: defaultRateCard.geo_location_id,
      tier_id: rateCardSection?.supports_tiers
        ? defaultRateCard.tier_id
        : null,
      employee_id: null,
      start_date: quote.start_date,
      end_date: quote.end_date,
    });
  }

  const columns = 12;

  return (
    <section className="panel">
      <div className="phead">
        <h2>Line items</h2>
        <span className="spacer"></span>
        <button
          type="button"
          className="btn sm ghost"
          onClick={addPosition}
          disabled={
            !editable ||
            busy ||
            !quote?.start_date ||
            !quote?.end_date ||
            !quote?.rate_card_year ||
            !roles.length ||
            !geoLocations.length ||
            !businessSections.length ||
            !rateCards.length
          }
        >
          + Add position
        </button>
      </div>

      <div className="pbody tight">
        {!quote ? (
          <p className="note empty-lines">
            Create or open a draft quote before adding positions.
          </p>
        ) : (
          <>
            <div className="tscroll">
              <table className="lines">
                <thead>
                  <tr>
                    <th>ACC ID</th>
                    <th>Business section</th>
                    <th>Role</th>
                    <th>Tier</th>
                    <th>Geo</th>
                    <th>Resource</th>
                    <th>Start date</th>
                    <th>End date</th>
                    <th className="r">Hours</th>
                    <th className="r">Rate</th>
                    <th className="r">Billings</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {displayedRows.length === 0 ? (
                    <tr>
                      <td className="empty-lines" colSpan={columns}>
                        No positions yet. Add a position to calculate its
                        effort and billings from the configured rate card.
                      </td>
                    </tr>
                  ) : (
                    displayedRows.map((row, index) => {
                      const section = businessSections.find(
                        (item) =>
                          item.id === Number(row.business_section_id),
                      );
                      const supportsTiers = section?.supports_tiers !== false;
                      return (
                        <tr key={row.id}>
                          <td className="acc">
                            {row.position_acc_id || `Line ${row.line_number}`}
                            <span className="line-status">{row.status}</span>
                          </td>
                          <td>
                            <select
                              value={row.business_section_id || ""}
                              disabled={!editable || busy}
                              onChange={(event) =>
                                updateRow(
                                  index,
                                  "business_section_id",
                                  Number(event.target.value),
                                )
                              }
                            >
                              {businessSections.map((item) => (
                                <option key={item.id} value={item.id}>
                                  {item.section_name}
                                </option>
                              ))}
                              {!section && (
                                <option
                                  value={row.business_section_id}
                                  disabled
                                >
                                  Unknown section ({row.business_section_id})
                                </option>
                              )}
                            </select>
                          </td>
                          <td>
                            <select
                              value={row.role_id}
                              disabled={!editable || busy}
                              onChange={(event) =>
                                updateRow(index, "role_id", event.target.value)
                              }
                            >
                              {roles.map((role) => (
                                <option key={role.id} value={role.id}>
                                  {role.role_name}
                                </option>
                              ))}
                            </select>
                          </td>
                          <td>
                            <select
                              value={row.tier_id}
                              disabled={!editable || busy || !supportsTiers}
                              onChange={(event) =>
                                updateRow(index, "tier_id", event.target.value)
                              }
                            >
                              {!supportsTiers && (
                                <option value="">Not applicable</option>
                              )}
                              {supportsTiers &&
                                tiers.map((tier) => (
                                  <option key={tier.id} value={tier.id}>
                                    {tier.tier_name}
                                  </option>
                                ))}
                            </select>
                          </td>
                          <td>
                            <select
                              value={row.geo_location_id}
                              disabled={!editable || busy}
                              onChange={(event) =>
                                updateRow(
                                  index,
                                  "geo_location_id",
                                  event.target.value,
                                )
                              }
                            >
                              {geoLocations.map((location) => (
                                <option key={location.id} value={location.id}>
                                  {location.geo_name}
                                </option>
                              ))}
                            </select>
                          </td>
                          <td>
                            <select
                              className="w-person"
                              value={row.employee_id}
                              disabled={!editable || busy}
                              onChange={(event) =>
                                updateRow(
                                  index,
                                  "employee_id",
                                  event.target.value,
                                )
                              }
                            >
                              <option value="">TBD — unstaffed</option>
                              {employees.map((employee) => (
                                <option key={employee.id} value={employee.id}>
                                  {employee.employee_name}
                                </option>
                              ))}
                            </select>
                          </td>
                          <td>
                            <input
                              type="date"
                              className="w-date"
                              value={row.start_date || ""}
                              max={row.end_date || undefined}
                              disabled={!editable || busy}
                              onChange={(event) =>
                                updateRow(index, "start_date", event.target.value)
                              }
                            />
                          </td>
                          <td>
                            <input
                              type="date"
                              className="w-date"
                              value={row.end_date || ""}
                              min={row.start_date || undefined}
                              disabled={!editable || busy}
                              onChange={(event) =>
                                updateRow(index, "end_date", event.target.value)
                              }
                            />
                          </td>
                          <td className="num-cell r">
                            {row.effort_hours ?? "—"}
                            {row.dirty && row.effort_hours != null && " *"}
                          </td>
                          <td className="num-cell r">
                            {money(row.previewRate ?? row.bill_rate)}
                          </td>
                          <td className="num-cell r bill">
                            {row.dirty ? "Save to recalculate" : money(row.billing_amount)}
                          </td>
                          <td>
                            <div className="line-actions">
                              <button
                                type="button"
                                className="btn sm"
                                disabled={!editable || busy || !row.dirty}
                                onClick={() =>
                                  onSave(row.id, {
                                    ...row,
                                    bill_rate: row.previewRate ?? row.bill_rate,
                                  })
                                }
                              >
                                Save
                              </button>
                              <button
                                type="button"
                                className="rowdel"
                                title="Remove position"
                                aria-label={`Remove ${row.position_acc_id || `line ${row.line_number}`}`}
                                disabled={!editable || busy}
                                onClick={() => {
                                  if (window.confirm("Remove this position?")) {
                                    onDelete(row.id);
                                  }
                                }}
                              >
                                ×
                              </button>
                            </div>
                          </td>
                        </tr>
                      );
                    })
                  )}
                </tbody>
              </table>
            </div>

            <div className="totalbar">
              <span className="lbl">Grand total</span>
              <span className="sub">{lines.length} positions</span>
              <span className="val">
                {money(
                  lines.reduce(
                    (total, line) =>
                      total + Number(line.billing_amount || 0),
                    0,
                  ),
                )}
              </span>
            </div>
            {displayedRows.some((row) => row.dirty) && (
              <p className="note line-note">
                * Saved effort is shown until you save; saving recalculates
                effort and billings on the server.
              </p>
            )}
          </>
        )}
        {quote &&
          editable &&
          (!quote.start_date ||
            !quote.end_date ||
            !quote.rate_card_year) && (
            <p className="note line-note">
              This draft needs start/end dates and a rate-card year before
              positions can be added.
            </p>
          )}
        {quote &&
          editable &&
          quote.rate_card_year &&
          rateCards.length === 0 && (
            <p className="note line-note">
              No rate cards are configured for {quote.rate_card_year}.
            </p>
          )}
      </div>
    </section>
  );
}
