import React, { useEffect, useRef, useState } from "react";
import {
  Activity,
  AlertCircle,
  Camera,
  CheckCircle2,
  Download,
  Image as ImageIcon,
  Leaf,
  LoaderCircle,
  Printer,
  RefreshCw,
  Send,
  ShieldCheck,
  Sparkles,
  UploadCloud,
} from "lucide-react";
import MarkdownView from "../components/MarkdownView.jsx";

const QUICK_QS = {
  en: [
    "What precautions should I follow?",
    "Any organic or neem spray options?",
    "How should I water this crop?",
    "Give me another prevention tip",
  ],
  hi: [
    "मुझे क्या सावधानियां रखनी चाहिए?",
    "क्या कोई जैविक या नीम का उपाय है?",
    "इस फसल को पानी कैसे देना चाहिए?",
    "एक और बचाव का उपाय बताएं",
  ],
};

export default function DiagnosePage({ apiBase, lang, user, onSaveHistory }) {
  const isHi = lang === "hi";
  const input = useRef(null);
  const videoRef = useRef(null);
  const streamRef = useRef(null);

  const [mode, setMode] = useState("upload");
  const [cameraOn, setCameraOn] = useState(false);
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState("");
  const [dragging, setDragging] = useState(false);
  const [busy, setBusy] = useState(false);
  const [downloadingPdf, setDownloadingPdf] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [question, setQuestion] = useState("");
  const [chat, setChat] = useState([]);
  const [asking, setAsking] = useState(false);
  const [checkedTasks, setCheckedTasks] = useState({});

  const stopCamera = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop());
      streamRef.current = null;
    }
    setCameraOn(false);
  };

  useEffect(() => () => stopCamera(), []);

  const startCamera = async () => {
    setError("");
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" } });
      streamRef.current = stream;
      setCameraOn(true);
      setTimeout(() => {
        if (videoRef.current) videoRef.current.srcObject = stream;
      }, 60);
    } catch {
      setError(isHi ? "कैमरा अनुमति नहीं मिली। कृपया फोटो अपलोड करें।" : "Camera access denied or unavailable. Please upload a photo.");
    }
  };

  const capturePhoto = () => {
    if (!videoRef.current) return;
    const canvas = document.createElement("canvas");
    canvas.width = videoRef.current.videoWidth || 640;
    canvas.height = videoRef.current.videoHeight || 480;
    canvas.getContext("2d").drawImage(videoRef.current, 0, 0);
    canvas.toBlob((blob) => {
      if (!blob) return;
      const captured = new File([blob], `camera_leaf_${Date.now()}.jpg`, { type: "image/jpeg" });
      stopCamera();
      setMode("upload");
      choose(captured);
    }, "image/jpeg", 0.92);
  };

  const choose = (f) => {
    setError("");
    setResult(null);
    setChat([]);
    setCheckedTasks({});
    if (!f) return;
    if (!f.type.startsWith("image/")) {
      setError("Please select an image file (JPG, PNG, or WEBP).");
      return;
    }
    if (f.size > 8 * 1024 * 1024) {
      setError("Photo is too large. Please pick an image under 8 MB.");
      return;
    }
    setFile(f);
    setPreview(URL.createObjectURL(f));
  };

  const submit = async () => {
    if (!file) {
      setError(isHi ? "कृपया पहले पत्ती की फोटो चुनें।" : "Please upload or capture a leaf photo first.");
      return;
    }
    setBusy(true);
    setError("");
    setResult(null);
    setChat([]);
    setCheckedTasks({});
    try {
      const fd = new FormData();
      fd.append("file", file);
      fd.append("lang", lang);
      const r = await fetch(`${apiBase}/api/predict`, { method: "POST", body: fd });
      const data = await r.json();
      if (!r.ok) throw new Error(data.detail || "Could not check this photo.");
      setResult(data);

      onSaveHistory({
        time: new Date().toLocaleString(),
        filename: file.name,
        accepted: Boolean(data.accepted),
        plant: data.prediction?.plant || "Unsupported",
        disease: data.prediction?.disease || data.detected_object || "Not Recognized",
        confidence: data.prediction?.confidence ?? data.confidence ?? 0,
      });
    } catch (e) {
      setError(e.message || "Could not connect to the service.");
    } finally {
      setBusy(false);
    }
  };

  const sendQuestion = async (rawText) => {
    const q = rawText.trim();
    if (!q || !result?.prediction || asking) return;
    const prevChat = chat;
    setChat([...prevChat, { role: "user", text: q }]);
    setQuestion("");
    setAsking(true);
    try {
      const r = await fetch(`${apiBase}/api/ask`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          plant: result.prediction.plant,
          disease: result.prediction.disease,
          class_name: result.prediction.class_name || "",
          confidence: result.prediction.confidence,
          question: q,
          history: prevChat,
          lang,
        }),
      });
      const d = await r.json();
      if (!r.ok) {
        const msg = Array.isArray(d.detail) ? d.detail.map((x) => x.msg || JSON.stringify(x)).join(", ") : d.detail;
        throw new Error(typeof msg === "string" ? msg : JSON.stringify(msg || "Unable to fetch answer."));
      }
      setChat((c) => [...c, { role: "assistant", text: typeof d.answer === "string" ? d.answer : JSON.stringify(d.answer) }]);
    } catch (err) {
      setChat((c) => [...c, { role: "assistant", text: err.message || "Specialist reply unavailable." }]);
    } finally {
      setAsking(false);
    }
  };

  const reset = () => {
    stopCamera();
    setFile(null);
    setPreview("");
    setResult(null);
    setError("");
    setChat([]);
    setCheckedTasks({});
    if (input.current) input.current.value = "";
  };

  const downloadPdf = async () => {
    if (!result?.prediction) return;
    setDownloadingPdf(true);
    try {
      const fd = new FormData();
      fd.append("plant", result.prediction.plant);
      fd.append("disease", result.prediction.disease);
      fd.append("confidence", String(result.prediction.confidence));
      fd.append("advisory_text", result.advisory?.answer || "");
      fd.append("user_name", user?.name || "Grower");
      fd.append("sources", (result.advisory?.sources || []).join(", "));
      if (file) fd.append("file", file);

      const res = await fetch(`${apiBase}/api/report-pdf`, { method: "POST", body: fd });
      if (!res.ok) throw new Error("Failed to generate PDF report.");
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `plantcare_${result.prediction.plant}_${result.prediction.disease}.pdf`.toLowerCase().replaceAll(" ", "_");
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(err.message || "PDF export failed.");
    } finally {
      setDownloadingPdf(false);
    }
  };

  const checklist = result?.checklist || [];
  const doneCount = checklist.filter((item) => checkedTasks[item.id]).length;
  const sev = result?.severity;

  return (
    <div>
      <div className="workspace">
        <div>
          <section className="panel upload-panel no-print">
            <div className="panel-head">
              <div>
                <div className="step">{isHi ? "चरण 1" : "STEP 1"}</div>
                <h2>{isHi ? "पत्ती की फोटो अपलोड करें या खींचें" : "Upload or Capture Leaf Photo"}</h2>
                <p>{isHi ? "सही पहचान के लिए रोशनी में एक पत्ती की साफ फोटो लें।" : "Use a clear, bright close-up photo of one leaf."}</p>
              </div>
              <div className="head-icon"><ImageIcon size={20} /></div>
            </div>

            <div className="quick-chips">
              <button
                type="button"
                className="quick-chip"
                style={mode === "upload" ? { background: "#dcfce7", borderColor: "#15803d" } : {}}
                onClick={() => { stopCamera(); setMode("upload"); }}
              >
                📁 {isHi ? "फोटो अपलोड" : "Upload Photo"}
              </button>
              <button
                type="button"
                className="quick-chip"
                style={mode === "camera" ? { background: "#dcfce7", borderColor: "#15803d" } : {}}
                onClick={() => { setMode("camera"); startCamera(); }}
              >
                📸 {isHi ? "कैमरा से फोटो लें" : "Use Camera"}
              </button>
            </div>

            <input
              ref={input}
              type="file"
              accept="image/png,image/jpeg,image/webp,image/bmp"
              hidden
              onChange={(e) => choose(e.target.files?.[0])}
            />

            {mode === "camera" ? (
              <div style={{ textAlign: "center", background: "#eef6f0", padding: 14, borderRadius: 14 }}>
                {cameraOn ? (
                  <>
                    <video ref={videoRef} autoPlay playsInline style={{ width: "100%", borderRadius: 10, maxHeight: 280 }} />
                    <div className="upload-actions">
                      <button type="button" className="primary" onClick={capturePhoto}>
                        <Camera size={17} /> {isHi ? "फोटो कैप्चर करें" : "Capture Leaf Photo"}
                      </button>
                      <button type="button" className="secondary" onClick={() => { stopCamera(); setMode("upload"); }}>
                        {isHi ? "रद्द करें" : "Cancel"}
                      </button>
                    </div>
                  </>
                ) : (
                  <p style={{ color: "#4f6c5a" }}>{isHi ? "कैमरा चालू हो रहा है..." : "Starting camera..."}</p>
                )}
              </div>
            ) : (
              <div
                className={`dropzone ${preview ? "has-image" : ""} ${dragging ? "dragging" : ""}`}
                onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
                onDragLeave={() => setDragging(false)}
                onDrop={(e) => { e.preventDefault(); setDragging(false); choose(e.dataTransfer.files?.[0]); }}
                onClick={() => !preview && input.current?.click()}
              >
                {preview ? (
                  <>
                    <img src={preview} alt="Selected leaf preview" />
                    <div className="image-overlay">
                      <button className="ghost" type="button" onClick={(e) => { e.stopPropagation(); input.current?.click(); }}>
                        {isHi ? "दूसरी फोटो चुनें" : "Choose another photo"}
                      </button>
                    </div>
                  </>
                ) : (
                  <>
                    <div className="upload-icon"><UploadCloud size={29} /></div>
                    <h3>{isHi ? "यहां पत्ती की फोटो डालें" : "Drop your leaf photo here"}</h3>
                    <p>
                      {isHi ? "या " : "or "}
                      <button className="text-button" type="button" onClick={(e) => { e.stopPropagation(); input.current?.click(); }}>
                        {isHi ? "डिवाइस से चुनें" : "pick from device"}
                      </button>
                    </p>
                    <small>JPG, PNG, or WEBP • Max 8 MB</small>
                  </>
                )}
              </div>
            )}

            <div className="upload-actions">
              <button className="primary" disabled={busy || !file} onClick={submit}>
                {busy ? <><LoaderCircle className="spin" size={17} /> {isHi ? "जांच हो रही है..." : "Checking leaf..."}</> : <><Sparkles size={17} /> {isHi ? "पत्ती की जांच करें" : "Check Leaf Health"}</>}
              </button>
              <button className="secondary" type="button" onClick={reset}>
                <RefreshCw size={16} /> {isHi ? "साफ करें" : "Clear"}
              </button>
            </div>

            {error && <div className="alert error"><AlertCircle size={17} /> {error}</div>}

            <div className="privacy">
              <ShieldCheck size={15} /> {isHi ? "गैर-पत्ती फोटो अपने आप हटा दी जाती हैं।" : "Non-leaf images and unsupported plants are automatically skipped."}
            </div>
          </section>
        </div>

        <section className="panel result-panel">
          <div className="panel-head">
            <div>
              <div className="step">{isHi ? "चरण 2" : "STEP 2"}</div>
              <h2>{isHi ? "स्वास्थ्य रिपोर्ट और सावधानियां" : "Health Report & Precautions"}</h2>
              <p>{isHi ? "फसल की पहचान, जोखिम स्तर और देखभाल के उपाय।" : "Crop match, severity risk, and easy steps to protect your plant."}</p>
            </div>
            <div style={{ display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap" }}>
              {result?.prediction && (
                <>
                  <button className="secondary no-print" type="button" onClick={downloadPdf} disabled={downloadingPdf}>
                    <Download size={16} /> {downloadingPdf ? "PDF..." : isHi ? "PDF रिपोर्ट" : "Download PDF"}
                  </button>
                  <button className="secondary no-print" type="button" onClick={() => window.print()}>
                    <Printer size={16} /> {isHi ? "प्रिंट" : "Print"}
                  </button>
                </>
              )}
              <div className="head-icon"><Activity size={20} /></div>
            </div>
          </div>

          {!result && !busy ? (
            <div className="empty">
              <div className="empty-art"><Leaf size={38} /></div>
              <h3>{isHi ? "आपकी रिपोर्ट यहां दिखेगी" : "Waiting for your leaf photo"}</h3>
              <p>{isHi ? "बाईं ओर पत्ती की फोटो अपलोड करें और जांच बटन दबाएं।" : "Upload or capture a leaf photo on the left to view your care report."}</p>
            </div>
          ) : busy ? (
            <div className="loading">
              <LoaderCircle className="spin" size={34} />
              <b>{isHi ? "पत्ती की जांच हो रही है..." : "Checking your leaf photo..."}</b>
              <span>{isHi ? "लक्षण और सावधानियां तैयार की जा रही हैं" : "Preparing diagnosis and precautions"}</span>
            </div>
          ) : result?.status === "uncertain" || !result?.accepted ? (
            <div className="alert warning">
              <AlertCircle size={20} />
              <div>
                <strong>{isHi ? "यह फोटो समर्थित फसल की पत्ती नहीं लग रही" : "This photo does not match a supported crop leaf"}</strong>
                <div>{result.message}</div>
              </div>
            </div>
          ) : (
            <div className="result-content">
              <div className="success-line"><CheckCircle2 size={17} /> {isHi ? "जांच पूरी हुई" : "Leaf check complete"}</div>
              <div className="prediction">
                <div>
                  <span className="result-label">{isHi ? "पहचानी गई फसल" : "CROP IDENTIFIED"}</span>
                  <h2>{result.prediction.plant}</h2>
                  <p style={{ fontWeight: 600, color: "#166534" }}>{result.prediction.disease}</p>
                  {sev && (
                    <span className={`sev-pill sev-${sev.color}`}>
                      {isHi ? "जोखिम स्तर:" : "Severity:"} {sev.label}
                    </span>
                  )}
                </div>
                <div className="confidence">
                  <strong>{(result.prediction.confidence * 100).toFixed(1)}%</strong>
                  <span>{isHi ? "सटीकता" : "match confidence"}</span>
                </div>
              </div>

              {sev?.summary && <p style={{ fontSize: "0.88rem", color: "#4f6c5a", marginBottom: 12 }}>{sev.summary}</p>}

              {result.predictions?.length > 0 && (
                <div className="top-preds">
                  <b>{isHi ? "अन्य संभावित मिलान" : "Other close matches"}</b>
                  {result.predictions.map((p, i) => (
                    <div className="pred-item" key={p.label}>
                      <div className="pred-row">
                        <span>{i + 1}. {p.plant} — {p.disease}</span>
                        <b>{(p.confidence * 100).toFixed(1)}%</b>
                      </div>
                      <div className="conf-bar-bg">
                        <div className="conf-bar-fill" style={{ width: `${Math.min(100, Math.max(2, p.confidence * 100))}%` }} />
                      </div>
                    </div>
                  ))}
                </div>
              )}

              <div className="advisory">
                <div className="advisory-title"><Sparkles size={17} /> {isHi ? "देखभाल, उपचार और सावधानियां" : "Simple Care, Treatment & Precautions"}</div>
                <div className="markdown"><MarkdownView text={result.advisory?.answer || ""} /></div>
                {result.advisory?.sources?.length > 0 && (
                  <div className="sources">{isHi ? "संदर्भ गाइड:" : "Guide used:"} {[...new Set(result.advisory.sources)].join(", ")}</div>
                )}
              </div>
            </div>
          )}
        </section>
      </div>

      {result?.prediction && (
        <div className="grid-2 no-print">
          <section className="panel">
            <div className="panel-head">
              <div>
                <div className="step">{isHi ? "योजना" : "CARE PLANNER"}</div>
                <h2>{isHi ? "7-दिन की देखभाल और स्प्रे चेकलिस्ट" : "7-Day Care & Spray Reminder Checklist"}</h2>
              </div>
            </div>
            {checklist.map((item) => {
              const isDone = Boolean(checkedTasks[item.id]);
              return (
                <label className="checklist-item" key={item.id}>
                  <input
                    type="checkbox"
                    checked={isDone}
                    onChange={(e) => setCheckedTasks((prev) => ({ ...prev, [item.id]: e.target.checked }))}
                  />
                  <span className={isDone ? "checklist-done" : ""}>
                    <strong>{item.day}:</strong> {item.task}
                  </span>
                </label>
              );
            })}
            <div className="conf-bar-bg" style={{ marginTop: 10 }}>
              <div className="conf-bar-fill" style={{ width: `${checklist.length ? (doneCount / checklist.length) * 100 : 0}%` }} />
            </div>
            <p style={{ fontSize: "0.82rem", color: "#4f6c5a", marginTop: 6 }}>
              {doneCount} / {checklist.length} {isHi ? "कार्य पूरे हुए" : "steps completed"}
            </p>
          </section>

          <section className="panel chat-panel">
            <div className="panel-head">
              <div>
                <div className="step">{isHi ? "चरण 3" : "STEP 3"}</div>
                <h2>{isHi ? "फसल विशेषज्ञ से पूछें" : "Ask Crop Specialist"}</h2>
                <p>{isHi ? "नीचे दिए सवाल पर क्लिक करें या अपना सवाल लिखें।" : "Tap a quick question or ask anything about caring for this plant."}</p>
              </div>
              <div className="head-icon"><Sparkles size={20} /></div>
            </div>

            <div className="quick-chips">
              {(QUICK_QS[lang] || QUICK_QS.en).map((q) => (
                <button key={q} type="button" className="quick-chip" onClick={() => sendQuestion(q)}>
                  {q}
                </button>
              ))}
            </div>

            <div className="chat-list">
              {chat.map((m, i) => (
                <div className={`chat ${m.role}`} key={i}>
                  <b>{m.role === "user" ? (isHi ? "आप" : "You") : (isHi ? "फसल विशेषज्ञ" : "Crop Specialist")}</b>
                  {m.role === "user" ? <p>{m.text}</p> : <MarkdownView text={m.text} />}
                </div>
              ))}
            </div>

            <form className="ask-form" onSubmit={(e) => { e.preventDefault(); sendQuestion(question); }}>
              <input
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                placeholder={isHi ? "अपना सवाल लिखें..." : "Ask anything else..."}
              />
              <button className="primary" style={{ flex: "0 0 auto" }} disabled={!question.trim() || asking}>
                <Send size={16} /> {asking ? "..." : (isHi ? "भेजें" : "Send")}
              </button>
            </form>
          </section>
        </div>
      )}
    </div>
  );
}
