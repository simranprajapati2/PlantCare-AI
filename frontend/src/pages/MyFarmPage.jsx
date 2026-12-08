import React, { useState } from "react";
import { Plus, Sprout, Trash2 } from "lucide-react";

export default function MyFarmPage({ lang, crops, onAddCrop, onUpdateStatus, onDeleteCrop, onDiagnoseCrop }) {
  const isHi = lang === "hi";
  const [showForm, setShowForm] = useState(false);
  const [name, setName] = useState("");
  const [plot, setPlot] = useState("Plot A");
  const [plantedDate, setPlantedDate] = useState(new Date().toISOString().slice(0, 10));
  const [status, setStatus] = useState("Healthy");

  const submitCrop = (e) => {
    e.preventDefault();
    if (!name.trim()) return;
    onAddCrop({
      id: Date.now().toString(),
      name: name.trim(),
      plot: plot.trim() || "Plot A",
      plantedDate,
      status,
    });
    setName("");
    setShowForm(false);
  };

  const statusColor = (st) => {
    if (st === "Healthy") return "sev-green";
    if (st === "Monitor") return "sev-amber";
    return "sev-red";
  };

  return (
    <div>
      <section className="panel">
        <div className="panel-head">
          <div>
            <div className="step">{isHi ? "मेरा खेत" : "MY FARM & PLOTS"}</div>
            <h2>{isHi ? "अपनी फसलों और खेत की सेहत प्रबंधित करें" : "Manage Your Crops & Track Field Health"}</h2>
            <p>{isHi ? "बुवाई की तारीख और हर खेत की वर्तमान स्थिति रिकॉर्ड करें।" : "Track planting dates, plots, and health status across your farm."}</p>
          </div>
          <button className="primary" style={{ flex: "0 0 auto" }} type="button" onClick={() => setShowForm((s) => !s)}>
            <Plus size={17} /> {isHi ? "फसल जोड़ें" : "Add Crop"}
          </button>
        </div>

        {showForm && (
          <form onSubmit={submitCrop} className="advisory" style={{ marginBottom: 16 }}>
            <div className="grid-4" style={{ marginBottom: 12 }}>
              <label className="auth-field" style={{ marginBottom: 0 }}>
                {isHi ? "फसल का नाम" : "Crop Name"}
                <input value={name} onChange={(e) => setName(e.target.value)} placeholder="e.g. Tomato, Soybean" required />
              </label>
              <label className="auth-field" style={{ marginBottom: 0 }}>
                {isHi ? "खेत / प्लॉट" : "Plot / Field"}
                <input value={plot} onChange={(e) => setPlot(e.target.value)} placeholder="e.g. North Field" />
              </label>
              <label className="auth-field" style={{ marginBottom: 0 }}>
                {isHi ? "बुवाई की तारीख" : "Planting Date"}
                <input type="date" value={plantedDate} onChange={(e) => setPlantedDate(e.target.value)} />
              </label>
              <label className="auth-field" style={{ marginBottom: 0 }}>
                {isHi ? "स्वास्थ्य स्थिति" : "Health Status"}
                <select
                  value={status}
                  onChange={(e) => setStatus(e.target.value)}
                  style={{ border: "1px solid #d5e5da", borderRadius: 10, padding: "11px 13px", background: "#fff" }}
                >
                  <option value="Healthy">Healthy</option>
                  <option value="Monitor">Monitor</option>
                  <option value="Needs Care">Needs Care</option>
                </select>
              </label>
            </div>
            <div style={{ display: "flex", gap: 10 }}>
              <button className="primary" style={{ flex: "0 0 auto" }} type="submit">
                {isHi ? "फसल सेव करें" : "Save Crop"}
              </button>
              <button className="secondary" type="button" onClick={() => setShowForm(false)}>
                {isHi ? "रद्द करें" : "Cancel"}
              </button>
            </div>
          </form>
        )}

        <div className="grid-4" style={{ marginBottom: 0 }}>
          {crops.map((crop) => (
            <div className="farm-card" key={crop.id}>
              <div className="farm-banner">
                <span><Sprout size={20} style={{ verticalAlign: "middle", marginRight: 6 }} />{crop.name}</span>
                <button
                  type="button"
                  onClick={() => onDeleteCrop(crop.id)}
                  title="Remove crop"
                  style={{ background: "rgba(255,255,255,0.2)", border: "none", color: "#fff", borderRadius: 8, padding: "4px 6px", cursor: "pointer" }}
                >
                  <Trash2 size={14} />
                </button>
              </div>
              <div style={{ fontSize: "0.86rem", color: "#4f6c5a" }}>
                <strong>{isHi ? "प्लॉट:" : "Plot:"}</strong> {crop.plot}
              </div>
              <div style={{ fontSize: "0.86rem", color: "#4f6c5a" }}>
                <strong>{isHi ? "बुवाई:" : "Planted:"}</strong> {crop.plantedDate}
              </div>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginTop: 4 }}>
                <span className={`sev-pill ${statusColor(crop.status)}`} style={{ marginTop: 0 }}>{crop.status}</span>
                <select
                  value={crop.status}
                  onChange={(e) => onUpdateStatus(crop.id, e.target.value)}
                  style={{ border: "1px solid #d5e5da", borderRadius: 8, padding: "4px 8px", fontSize: "0.8rem" }}
                >
                  <option value="Healthy">Healthy</option>
                  <option value="Monitor">Monitor</option>
                  <option value="Needs Care">Needs Care</option>
                </select>
              </div>
              <button className="secondary" style={{ width: "100%", justifyContent: "center", marginTop: 6 }} onClick={onDiagnoseCrop}>
                {isHi ? "पत्ती जांचें →" : "Scan Leaf →"}
              </button>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
