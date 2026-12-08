import React from "react";
import { Activity, ArrowRight, BookOpen, History, Leaf, ShieldCheck, Sparkles, Sprout } from "lucide-react";
import WeatherCard from "../components/WeatherCard.jsx";

export default function HomePage({ apiBase, lang, user, health, historyCount, onNavigate }) {
  const isHi = lang === "hi";
  return (
    <div>
      <section className="hero">
        <div className="eyebrow">
          <Sparkles size={14} /> {isHi ? `नमस्ते, ${user?.name || "किसान"}` : `HELLO, ${user?.name?.toUpperCase() || "FARMER"} • READY TO CHECK YOUR CROPS`}
        </div>
        <h1>
          {isHi ? "पत्ती के रोग को जल्दी पहचानें।" : "Spot leaf diseases early."}
          <br />
          <em>{isHi ? "अपनी फसल को सुरक्षित रखें।" : "Protect every harvest."}</em>
        </h1>
        <p>
          {isHi
            ? "किसी भी पत्ती की फोटो अपलोड करें या कैमरे से लें, रोग की पहचान पाएं, मौसम का जोखिम देखें और 7-दिन की देखभाल चेकलिस्ट अपनाएं।"
            : "Take or upload a photo of any plant leaf to spot diseases, check live weather risk, follow a 7-day care checklist, and download PDF reports."}
        </p>
        <div className="upload-actions" style={{ maxWidth: 460, marginBottom: 20 }}>
          <button className="primary" onClick={() => onNavigate("diagnose")}>
            <Sparkles size={17} /> {isHi ? "पत्ती की जांच करें" : "Check a Leaf Photo"} <ArrowRight size={16} />
          </button>
          <button className="secondary" onClick={() => onNavigate("library")}>
            <BookOpen size={16} /> {isHi ? "फसल गाइड देखें" : "Browse Crop Guides"}
          </button>
        </div>
        <div className="trust">
          <span><ShieldCheck size={16} /> {isHi ? "गैर-पत्ती फोटो से सुरक्षा" : "Filters out non-leaf photos"}</span>
          <span><Activity size={16} /> {isHi ? "तेज व सटीक पहचान" : "Fast, clear disease match"}</span>
          <span><Sprout size={16} /> {isHi ? "7-दिन की देखभाल योजना" : "7-day care & precautions"}</span>
        </div>
      </section>

      <section className="grid-4">
        <div className="stat-card"><span>{isHi ? "रोग स्थितियां" : "Leaf Conditions"}</span><strong>{health?.total_classes ?? 64}</strong></div>
        <div className="stat-card"><span>{isHi ? "शामिल फसलें" : "Crops Supported"}</span><strong>{health?.total_plants ?? 19}</strong></div>
        <div className="stat-card"><span>{isHi ? "देखभाल गाइड" : "Care Guides"}</span><strong>{health?.kb_files?.length ?? 5}</strong></div>
        <div className="stat-card"><span>{isHi ? "आपकी जांच" : "Your Past Checks"}</span><strong>{historyCount}</strong></div>
      </section>

      <WeatherCard apiBase={apiBase} lang={lang} />

      <section className="grid-3">
        <button className="card-link" onClick={() => onNavigate("diagnose")}>
          <Leaf size={26} color="#15803d" />
          <h3>{isHi ? "1. पत्ती की जांच" : "1. Check Leaf Health"}</h3>
          <p>{isHi ? "फोटो या कैमरे से पत्ती की जांच करें और सावधानियां जानें।" : "Upload or snap a leaf photo to get diagnosis, risk level, and precautions."}</p>
        </button>
        <button className="card-link" onClick={() => onNavigate("library")}>
          <BookOpen size={26} color="#15803d" />
          <h3>{isHi ? "2. फसल गाइड" : "2. Crop Encyclopedia"}</h3>
          <p>{isHi ? "किसी भी फसल की देखभाल गाइड खोजें या नई गाइड अपलोड करें।" : "Search care guides for any plant or upload new reference manuals."}</p>
        </button>
        <button className="card-link" onClick={() => onNavigate("history")}>
          <History size={26} color="#15803d" />
          <h3>{isHi ? "3. जांच इतिहास" : "3. Scan History"}</h3>
          <p>{isHi ? "पुरानी जांच देखें और CSV या प्रिंट रिपोर्ट डाउनलोड करें।" : "Review previous leaf checks and export CSV or print reports."}</p>
        </button>
      </section>
    </div>
  );
}
