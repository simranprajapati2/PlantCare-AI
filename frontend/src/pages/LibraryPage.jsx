import React, { useEffect, useState } from "react";
import { BookOpen, RefreshCw, Search, Upload } from "lucide-react";
import MarkdownView from "../components/MarkdownView.jsx";

const QUICK_SEARCHES = ["Apple Black Rot", "Tomato Blight", "Soybean Rust", "Rice Blast"];

export default function LibraryPage({ apiBase, initialQuery = "" }) {
  const [grouped, setGrouped] = useState({});
  const [filter, setFilter] = useState("");
  const [query, setQuery] = useState(initialQuery);
  const [searchResults, setSearchResults] = useState([]);
  const [searching, setSearching] = useState(false);
  const [uploadStatus, setUploadStatus] = useState("");

  useEffect(() => {
    fetch(`${apiBase}/api/plants`)
      .then((r) => r.json())
      .then((d) => setGrouped(d.grouped || {}))
      .catch(() => {});
  }, [apiBase]);

  useEffect(() => {
    if (initialQuery && initialQuery.trim()) {
      executeSearch(initialQuery);
    }
  }, [initialQuery]);

  const executeSearch = async (text) => {
    const q = text.trim();
    if (!q) return;
    setQuery(q);
    setSearching(true);
    try {
      const r = await fetch(`${apiBase}/api/search-kb?q=${encodeURIComponent(q)}`);
      const d = await r.json();
      if (!r.ok) throw new Error(d.detail || "Search failed");
      setSearchResults(d.results || []);
    } catch (err) {
      setSearchResults([{ source: "Notice", class_label: "", text: err.message }]);
    } finally {
      setSearching(false);
    }
  };

  const runSearch = (e) => {
    e.preventDefault();
    executeSearch(query);
  };

  const handleUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploadStatus("Uploading guide and updating search library...");
    const fd = new FormData();
    fd.append("file", file);
    try {
      const r = await fetch(`${apiBase}/api/upload-kb`, { method: "POST", body: fd });
      const d = await r.json();
      if (!r.ok) throw new Error(d.detail || "Upload failed");
      setUploadStatus(`Added '${d.filename}' (${d.chunks} sections ready to search).`);
    } catch (err) {
      setUploadStatus(`Error: ${err.message}`);
    }
  };

  const rebuildIndex = async () => {
    setUploadStatus("Refreshing crop care library...");
    try {
      const r = await fetch(`${apiBase}/api/ingest`, { method: "POST" });
      const d = await r.json();
      if (!r.ok) throw new Error(d.detail || "Refresh failed");
      setUploadStatus(`Library refreshed (${d.chunks} sections ready).`);
    } catch (err) {
      setUploadStatus(`Error: ${err.message}`);
    }
  };

  const filteredEntries = Object.entries(grouped).filter(([plant, diseases]) => {
    const q = filter.trim().toLowerCase();
    return !q || plant.toLowerCase().includes(q) || diseases.some((d) => d.disease.toLowerCase().includes(q));
  });

  return (
    <div>
      <section className="grid-2">
        <div className="panel">
          <div className="panel-head">
            <div>
              <div className="step">FIND ADVICE</div>
              <h2>Search Care &amp; Precautions</h2>
              <p>Type any plant or symptom, or tap a quick topic below.</p>
            </div>
            <div className="head-icon"><Search size={20} /></div>
          </div>

          <div className="quick-chips">
            {QUICK_SEARCHES.map((item) => (
              <button key={item} type="button" className="quick-chip" onClick={() => executeSearch(item)}>
                {item}
              </button>
            ))}
          </div>

          <form className="search-row" onSubmit={runSearch}>
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search e.g. Mango Anthracnose or Sugarcane Red Rot..."
            />
            <button className="primary" style={{ flex: "0 0 auto" }} disabled={searching}>
              {searching ? "Searching..." : "Search"}
            </button>
          </form>

          {searchResults.length > 0 && (
            <div style={{ marginTop: 14, display: "flex", flexDirection: "column", gap: 10 }}>
              {searchResults.map((item, idx) => (
                <div className="advisory" key={idx}>
                  <div className="sources" style={{ marginTop: 0, marginBottom: 6 }}>
                    Guide: {item.source} {item.class_label ? `• ${item.class_label.replace("___", " — ")}` : ""}
                  </div>
                  <div className="markdown"><MarkdownView text={item.text} /></div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="panel">
          <div className="panel-head">
            <div>
              <div className="step">ADD GUIDES</div>
              <h2>Upload New Crop Reference Guide</h2>
              <p>Add your own .md, .txt, or .pdf crop guide file to include it in future searches.</p>
            </div>
            <div className="head-icon"><Upload size={20} /></div>
          </div>

          <div className="upload-box-dash">
            <div style={{ fontSize: "0.88rem", color: "#4f6c5a" }}>
              Try uploading the sample files from your project folder: <strong>sample_upload_guides/</strong>
            </div>
            <div className="upload-actions" style={{ marginTop: 2, flexWrap: "wrap" }}>
              <label className="primary" style={{ cursor: "pointer", flex: "0 0 auto" }}>
                <Upload size={16} /> Choose Guide File
                <input type="file" accept=".md,.txt,.pdf" hidden onChange={handleUpload} />
              </label>
              <button className="secondary" type="button" onClick={rebuildIndex}>
                <RefreshCw size={16} /> Refresh Library
              </button>
            </div>
          </div>

          {uploadStatus && <p style={{ marginTop: 12, color: "#15803d", fontWeight: 600 }}>{uploadStatus}</p>}
        </div>
      </section>

      <section className="panel">
        <div className="panel-head" style={{ flexWrap: "wrap", gap: 12 }}>
          <div>
            <div className="step">SUPPORTED CROPS</div>
            <h2>All Plants &amp; Conditions ({Object.keys(grouped).length} Crops)</h2>
          </div>
          <div className="search-row" style={{ marginTop: 0 }}>
            <input
              value={filter}
              onChange={(e) => setFilter(e.target.value)}
              placeholder="Filter crops or conditions..."
            />
          </div>
        </div>

        <div className="grid-3">
          {filteredEntries.map(([plant, diseases]) => (
            <div className="panel" style={{ marginBottom: 0 }} key={plant}>
              <h3 style={{ display: "flex", alignItems: "center", gap: 6, marginBottom: 10 }}>
                <BookOpen size={17} color="#15803d" /> {plant} ({diseases.length})
              </h3>
              <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
                {diseases.map((d) => (
                  <span className="tag-chip" key={d.class_label}>{d.disease}</span>
                ))}
              </div>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
