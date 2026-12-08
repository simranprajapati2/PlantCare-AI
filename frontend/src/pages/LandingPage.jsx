import React from "react";
import { Activity, ArrowRight, Globe, Leaf, ShieldCheck, Sparkles, Sprout } from "lucide-react";

export default function LandingPage({ lang, onToggleLang, onGetStarted }) {
  const isHi = lang === "hi";

  const scrollTo = (id) => {
    const el = document.getElementById(id);
    if (el) el.scrollIntoView({ behavior: "smooth" });
  };

  return (
    <div className="landing-shell">
      <header className="landing-nav">
        <div className="brand">
          <span className="brand-icon"><Leaf size={20} /></span>
          PlantCare<span>AI</span>
        </div>

        <nav className="landing-links">
          <button type="button" className="link-btn" onClick={() => scrollTo("home")}>{isHi ? "होम" : "Home"}</button>
          <button type="button" className="link-btn" onClick={() => scrollTo("features")}>{isHi ? "सुविधाएं" : "Features"}</button>
          <button type="button" className="link-btn" onClick={() => scrollTo("about")}>{isHi ? "जानकारी" : "About"}</button>
          <button type="button" className="link-btn" onClick={() => scrollTo("contact")}>{isHi ? "संपर्क" : "Contact"}</button>
        </nav>

        <div style={{ display: "flex", gap: 10, alignItems: "center" }}>
          <button className="secondary" type="button" onClick={onToggleLang}>
            <Globe size={15} /> {isHi ? "EN" : "हिंदी"}
          </button>
          <button className="primary" style={{ flex: "0 0 auto" }} type="button" onClick={onGetStarted}>
            {isHi ? "लॉगिन" : "Login"}
          </button>
        </div>
      </header>

      <section id="home" className="landing-hero">
        <h1>
          {isHi ? "स्मार्ट तकनीक से अपनी फसलों की सुरक्षा करें" : "Protect Your Crops with Smart Insights"}
        </h1>
        <p>
          {isHi
            ? "पत्ती की फोटो से रोग पहचानें, लक्षण समझें, मौसम का जोखिम देखें और अपनी फसल के लिए सही देखभाल व सावधानियां पाएं।"
            : "Detect leaf diseases early, understand symptoms, track your farm plots, and get clear crop care recommendations."}
        </p>
        <div style={{ display: "flex", gap: 12, flexWrap: "wrap" }}>
          <button
            className="primary"
            style={{ flex: "0 0 auto", background: "#22c55e", color: "#052e16" }}
            type="button"
            onClick={onGetStarted}
          >
            {isHi ? "शुरू करें" : "Get Started"} <ArrowRight size={17} />
          </button>
          <button
            type="button"
            className="secondary"
            style={{ background: "rgba(255,255,255,0.14)", color: "#fff", borderColor: "rgba(255,255,255,0.3)" }}
            onClick={() => scrollTo("features")}
          >
            {isHi ? "सुविधाएं देखें" : "Explore Features"}
          </button>
        </div>
      </section>

      <section id="features" className="landing-section">
        <div style={{ textAlign: "center", marginBottom: 18 }}>
          <span className="step">{isHi ? "मुख्य सुविधाएं" : "PLATFORM FEATURES"}</span>
          <h2 style={{ fontSize: "1.55rem", marginTop: 4 }}>
            {isHi ? "खेती और फसल सुरक्षा के लिए सब कुछ एक जगह" : "Everything You Need for Healthier Crops"}
          </h2>
        </div>

        <div className="landing-features-grid">
          <div className="landing-feature-card">
            <div className="head-icon" style={{ width: "fit-content" }}><Leaf size={22} /></div>
            <h3>{isHi ? "शीघ्र रोग पहचान" : "Early Disease Detection"}</h3>
            <p>{isHi ? "फोटो या लाइव कैमरे से 19+ फसलों की पत्ती की तुरंत जांच।" : "Identify leaf conditions quickly from uploaded photos or live camera."}</p>
          </div>
          <div className="landing-feature-card">
            <div className="head-icon" style={{ width: "fit-content" }}><Sparkles size={22} /></div>
            <h3>{isHi ? "स्मार्ट उपचार सलाह" : "Smart Treatment Advice"}</h3>
            <p>{isHi ? "फसल विशेषज्ञ चैट और 7-दिन की देखभाल चेकलिस्ट।" : "Clear precautions, organic steps, and 7-day action reminders."}</p>
          </div>
          <div className="landing-feature-card">
            <div className="head-icon" style={{ width: "fit-content" }}><Activity size={22} /></div>
            <h3>{isHi ? "फसल स्वास्थ्य विश्लेषण" : "Crop Health Analytics"}</h3>
            <p>{isHi ? "अपने खेत के प्लॉट, मौसम जोखिम और इतिहास ट्रैक करें।" : "Monitor farm plots, weather fungal risk, and scan trends."}</p>
          </div>
          <div className="landing-feature-card">
            <div className="head-icon" style={{ width: "fit-content" }}><Sprout size={22} /></div>
            <h3>{isHi ? "टिकाऊ खेती" : "Sustainable Farming"}</h3>
            <p>{isHi ? "सुरक्षित जैविक उपाय और PDF देखभाल रिपोर्ट डाउनलोड करें।" : "Promote balanced crop care and export printable PDF reports."}</p>
          </div>
        </div>
      </section>

      <section id="about" className="landing-section">
        <div className="grid-2" style={{ marginBottom: 0 }}>
          <div className="panel" style={{ marginBottom: 0 }}>
            <h3 style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 8 }}>
              <ShieldCheck size={20} color="#15803d" /> {isHi ? "PlantCare AI के बारे में" : "About PlantCare AI"}
            </h3>
            <p style={{ color: "#4f6c5a", fontSize: "0.93rem" }}>
              {isHi
                ? "PlantCare AI किसानों और बागवानों के लिए बनाया गया एक सरल प्लेटफॉर्म है, जो पत्ती की फोटो देखकर रोग की पहचान करता है और सुरक्षित कृषि देखभाल उपाय सुझाता है।"
                : "PlantCare AI helps growers and gardeners catch leaf problems early, check weather-driven fungal risks, and organize crop care across fields."}
            </p>
          </div>
          <div id="contact" className="panel" style={{ marginBottom: 0 }}>
            <h3 style={{ marginBottom: 8 }}>{isHi ? "संपर्क और सहायता" : "Contact & Field Support"}</h3>
            <p style={{ color: "#4f6c5a", fontSize: "0.93rem" }}>
              {isHi
                ? "सहायता ईमेल: support@plantcare.ai • डेमो अकाउंट के लिए Login पर क्लिक करें।"
                : "Support Email: support@plantcare.ai • Click Login to sign in with your account or try the instant Demo Farmer mode."}
            </p>
          </div>
        </div>
      </section>

      <footer>
        <span>© 2026 PlantCare AI • Smart Agriculture for a Healthier Tomorrow</span>
        <span>19+ Crops • Bilingual EN / हिंदी</span>
      </footer>
    </div>
  );
}
