import { useState } from "react";
import { getChanges } from "../api";
import type { ChangeReport } from "../types";

export function ChangesView() {
  const [part, setPart] = useState("229");
  const [fromDate, setFromDate] = useState("2023-08-04");
  const [toDate, setToDate] = useState("2023-09-05");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [report, setReport] = useState<ChangeReport | null>(null);

  async function submit() {
    setLoading(true);
    setError(null);
    try {
      const res = await getChanges(part, fromDate, toDate);
      setReport(res);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div>
      <div className="panel">
        <div className="date-row">
          <label className="dim" style={{ fontSize: 13 }}>
            17 CFR part{" "}
            <input
              type="text"
              value={part}
              onChange={(e) => setPart(e.target.value)}
              style={{ width: 60 }}
            />
          </label>
          <label className="dim" style={{ fontSize: 13 }}>
            from{" "}
            <input type="date" value={fromDate} onChange={(e) => setFromDate(e.target.value)} />
          </label>
          <label className="dim" style={{ fontSize: 13 }}>
            to <input type="date" value={toDate} onChange={(e) => setToDate(e.target.value)} />
          </label>
          <button className="primary" onClick={submit} disabled={loading}>
            {loading ? "Diffing..." : "Detect changes"}
          </button>
        </div>
        <p className="dim" style={{ fontSize: 13, marginTop: 10, marginBottom: 0 }}>
          Default range captures the SEC's cybersecurity disclosure rule (§229.106) landing in
          the eCFR text.
        </p>
      </div>

      {error && <div className="error-banner" style={{ marginTop: 16 }}>{error}</div>}

      {report && (
        <>
          <div className="section-title">
            {report.changes.length} changed section{report.changes.length === 1 ? "" : "s"} in
            17 CFR Part {report.part}, {report.from_date} → {report.to_date}
          </div>
          {report.changes.length === 0 && (
            <div className="empty-state">No changes detected in this date range.</div>
          )}
          {report.changes.map((c) => (
            <div className="change-card" key={c.clause_id}>
              <div className="change-header">
                <span className={`badge ${c.change_type}`}>{c.change_type}</span>
                <span className="mono">{c.citation}</span>
              </div>
              <div className="claim-text">{c.summary}</div>

              {c.affected_policy_ids.length > 0 && (
                <div style={{ marginTop: 8 }}>
                  <span className="dim" style={{ fontSize: 12 }}>
                    potentially affected internal policies:
                  </span>
                  <div>
                    {c.affected_policy_ids.map((p) => (
                      <span className="policy-chip" key={p}>
                        {p}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              <details style={{ marginTop: 8 }}>
                <summary>View old / new text</summary>
                {c.old_text && (
                  <div className="diff-old diff-block">
                    <strong className="dim">OLD</strong>
                    {"\n" + c.old_text}
                  </div>
                )}
                {c.new_text && (
                  <div className="diff-new diff-block">
                    <strong className="dim">NEW</strong>
                    {"\n" + c.new_text}
                  </div>
                )}
              </details>
            </div>
          ))}
        </>
      )}
    </div>
  );
}
