import React, { useRef, useState } from "react";
import {
  Activity,
  AlertCircle,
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

const QUICK_QUESTIONS = [
  "What precautions should I follow?",
  "Any organic or neem spray options?",
  "How should I water this crop?",
  "Give me another prevention tip",
];

export default function DiagnosePage({ apiBase, user, onSaveHistory }) {
  const input = useRef(null);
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

  const choose = (f) => {
    setError("");
    setResult(null);
    setChat([]);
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
      setError("Please upload a leaf photo first.");
      return;
    }
    setBusy(true);
    setError("");
    setResult(null);
    setChat([]);
    try {
      const fd = new FormData();
      fd.append("file", file);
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
        }),
      });
      const d = await r.json();
      if (!r.ok) throw new Error(d.detail || "Unable to fetch answer.");
      setChat((c) => [...c, { role: "assistant", text: d.answer }]);
    } catch (err) {
      setChat((c) => [...c, { role: "assistant", text: err.message || "Specialist reply unavailable right now." }]);
    } finally {
      setAsking(false);
    }
  };

  const ask = (e) => {
    e.preventDefault();
    sendQuestion(question);
  };

  const reset = () => {
    setFile(null);
    setPreview("");
    setResult(null);
    setError("");
    setChat([]);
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
      a.download = `plantcare_${result.prediction.plant}_${result.prediction.disease}.pdf`
        .toLowerCase()
        .replaceAll(" ", "_");
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(err.message || "PDF export failed.");
    } finally {
      setDownloadingPdf(false);
    }
  };

  return (
    <div>
      <div className="workspace">
        <section className="panel upload-panel no-print">
          <div className="panel-head">
            <div>
              <div className="step">STEP 1</div>
              <h2>Upload Leaf Photo</h2>
              <p>Use a clear, bright close-up photo of one leaf for best accuracy.</p>
            </div>
            <div className="head-icon"><ImageIcon size={20} /></div>
          </div>

          <input
            ref={input}
            type="file"
            accept="image/png,image/jpeg,image/webp,image/bmp"
            hidden
            onChange={(e) => choose(e.target.files?.[0])}
          />

          <div
            className={`dropzone ${preview ? "has-image" : ""} ${dragging ? "dragging" : ""}`}
            onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
            onDragLeave={() => setDragging(false)}
            onDrop={(e) => {
              e.preventDefault();
              setDragging(false);
              choose(e.dataTransfer.files?.[0]);
            }}
            onClick={() => !preview && input.current?.click()}
          >
            {preview ? (
              <>
                <img src={preview} alt="Selected leaf preview" />
                <div className="image-overlay">
                  <button
                    className="ghost"
                    type="button"
                    onClick={(e) => {
                      e.stopPropagation();
                      input.current?.click();
                    }}
                  >
                    Choose another photo
                  </button>
                </div>
              </>
            ) : (
              <>
                <div className="upload-icon"><UploadCloud size={29} /></div>
                <h3>Drop your leaf photo here</h3>
                <p>
                  or{" "}
                  <button
                    className="text-button"
                    type="button"
                    onClick={(e) => {
                      e.stopPropagation();
                      input.current?.click();
                    }}
                  >
                    pick from device
                  </button>
                </p>
                <small>JPG, PNG, or WEBP • Max 8 MB</small>
              </>
            )}
          </div>

          <div className="upload-actions">
            <button className="primary" disabled={busy || !file} onClick={submit}>
              {busy ? (
                <><LoaderCircle className="spin" size={17} /> Checking leaf...</>
              ) : (
                <><Sparkles size={17} /> Check Leaf Health</>
              )}
            </button>
            <button className="secondary" type="button" onClick={reset}>
              <RefreshCw size={16} /> Clear
            </button>
          </div>

          {error && (
            <div className="alert error">
              <AlertCircle size={17} /> {error}
            </div>
          )}

          <div className="privacy">
            <ShieldCheck size={15} /> Non-leaf images and unsupported plants are automatically skipped.
          </div>
        </section>

        <section className="panel result-panel">
          <div className="panel-head">
            <div>
              <div className="step">STEP 2</div>
              <h2>Health Report &amp; Precautions</h2>
              <p>Crop match, condition overview, and easy steps to protect your plant.</p>
            </div>
            <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
              {result?.prediction && (
                <>
                  <button className="secondary no-print" type="button" onClick={downloadPdf} disabled={downloadingPdf}>
                    <Download size={16} /> {downloadingPdf ? "PDF..." : "Download PDF"}
                  </button>
                  <button className="secondary no-print" type="button" onClick={() => window.print()}>
                    <Printer size={16} /> Print
                  </button>
                </>
              )}
              <div className="head-icon"><Activity size={20} /></div>
            </div>
          </div>

          {!result && !busy ? (
            <div className="empty">
              <div className="empty-art"><Leaf size={38} /></div>
              <h3>Waiting for your leaf photo</h3>
              <p>Upload a leaf picture on the left and click Check Leaf Health to see your care report.</p>
              <div className="empty-tags">
                <span>Crop Name</span>
                <span>Disease Check</span>
                <span>Care &amp; Precautions</span>
              </div>
            </div>
          ) : busy ? (
            <div className="loading">
              <LoaderCircle className="spin" size={34} />
              <b>Checking your leaf photo...</b>
              <span>Looking up signs and preparing care tips</span>
            </div>
          ) : result?.status === "uncertain" || !result?.accepted ? (
            <div className="alert warning">
              <AlertCircle size={20} />
              <div>
                <strong>This photo does not match a supported crop leaf</strong>
                <div>{result.message}</div>
              </div>
            </div>
          ) : (
            <div className="result-content">
              <div className="success-line">
                <CheckCircle2 size={17} /> Leaf check complete
              </div>
              <div className="prediction">
                <div>
                  <span className="result-label">CROP IDENTIFIED</span>
                  <h2>{result.prediction.plant}</h2>
                  <p style={{ fontWeight: 600, color: "#166534" }}>{result.prediction.disease}</p>
                </div>
                <div className="confidence">
                  <strong>{(result.prediction.confidence * 100).toFixed(1)}%</strong>
                  <span>match confidence</span>
                </div>
              </div>

              {result.predictions?.length > 0 && (
                <div className="top-preds">
                  <b>Other close matches</b>
                  {result.predictions.map((p, i) => (
                    <div className="pred-item" key={p.label}>
                      <div className="pred-row">
                        <span>{i + 1}. {p.plant} — {p.disease}</span>
                        <b>{(p.confidence * 100).toFixed(1)}%</b>
                      </div>
                      <div className="conf-bar-bg">
                        <div
                          className="conf-bar-fill"
                          style={{ width: `${Math.min(100, Math.max(2, p.confidence * 100))}%` }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              )}

              <div className="advisory">
                <div className="advisory-title">
                  <Sparkles size={17} /> Simple Care, Treatment &amp; Precautions
                </div>
                <div className="markdown">
                  <MarkdownView text={result.advisory?.answer || "No care guide available."} />
                </div>
                {result.advisory?.sources?.length > 0 && (
                  <div className="sources">
                    Guide used: {[...new Set(result.advisory.sources)].join(", ")}
                  </div>
                )}
              </div>
            </div>
          )}
        </section>
      </div>

      {result?.prediction && (
        <section className="panel chat-panel no-print">
          <div className="panel-head">
            <div>
              <div className="step">STEP 3</div>
              <h2>Ask Crop Specialist</h2>
              <p>Tap a quick question below or type your own question about caring for this plant.</p>
            </div>
            <div className="head-icon"><Sparkles size={20} /></div>
          </div>

          <div className="quick-chips">
            {QUICK_QUESTIONS.map((q) => (
              <button key={q} type="button" className="quick-chip" onClick={() => sendQuestion(q)}>
                {q}
              </button>
            ))}
          </div>

          <div className="chat-list">
            {chat.map((m, i) => (
              <div className={`chat ${m.role}`} key={i}>
                <b>{m.role === "user" ? "You" : "Crop Specialist"}</b>
                {m.role === "user" ? <p>{m.text}</p> : <MarkdownView text={m.text} />}
              </div>
            ))}
          </div>

          <form className="ask-form" onSubmit={ask}>
            <input
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder="Ask anything else, e.g. How to stop this from spreading?"
            />
            <button className="primary" style={{ flex: "0 0 auto" }} disabled={!question.trim() || asking}>
              <Send size={16} /> {asking ? "Replying..." : "Send"}
            </button>
          </form>
        </section>
      )}
    </div>
  );
}
