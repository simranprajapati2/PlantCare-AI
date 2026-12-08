import React, { useState } from "react";
import { AlertCircle, CheckCircle2, Leaf, Lock, LogIn, Sprout } from "lucide-react";

export default function LoginPage({ apiBase, onLoginSuccess, onBackHome }) {
  const [mode, setMode] = useState("login");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const submitAuth = async (e) => {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      const endpoint = mode === "login" ? "/api/auth/login" : "/api/auth/register";
      const payload = mode === "login" ? { email, password } : { name, email, password };
      const res = await fetch(`${apiBase}${endpoint}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Authentication failed.");
      onLoginSuccess(data.user);
    } catch (err) {
      setError(err.message || "Could not connect to server.");
    } finally {
      setBusy(false);
    }
  };

  const loginDemo = async () => {
    setError("");
    setBusy(true);
    try {
      const res = await fetch(`${apiBase}/api/auth/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: "farmer@plantcare.ai", password: "farmer123" }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Demo login failed.");
      onLoginSuccess(data.user);
    } catch (err) {
      setError(err.message || "Could not connect to server.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="auth-shell">
      <div className="auth-hero">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 10 }}>
          <div className="auth-brand">
            <span className="auth-brand-icon"><Leaf size={24} /></span>
            PlantCare AI
          </div>
          {onBackHome && (
            <button
              type="button"
              className="secondary"
              style={{ background: "rgba(255,255,255,0.14)", color: "#fff", borderColor: "rgba(255,255,255,0.28)" }}
              onClick={onBackHome}
            >
              ← Home
            </button>
          )}
        </div>

        <div className="auth-hero-copy">
          <h1>Smart Crop Health &amp; Leaf Disease Advisory</h1>
          <p>
            Identify leaf diseases in seconds across 19+ crops, receive safe treatment and prevention
            guidelines, and keep track of every field inspection in one place.
          </p>
          <div className="auth-highlights">
            <div><CheckCircle2 size={18} /> Instant leaf disease screening across 60+ conditions</div>
            <div><Sprout size={18} /> Practical care steps and crop precautions</div>
            <div><Lock size={18} /> Automatic rejection of non-leaf or unsupported photos</div>
          </div>
        </div>

        <div style={{ fontSize: "0.84rem", color: "#bbf7d0" }}>
          © 2026 PlantCare AI • Precision Crop Care Platform
        </div>
      </div>

      <div className="auth-card-wrap">
        <div className="auth-card">
          <div className="auth-tabs">
            <button
              type="button"
              className={`auth-tab ${mode === "login" ? "active" : ""}`}
              onClick={() => { setMode("login"); setError(""); }}
            >
              Sign In
            </button>
            <button
              type="button"
              className={`auth-tab ${mode === "register" ? "active" : ""}`}
              onClick={() => { setMode("register"); setError(""); }}
            >
              Create Account
            </button>
          </div>

          <h2 style={{ marginBottom: 4 }}>
            {mode === "login" ? "Welcome back" : "Create your grower account"}
          </h2>
          <p style={{ color: "#52705d", fontSize: "0.9rem", marginBottom: 18 }}>
            {mode === "login"
              ? "Sign in to access leaf diagnosis, crop guides, and scan history."
              : "Register to save your crop scans and care advisories."}
          </p>

          <form onSubmit={submitAuth}>
            {mode === "register" && (
              <label className="auth-field">
                Full Name
                <input
                  type="text"
                  required
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="e.g. Simran Prajapati"
                />
              </label>
            )}

            <label className="auth-field">
              Email Address
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="name@example.com"
              />
            </label>

            <label className="auth-field">
              Password
              <input
                type="password"
                required
                minLength={6}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Enter password (min 6 characters)"
              />
            </label>

            {error && (
              <div className="alert error" style={{ marginBottom: 14 }}>
                <AlertCircle size={17} /> {error}
              </div>
            )}

            <button className="primary" style={{ width: "100%" }} disabled={busy} type="submit">
              <LogIn size={17} /> {busy ? "Please wait..." : mode === "login" ? "Sign In" : "Create Account"}
            </button>
          </form>

          <div className="auth-divider">or</div>

          <button
            type="button"
            className="secondary"
            style={{ width: "100%", justifyContent: "center" }}
            disabled={busy}
            onClick={loginDemo}
          >
            Continue with Demo Farmer Account
          </button>
        </div>
      </div>
    </div>
  );
}
