import React, { useState } from "react";
import { CloudRain, LoaderCircle } from "lucide-react";

export default function WeatherCard({ apiBase, lang }) {
  const [city, setCity] = useState("Pune");
  const [busy, setBusy] = useState(false);
  const [wx, setWx] = useState(null);
  const [error, setError] = useState("");

  const isHi = lang === "hi";

  const checkWeather = async (e) => {
    e.preventDefault();
    if (!city.trim()) return;
    setBusy(true);
    setError("");
    try {
      const r = await fetch(`${apiBase}/api/weather?city=${encodeURIComponent(city.trim())}&lang=${lang}`);
      const d = await r.json();
      if (!r.ok) throw new Error(d.detail || "Unable to fetch weather.");
      setWx(d);
    } catch (err) {
      setError(err.message || "Weather check failed.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="panel no-print">
      <div className="panel-head">
        <div>
          <div className="step">{isHi ? "मौसम अलर्ट" : "WEATHER CHECK"}</div>
          <h2>{isHi ? "लाइव मौसम रोग-जोखिम अलर्ट" : "Live Weather Disease-Risk Alert"}</h2>
          <p>{isHi ? "नमी और तापमान के अनुसार फसल रोग का खतरा देखें।" : "Check local humidity and temperature to prevent fungal spread."}</p>
        </div>
        <div className="head-icon"><CloudRain size={20} /></div>
      </div>

      <form className="search-row" onSubmit={checkWeather} style={{ marginTop: 0 }}>
        <input
          value={city}
          onChange={(e) => setCity(e.target.value)}
          placeholder={isHi ? "शहर लिखें (जैसे Pune, Indore, Delhi)..." : "Enter city (e.g. Pune, Indore, Delhi)..."}
        />
        <button className="primary" style={{ flex: "0 0 auto" }} disabled={busy}>
          {busy ? <LoaderCircle className="spin" size={16} /> : isHi ? "जोखिम जांचें" : "Check Risk"}
        </button>
      </form>

      {error && <div className="alert error">{error}</div>}

      {wx && (
        <div style={{ marginTop: 14 }}>
          <div className="grid-4" style={{ marginBottom: 10 }}>
            <div className="stat-card"><span>{isHi ? "स्थान" : "Location"}</span><strong>{wx.location.split(",")[0]}</strong></div>
            <div className="stat-card"><span>{isHi ? "तापमान" : "Temp"}</span><strong>{wx.temperature_c}°C</strong></div>
            <div className="stat-card"><span>{isHi ? "नमी" : "Humidity"}</span><strong>{wx.humidity}%</strong></div>
            <div className="stat-card"><span>{isHi ? "जोखिम" : "Risk"}</span><strong>{wx.risk_level}</strong></div>
          </div>
          <div className={`alert ${wx.risk_level === "High" ? "warning" : ""}`} style={{ marginTop: 4, background: wx.risk_level === "High" ? "#fffbeb" : "#eef6f0", border: "1px solid #d5e5da" }}>
            {wx.alert}
          </div>
        </div>
      )}
    </section>
  );
}
