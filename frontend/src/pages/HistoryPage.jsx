import React, { useState } from "react";
import { Download, History, Printer, Trash2 } from "lucide-react";

export default function HistoryPage({ history, onClear }) {
  const [filter, setFilter] = useState("");
  const accepted = history.filter((x) => x.accepted).length;
  const rejected = history.length - accepted;

  const exportCsv = () => {
    if (!history.length) return;
    const headers = ["Date & Time", "Photo File", "Status", "Crop", "Condition", "Confidence"];
    const escapeCsv = (val) => `"${String(val ?? "").replaceAll('"', '""')}"`;
    const rows = history.map((r) => [
      r.time,
      r.filename,
      r.accepted ? "Matched" : "Skipped",
      r.plant,
      r.disease,
      `${(Number(r.confidence || 0) * 100).toFixed(1)}%`,
    ]);
    const csvContent = [headers.map(escapeCsv).join(","), ...rows.map((row) => row.map(escapeCsv).join(","))].join("\n");
    const blob = new Blob([csvContent], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "plantcare_scan_history.csv";
    a.click();
    URL.revokeObjectURL(url);
  };

  const filtered = history.filter((row) => {
    const q = filter.trim().toLowerCase();
    return (
      !q ||
      row.plant?.toLowerCase().includes(q) ||
      row.disease?.toLowerCase().includes(q) ||
      row.filename?.toLowerCase().includes(q)
    );
  });

  return (
    <div>
      <section className="grid-3">
        <div className="stat-card">
          <span>Total Checks</span>
          <strong>{history.length}</strong>
        </div>
        <div className="stat-card">
          <span>Matched Leaves</span>
          <strong>{accepted}</strong>
        </div>
        <div className="stat-card">
          <span>Skipped / Unrecognized</span>
          <strong>{rejected}</strong>
        </div>
      </section>

      <section className="panel">
        <div className="panel-head" style={{ flexWrap: "wrap", gap: 12 }}>
          <div>
            <div className="step">SAVED LOGS</div>
            <h2>Your Leaf Check History</h2>
          </div>
          <div className="no-print" style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
            <input
              value={filter}
              onChange={(e) => setFilter(e.target.value)}
              placeholder="Filter history..."
              style={{
                border: "1px solid #d5e5da",
                borderRadius: 10,
                padding: "8px 12px",
                fontSize: "0.88rem",
              }}
            />
            <button className="secondary" type="button" onClick={exportCsv} disabled={!history.length}>
              <Download size={16} /> Export CSV
            </button>
            <button className="secondary" type="button" onClick={() => window.print()}>
              <Printer size={16} /> Print Summary
            </button>
            <button className="secondary" type="button" onClick={onClear}>
              <Trash2 size={16} /> Clear
            </button>
          </div>
        </div>

        <div style={{ overflowX: "auto" }}>
          <table className="data-table">
            <thead>
              <tr>
                <th>Date &amp; Time</th>
                <th>Photo File</th>
                <th>Status</th>
                <th>Crop</th>
                <th>Condition</th>
                <th>Confidence</th>
              </tr>
            </thead>
            <tbody>
              {filtered.length === 0 ? (
                <tr>
                  <td colSpan={6} style={{ color: "#4f6c5a" }}>
                    <History size={16} style={{ verticalAlign: "middle", marginRight: 6 }} />
                    No checks found yet. Upload a leaf photo in Leaf Diagnosis to save your first report!
                  </td>
                </tr>
              ) : (
                filtered.map((row, idx) => (
                  <tr key={idx}>
                    <td>{row.time}</td>
                    <td>{row.filename}</td>
                    <td style={{ fontWeight: 700, color: row.accepted ? "#15803d" : "#991b1b" }}>
                      {row.accepted ? "Matched" : "Skipped"}
                    </td>
                    <td>{row.plant}</td>
                    <td>{row.disease}</td>
                    <td>{(Number(row.confidence || 0) * 100).toFixed(1)}%</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
