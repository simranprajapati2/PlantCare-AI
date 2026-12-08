import React, { useEffect, useState } from "react";
import { BookOpen, Globe, History, Home, Leaf, LogOut, Sparkles, User } from "lucide-react";

import LoginPage from "./pages/LoginPage.jsx";
import HomePage from "./pages/HomePage.jsx";
import DiagnosePage from "./pages/DiagnosePage.jsx";
import LibraryPage from "./pages/LibraryPage.jsx";
import HistoryPage from "./pages/HistoryPage.jsx";

const API = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

export default function App() {
  const [user, setUser] = useState(() => {
    try {
      const raw = localStorage.getItem("plantcare_user");
      return raw ? JSON.parse(raw) : null;
    } catch {
      return null;
    }
  });

  const [lang, setLang] = useState(() => localStorage.getItem("plantcare_lang") || "en");
  const [page, setPage] = useState("home");
  const [health, setHealth] = useState(null);
  const [history, setHistory] = useState(() => {
    try {
      return JSON.parse(localStorage.getItem("plantcare_history") || "[]");
    } catch {
      return [];
    }
  });

  useEffect(() => {
    if (!user) return;
    fetch(`${API}/api/health`)
      .then((r) => r.json())
      .then((d) => setHealth(d))
      .catch(() => {});
  }, [user]);

  const toggleLang = () => {
    const next = lang === "en" ? "hi" : "en";
    setLang(next);
    localStorage.setItem("plantcare_lang", next);
  };

  const handleLogin = (loggedInUser) => {
    setUser(loggedInUser);
    localStorage.setItem("plantcare_user", JSON.stringify(loggedInUser));
    setPage("home");
  };

  const handleLogout = () => {
    setUser(null);
    localStorage.removeItem("plantcare_user");
  };

  const addHistory = (entry) => {
    const updated = [entry, ...history].slice(0, 50);
    setHistory(updated);
    localStorage.setItem("plantcare_history", JSON.stringify(updated));
  };

  const clearHistory = () => {
    setHistory([]);
    localStorage.removeItem("plantcare_history");
  };

  if (!user) {
    return <LoginPage apiBase={API} onLoginSuccess={handleLogin} />;
  }

  const isHi = lang === "hi";
  const navItems = [
    { id: "home", label: isHi ? "डैशबोर्ड" : "Dashboard", icon: <Home size={16} /> },
    { id: "diagnose", label: isHi ? "पत्ती जांच" : "Leaf Diagnosis", icon: <Sparkles size={16} /> },
    { id: "library", label: isHi ? "फसल गाइड" : "Crop Encyclopedia", icon: <BookOpen size={16} /> },
    { id: "history", label: isHi ? "जांच इतिहास" : "Scan History", icon: <History size={16} /> },
  ];

  return (
    <div className="app">
      <header className="topbar">
        <button className="brand" onClick={() => setPage("home")}>
          <span className="brand-icon"><Leaf size={21} /></span>
          PlantCare<span>AI</span>
        </button>

        <nav className="nav-tabs">
          {navItems.map((item) => (
            <button
              key={item.id}
              className={`nav-tab ${page === item.id ? "active" : ""}`}
              onClick={() => setPage(item.id)}
            >
              {item.icon} {item.label}
            </button>
          ))}
        </nav>

        <div className="top-right">
          <button className="secondary" style={{ padding: "6px 11px", fontSize: "0.82rem" }} type="button" onClick={toggleLang}>
            <Globe size={14} /> {isHi ? "EN" : "हिंदी"}
          </button>
          <span className="user-badge">
            <User size={15} /> {user.name}
          </span>
          <button className="logout-btn" type="button" onClick={handleLogout}>
            <LogOut size={15} /> {isHi ? "लॉगआउट" : "Logout"}
          </button>
        </div>
      </header>

      <main>
        {page === "home" && (
          <HomePage apiBase={API} lang={lang} user={user} health={health} historyCount={history.length} onNavigate={setPage} />
        )}
        {page === "diagnose" && <DiagnosePage apiBase={API} lang={lang} user={user} onSaveHistory={addHistory} />}
        {page === "library" && <LibraryPage apiBase={API} />}
        {page === "history" && <HistoryPage history={history} onClear={clearHistory} />}
      </main>

      <footer>
        <span>© 2026 PlantCare AI • Smart Crop Health &amp; Disease Advisory</span>
        <span>Verify severe crop outbreaks with local agricultural experts</span>
      </footer>
    </div>
  );
}
