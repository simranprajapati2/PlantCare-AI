import React from "react";
import { Globe, ShieldCheck, Sprout, User } from "lucide-react";
import WeatherCard from "../components/WeatherCard.jsx";

export default function WeatherTipsPage({ apiBase, lang }) {
  const isHi = lang === "hi";
  return (
    <div>
      <WeatherCard apiBase={apiBase} lang={lang} />
      <section className="panel">
        <div className="panel-head">
          <div>
            <div className="step">{isHi ? "मौसमी सुझाव" : "SEASONAL GUIDANCE"}</div>
            <h2>{isHi ? "नमी और मौसम के अनुसार फसल सुरक्षा टिप्स" : "Weather-Smart Crop Care Tips"}</h2>
          </div>
          <div className="head-icon"><Sprout size={20} /></div>
        </div>
        <ul style={{ marginLeft: 20, color: "#4f6c5a" }}>
          <li style={{ marginBottom: 8 }}>
            {isHi
              ? "उच्च नमी (>78%): फंगल रोग तेजी से बढ़ते हैं — सुबह जड़ों में पानी दें और हवा के लिए छंटाई करें।"
              : "High Humidity (>78%): Fungal spores spread rapidly — water only at the root zone in the morning."}
          </li>
          <li style={{ marginBottom: 8 }}>
            {isHi
              ? "तेज गर्मी व सूखा (>33°C): माइट्स से बचाव के लिए मल्चिंग करें और पत्तियों की निचली सतह जांचें।"
              : "Hot & Dry Spells (>33°C): Mulch soil to conserve moisture and inspect leaf undersides for mites."}
          </li>
          <li>
            {isHi
              ? "बारिश के बाद: गिरी हुई संक्रमित पत्तियां हटाएं और उपकरण साफ रखें।"
              : "After Heavy Rain: Remove splashed lower leaves and sanitize pruning shears between rows."}
          </li>
        </ul>
      </section>
    </div>
  );
}

export function SettingsPage({ user, lang, onToggleLang, onLogout }) {
  const isHi = lang === "hi";
  return (
    <section className="grid-2">
      <div className="panel">
        <div className="panel-head">
          <div>
            <div className="step">{isHi ? "प्रोफाइल" : "ACCOUNT"}</div>
            <h2>{isHi ? "उपयोगकर्ता विवरण" : "Grower Profile"}</h2>
          </div>
          <div className="head-icon"><User size={20} /></div>
        </div>
        <p style={{ marginBottom: 8 }}><strong>{isHi ? "नाम:" : "Name:"}</strong> {user?.name}</p>
        <p style={{ marginBottom: 16 }}><strong>{isHi ? "ईमेल:" : "Email:"}</strong> {user?.email}</p>
        <button className="secondary" type="button" onClick={onLogout}>
          {isHi ? "अकाउंट से लॉगआउट करें" : "Sign Out of Account"}
        </button>
      </div>

      <div className="panel">
        <div className="panel-head">
          <div>
            <div className="step">{isHi ? "पसंद" : "PREFERENCES"}</div>
            <h2>{isHi ? "भाषा और सुरक्षा सेटिंग्स" : "Language & Protection"}</h2>
          </div>
          <div className="head-icon"><Globe size={20} /></div>
        </div>
        <p style={{ color: "#4f6c5a", marginBottom: 12 }}>
          {isHi ? "वर्तमान भाषा: हिंदी" : "Current Language: English"}
        </p>
        <button className="primary" style={{ flex: "0 0 auto" }} type="button" onClick={onToggleLang}>
          <Globe size={16} /> {isHi ? "Switch to English" : "हिंदी में बदलें"}
        </button>
        <p style={{ color: "#4f6c5a", fontSize: "0.86rem", marginTop: 14, display: "flex", alignItems: "center", gap: 6 }}>
          <ShieldCheck size={16} color="#15803d" />
          {isHi ? "गैर-पत्ती फोटो स्वतः ब्लॉक हो जाती हैं।" : "Automatic non-leaf image validation is active."}
        </p>
      </div>
    </section>
  );
}
