import React, { useEffect, useState } from "react";
import { MessageSquare, Send, Sparkles } from "lucide-react";
import MarkdownView from "../components/MarkdownView.jsx";

const SAMPLE_TOPICS = {
  en: [
    "Why are my tomato leaves turning yellow?",
    "What precautions prevent fungal leaf blight?",
    "Give me organic neem spray tips",
    "Give me a short care plan",
  ],
  hi: [
    "टमाटर की पत्तियां पीली क्यों पड़ रही हैं?",
    "फंगल ब्लाइट रोकने के लिए क्या सावधानियां रखें?",
    "जैविक नीम तेल स्प्रे का सही तरीका बताएं",
    "एक संक्षिप्त देखभाल योजना बताएं",
  ],
};

function formatApiError(detail) {
  if (!detail) return "Unable to fetch answer.";
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail.map((item) => item?.msg || JSON.stringify(item)).join("; ");
  }
  return JSON.stringify(detail);
}

export default function CropAssistantPage({ apiBase, lang }) {
  const isHi = lang === "hi";
  const [plants, setPlants] = useState(["General Crops"]);
  const [selectedPlant, setSelectedPlant] = useState("General Crops");
  const [condition, setCondition] = useState("Crop Care");
  const [question, setQuestion] = useState("");
  const [chat, setChat] = useState([]);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    fetch(`${apiBase}/api/plants`)
      .then((r) => r.json())
      .then((d) => {
        if (d.plants?.length) setPlants(["General Crops", ...d.plants]);
      })
      .catch(() => {});
  }, [apiBase]);

  const ask = async (rawText) => {
    const q = rawText.trim();
    if (!q || busy) return;
    const prev = chat;
    setChat([...prev, { role: "user", text: q }]);
    setQuestion("");
    setBusy(true);
    try {
      const r = await fetch(`${apiBase}/api/ask`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          plant: selectedPlant || "General Crops",
          disease: condition || "Crop Care",
          question: q,
          history: prev.map((m) => ({ role: String(m.role), text: String(m.text || "") })),
          lang,
        }),
      });
      const d = await r.json();
      if (!r.ok) throw new Error(formatApiError(d.detail));
      const answerText = typeof d.answer === "string" ? d.answer : JSON.stringify(d.answer);
      setChat((c) => [...c, { role: "assistant", text: answerText, sources: d.sources }]);
    } catch (err) {
      setChat((c) => [
        ...c,
        { role: "assistant", text: err?.message || "Assistant temporarily unavailable. Please restart the backend server." },
      ]);
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="panel">
      <div className="panel-head">
        <div>
          <div className="step">{isHi ? "कृषि सहायक" : "24/7 FARMING COMPANION"}</div>
          <h2>{isHi ? "फसल देखभाल सहायक" : "Crop Care Assistant"}</h2>
          <p>{isHi ? "अपनी फसल चुनें और लक्षण, सिंचाई या सावधानियों से जुड़ा कोई भी सवाल पूछें।" : "Select a crop and ask any question about symptoms, watering, or precautions."}</p>
        </div>
        <div className="head-icon"><MessageSquare size={20} /></div>
      </div>

      <div className="grid-2" style={{ marginBottom: 14 }}>
        <label className="auth-field" style={{ marginBottom: 0 }}>
          {isHi ? "फसल चुनें" : "Select Crop"}
          <select
            value={selectedPlant}
            onChange={(e) => setSelectedPlant(e.target.value)}
            style={{ border: "1px solid #d5e5da", borderRadius: 10, padding: "10px 12px", background: "#fff" }}
          >
            {plants.map((p) => <option key={p} value={p}>{p}</option>)}
          </select>
        </label>
        <label className="auth-field" style={{ marginBottom: 0 }}>
          {isHi ? "विषय / स्थिति" : "Topic / Condition"}
          <input value={condition} onChange={(e) => setCondition(e.target.value)} placeholder="e.g. Early Blight, Pest Care" />
        </label>
      </div>

      <div className="quick-chips">
        {(SAMPLE_TOPICS[lang] || SAMPLE_TOPICS.en).map((q) => (
          <button key={q} type="button" className="quick-chip" onClick={() => ask(q)}>
            <Sparkles size={13} style={{ verticalAlign: "middle", marginRight: 4 }} /> {q}
          </button>
        ))}
      </div>

      <div className="chat-list" style={{ minHeight: 220, maxHeight: 420, overflowY: "auto", padding: 12, background: "#f8fcf9", borderRadius: 14, border: "1px solid #d5e5da" }}>
        {chat.length === 0 ? (
          <div style={{ color: "#4f6c5a", textAlign: "center", margin: "auto" }}>
            {isHi ? "नीचे कोई सवाल चुनें या अपना सवाल पूछें।" : "Click a topic above or type your farming question below."}
          </div>
        ) : (
          chat.map((m, i) => (
            <div className={`chat ${m.role}`} key={i}>
              <b>{m.role === "user" ? (isHi ? "आप" : "You") : (isHi ? "फसल सहायक" : "Crop Assistant")}</b>
              {m.role === "user" ? <p>{m.text}</p> : <MarkdownView text={m.text} />}
            </div>
          ))
        )}
      </div>

      <form className="ask-form" onSubmit={(e) => { e.preventDefault(); ask(question); }}>
        <input
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder={isHi ? "फसलों के बारे में कुछ भी पूछें..." : "Ask anything about crops, pests, or care..."}
        />
        <button className="primary" style={{ flex: "0 0 auto" }} disabled={!question.trim() || busy}>
          <Send size={16} /> {busy ? "..." : (isHi ? "भेजें" : "Send")}
        </button>
      </form>
    </section>
  );
}
