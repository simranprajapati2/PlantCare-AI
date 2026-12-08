import React, { useEffect, useState } from "react";
import {
  BookOpen,
  CloudRain,
  Globe,
  History,
  Home,
  Leaf,
  LogOut,
  MessageSquare,
  Search,
  Settings,
  Sparkles,
  Sprout,
  User,
} from "lucide-react";

import LandingPage from "./pages/LandingPage.jsx";
import LoginPage from "./pages/LoginPage.jsx";
import HomePage from "./pages/HomePage.jsx";
import DiagnosePage from "./pages/DiagnosePage.jsx";
import MyFarmPage from "./pages/MyFarmPage.jsx";
import CropAssistantPage from "./pages/CropAssistantPage.jsx";
import LibraryPage from "./pages/LibraryPage.jsx";
import HistoryPage from "./pages/HistoryPage.jsx";
import WeatherTipsPage, { SettingsPage } from "./pages/SettingsWeatherPage.jsx";

const API = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

const DEFAULT_CROPS = [
  { id: "c1", name: "Tomato", plot: "North Field", plantedDate: "2026-10-12", status: "Healthy" },
  { id: "c2", name: "Rice", plot: "East Paddy", plantedDate: "2026-09-28", status: "Monitor" },
  { id: "c3", name: "Wheat", plot: "South Plot", plantedDate: "2026-11-04", status: "Healthy" },
  { id: "c4", name: "Potato", plot: "West Ridge", plantedDate: "2026-10-20", status: "Healthy" },
];

export default function App() {
  const [user, setUser] = useState(() => {
    try {
      const raw = localStorage.getItem("plantcare_user");
      return raw ? JSON.parse(raw) : null;
    } catch {
      return null;
    }
  });

  const [showAuth, setShowAuth] = useState(false);
  const [lang, setLang] = useState(() => localStorage.getItem("plantcare_lang") || "en");
  const [page, setPage] = useState("home");
  const [globalSearch, setGlobalSearch] = useState("");
  const [health, setHealth] = useState(null);

  const [history, setHistory] = useState(() => {
    try {
      return JSON.parse(localStorage.getItem("plantcare_history") || "[]");
    } catch {
      return [];
    }
  });

  const [farmCrops, setFarmCrops] = useState(() => {
    try {
      const raw = localStorage.getItem("plantcare_farm_crops");
      return raw ? JSON.parse(raw) : DEFAULT_CROPS;
    } catch {
      return DEFAULT_CROPS;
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
    setShowAuth(false);
    setPage("home");
  };

  const handleLogout = () => {
    setUser(null);
    localStorage.removeItem("plantcare_user");
    setShowAuth(false);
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

  const saveFarm = (next) => {
    setFarmCrops(next);
    localStorage.setItem("plantcare_farm_crops", JSON.stringify(next));
  };

  if (!user) {
    if (showAuth) {
      return <LoginPage apiBase={API} onLoginSuccess={handleLogin} onBackHome={() => setShowAuth(false)} />;
    }
    return <LandingPage lang={lang} onToggleLang={toggleLang} onGetStarted={() => setShowAuth(true)} />;
  }

  const isHi = lang === "hi";
  const navItems = [
    { id: "home", label: isHi ? "डैशबोर्ड" : "Overview", icon: <Home size={17} /> },
    { id: "diagnose", label: isHi ? "रोग पहचान" : "Disease Detection", icon: <Sparkles size={17} /> },
    { id: "farm", label: isHi ? "मेरा खेत" : "My Farm", icon: <Sprout size={17} /> },
    { id: "history", label: isHi ? "जांच इतिहास" : "Scan History", icon: <History size={17} /> },
    { id: "assistant", label: isHi ? "फसल सहायक" : "Crop Assistant", icon: <MessageSquare size={17} /> },
    { id: "library", label: isHi ? "रोग लाइब्रेरी" : "Disease Library", icon: <BookOpen size={17} /> },
    { id: "weather", label: isHi ? "मौसम और सुझाव" : "Weather & Tips", icon: <CloudRain size={17} /> },
    { id: "settings", label: isHi ? "सेटिंग्स" : "Settings", icon: <Settings size={17} /> },
  ];

  const handleGlobalSearch = (e) => {
    e.preventDefault();
    if (!globalSearch.trim()) return;
    setPage("library");
  };

  return (
    <div className="dashboard-layout">
      <aside className="sidebar no-print">
        <div>
          <button className="sidebar-brand" onClick={() => setPage("home")}>
            <span className="sidebar-brand-icon"><Leaf size={20} /></span>
            PlantCare AI
          </button>

          <nav className="sidebar-nav">
            {navItems.map((item) => (
              <button
                key={item.id}
                className={`side-item ${page === item.id ? "active" : ""}`}
                onClick={() => setPage(item.id)}
              >
                {item.icon} {item.label}
              </button>
            ))}
          </nav>
        </div>

        <div className="sidebar-footer">
          <button className="side-item" style={{ color: "#fca5a5" }} onClick={handleLogout}>
            <LogOut size={17} /> {isHi ? "लॉगआउट" : "Logout"}
          </button>
        </div>
      </aside>

      <div className="main-column">
        <header className="app-header no-print">
          <form className="header-search" onSubmit={handleGlobalSearch}>
            <Search size={16} color="#4f6c5a" />
            <input
              value={globalSearch}
              onChange={(e) => setGlobalSearch(e.target.value)}
              placeholder={isHi ? "फसल या रोग खोजें..." : "Search crops, diseases, or guides..."}
            />
          </form>

          <div className="top-right">
            <button className="secondary" style={{ padding: "6px 11px", fontSize: "0.82rem" }} type="button" onClick={toggleLang}>
              <Globe size={14} /> {isHi ? "EN" : "हिंदी"}
            </button>
            <button className="secondary" style={{ padding: "6px 10px" }} type="button" title="Weather Risk" onClick={() => setPage("weather")}>
              <CloudRain size={16} color="#15803d" />
            </button>
            <span className="user-badge">
              <User size={15} /> {user.name}
            </span>
          </div>
        </header>

        <main>
          {page === "home" && (
            <HomePage
              lang={lang}
              user={user}
              health={health}
              history={history}
              farmCrops={farmCrops}
              onNavigate={setPage}
            />
          )}
          {page === "diagnose" && <DiagnosePage apiBase={API} lang={lang} user={user} onSaveHistory={addHistory} />}
          {page === "farm" && (
            <MyFarmPage
              lang={lang}
              crops={farmCrops}
              onAddCrop={(c) => saveFarm([c, ...farmCrops])}
              onUpdateStatus={(id, st) => saveFarm(farmCrops.map((c) => (c.id === id ? { ...c, status: st } : c)))}
              onDeleteCrop={(id) => saveFarm(farmCrops.filter((c) => c.id !== id))}
              onDiagnoseCrop={() => setPage("diagnose")}
            />
          )}
          {page === "assistant" && <CropAssistantPage apiBase={API} lang={lang} />}
          {page === "library" && <LibraryPage apiBase={API} initialQuery={globalSearch} />}
          {page === "history" && <HistoryPage history={history} onClear={clearHistory} />}
          {page === "weather" && <WeatherTipsPage apiBase={API} lang={lang} />}
          {page === "settings" && (
            <SettingsPage user={user} lang={lang} onToggleLang={toggleLang} onLogout={handleLogout} />
          )}
        </main>

        <footer>
          <span>© 2026 PlantCare AI • Smart Agriculture for a Healthier Tomorrow</span>
          <span>Verify severe crop outbreaks with local agricultural experts</span>
        </footer>
      </div>
    </div>
  );
}
