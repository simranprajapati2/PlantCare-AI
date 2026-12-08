import React from "react";
import { ArrowRight, BookOpen, MessageSquare, Sparkles, Sprout } from "lucide-react";

function getGreeting(isHi) {
  const hr = new Date().getHours();
  if (isHi) return hr < 12 ? "सुप्रभात" : hr < 17 ? "नमस्कार" : "शुभ संध्या";
  return hr < 12 ? "Good Morning" : hr < 17 ? "Good Afternoon" : "Good Evening";
}

export default function HomePage({ lang, user, health, history, farmCrops, onNavigate }) {
  const isHi = lang === "hi";
  const totalScans = history.length;
  const healthyScans = history.filter((h) => h.accepted && String(h.disease).toLowerCase().includes("healthy")).length;
  const diseaseScans = history.filter((h) => h.accepted && !String(h.disease).toLowerCase().includes("healthy")).length;

  return (
    <div>
      <section className="welcome-banner">
        <div>
          <h1>{getGreeting(isHi)}, {user?.name || "Farmer"}! 🌿</h1>
          <p>
            {isHi
              ? "यहाँ आज आपके खेतों और फसल स्वास्थ्य का पूरा सारांश है।"
              : "Here is your farm overview and crop health activity today."}
          </p>
        </div>
        <button className="primary" style={{ flex: "0 0 auto" }} onClick={() => onNavigate("diagnose")}>
          <Sparkles size={17} /> {isHi ? "पत्ती जांचें" : "Scan a Leaf"} <ArrowRight size={16} />
        </button>
      </section>

      <section className="grid-4">
        <div className="stat-card">
          <span>{isHi ? "कुल जांच" : "Total Scans"}</span>
          <strong>{totalScans}</strong>
        </div>
        <div className="stat-card">
          <span>{isHi ? "स्वस्थ पत्तियां" : "Healthy Leaves"}</span>
          <strong>{healthyScans}</strong>
        </div>
        <div className="stat-card">
          <span>{isHi ? "रोग पहचाने गए" : "Diseases Detected"}</span>
          <strong style={{ color: diseaseScans > 0 ? "#b45309" : "#15803d" }}>{diseaseScans}</strong>
        </div>
        <div className="stat-card">
          <span>{isHi ? "निगरानी में फसलें" : "Crops Monitored"}</span>
          <strong>{farmCrops.length}</strong>
        </div>
      </section>

      <section className="grid-2">
        <div className="panel" style={{ marginBottom: 0 }}>
          <div className="panel-head">
            <div>
              <div className="step">{isHi ? "स्वास्थ्य ट्रेंड" : "CROP HEALTH ANALYTICS"}</div>
              <h2>{isHi ? "फसल जांच सारांश" : "Healthy vs. Diseased Trend"}</h2>
            </div>
          </div>

          <svg viewBox="0 0 420 150" style={{ width: "100%", height: 155 }}>
            <defs>
              <linearGradient id="greenFill" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#22c55e" stopOpacity="0.28" />
                <stop offset="100%" stopColor="#22c55e" stopOpacity="0.02" />
              </linearGradient>
            </defs>
            <line x1="20" y1="125" x2="400" y2="125" stroke="#d5e5da" strokeWidth="1.5" />
            <line x1="20" y1="80" x2="400" y2="80" stroke="#eef6f0" strokeWidth="1" />
            <line x1="20" y1="35" x2="400" y2="35" stroke="#eef6f0" strokeWidth="1" />
            <path
              d="M25,110 L90,92 L155,96 L220,68 L285,55 L350,42 L395,30 L395,125 L25,125 Z"
              fill="url(#greenFill)"
            />
            <polyline
              fill="none"
              stroke="#15803d"
              strokeWidth="3"
              strokeLinecap="round"
              points="25,110 90,92 155,96 220,68 285,55 350,42 395,30"
            />
            <polyline
              fill="none"
              stroke="#f59e0b"
              strokeWidth="2.5"
              strokeDasharray="5 4"
              points="25,116 90,108 155,112 220,104 285,114 350,108 395,118"
            />
            <circle cx="395" cy="30" r="4.5" fill="#15803d" />
            <circle cx="395" cy="118" r="4" fill="#f59e0b" />
          </svg>
          <div style={{ display: "flex", gap: 18, fontSize: "0.82rem", color: "#4f6c5a", marginTop: 6 }}>
            <span><strong style={{ color: "#15803d" }}>●</strong> {isHi ? "स्वस्थ फसलें" : "Healthy Checks"}</span>
            <span><strong style={{ color: "#f59e0b" }}>●</strong> {isHi ? "रोग अलर्ट" : "Disease Alerts"}</span>
            <span style={{ marginLeft: "auto" }}>{health?.total_classes ?? 64} {isHi ? "स्थितियां" : "conditions supported"}</span>
          </div>
        </div>

        <div className="panel" style={{ marginBottom: 0 }}>
          <div className="panel-head">
            <div>
              <div className="step">{isHi ? "त्वरित कार्य" : "QUICK ACTIONS"}</div>
              <h2>{isHi ? "तुरंत शुरू करें" : "Common Farmer Tasks"}</h2>
            </div>
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
            <button className="card-link" style={{ padding: 14 }} onClick={() => onNavigate("diagnose")}>
              <strong style={{ display: "flex", alignItems: "center", gap: 8, color: "#15803d" }}>
                <Sparkles size={17} /> {isHi ? "पत्ती की जांच करें" : "Scan a Leaf Photo"}
              </strong>
              <p>{isHi ? "फोटो या कैमरे से रोग और सावधानियां पाएं" : "Upload or capture leaf photo for diagnosis & precautions"}</p>
            </button>
            <button className="card-link" style={{ padding: 14 }} onClick={() => onNavigate("assistant")}>
              <strong style={{ display: "flex", alignItems: "center", gap: 8, color: "#15803d" }}>
                <MessageSquare size={17} /> {isHi ? "फसल विशेषज्ञ से बात करें" : "Ask Crop Assistant"}
              </strong>
              <p>{isHi ? "किसी भी फसल के लक्षण, सिंचाई या स्प्रे पर पूछें" : "Chat directly about symptoms, sprays, or prevention"}</p>
            </button>
            <button className="card-link" style={{ padding: 14 }} onClick={() => onNavigate("farm")}>
              <strong style={{ display: "flex", alignItems: "center", gap: 8, color: "#15803d" }}>
                <Sprout size={17} /> {isHi ? "मेरा खेत प्रबंधन" : "Manage My Farm Crops"}
              </strong>
              <p>{isHi ? "अपने प्लॉट जोड़ें और बुवाई की तारीख ट्रैक करें" : "Track your planted plots, dates, and field health"}</p>
            </button>
          </div>
        </div>
      </section>
    </div>
  );
}
