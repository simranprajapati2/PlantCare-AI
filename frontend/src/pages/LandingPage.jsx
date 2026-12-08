import React from "react";
import { Activity, ArrowRight, Globe, Leaf, ShieldCheck, Sparkles, Sprout } from "lucide-react";

export default function LandingPage({ lang, onToggleLang, onGetStarted }) {
  const isHi = lang === "hi";
  return (
    <div className="landing-shell">
      <header className="landing-nav">
        <div className="brand">
          <span className="brand-icon"><Leaf size={20} /></span>
          PlantCare<span>AI</span>
        </div>

        <div className="landing-links">
          <a href="#home">{isHi ? "होम" : "Home"}</a>
          <a href="#features">{isHi ? "सुविधाएं" : "Features"}</a>
          <a href="#about">{isHi ? "जानकारी" : "About"}</a>
          <a href="#contact">{isHi ? "संपर्क" : "Contact"}</a>
        </div>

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
          <a
            href="#features"
            className="secondary"
            style={{ background: "rgba(255,255,255,0.14)", color: "#fff", borderColor: "rgba(255,255,255,0.3)", textDecoration: "none" }}
          >
            {isHi ? "सुविधाएं देखें" : "Explore Features"}
          </a>
        </div>
      </section>

      <section id="features" className="landing-section">
        <div className="grid-4">
          <div className="panel" style={{ marginBottom: 0 }}>
            <Leaf size={26} color="#15803d" />
            <h3 style={{ margin: "10px 0 6px" }}>{isHi ? "शीघ्र रोग पहचान" : "Early Disease Detection"}</h3>
            <p style={{ color: "#4f6c5a", fontSize: "0.9rem" }}>
              {isHi ? "फोटो या लाइव कैमरे से 19+ फसलों की पत्ती की जांच।" : "Identify leaf conditions quickly from uploaded photos or live camera."}
            </p>
          </div>
          <div className="panel" style={{ marginBottom: 0 }}>
            <Sparkles size={26} color="#15803d" />
            <h3 style={{ margin: "10px 0 6px" }}>{isHi ? "स्मार्ट उपचार सलाह" : "Smart Treatment Advice"}</h3>
            <p style={{ color: "#4f6c5a", fontSize: "0.9rem" }}>
              {isHi ? "फसल विशेषज्ञ चैट और 7-दिन की देखभाल चेकलिस्ट।" : "Clear precautions, organic steps, and 7-day action reminders."}
            </p>
          </div>
          <div className="panel" style={{ marginBottom: 0 }}>
            <Activity size={26} color="#15803d" />
            <h3 style={{ margin: "10px 0 6px" }}>{isHi ? "फसल स्वास्थ्य विश्लेषण" : "Crop Health Analytics"}</h3>
            <p style={{ color: "#4f6c5a", fontSize: "0.9rem" }}>
              {isHi ? "अपने खेत के प्लॉट, मौसम जोखिम और इतिहास ट्रैक करें।" : "Monitor farm plots, weather fungal risk, and scan trends."}
            </p>
          </div>
          <div className="panel" style={{ marginBottom: 0 }}>
            <Sprout size={26} color="#15803d" />
            <h3 style={{ margin: "10px 0 6px" }}>{isHi ? "टिकाऊ खेती" : "Sustainable Farming"}</h3>
            <p style={{ color: "#4f6c5a", fontSize: "0.9rem" }}>
              {isHi ? "सुरक्षित जैविक उपाय और PDF देखभाल रिपोर्ट डाउनलोड करें।" : "Promote balanced crop care and export printable PDF reports."}
            </p>
          </div>
        </div>
      </section>

      <section id="about" className="landing-section">
        <div className="grid-2">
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
