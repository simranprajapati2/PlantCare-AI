import React from "react";
import { Activity, ArrowRight, BookOpen, History, Leaf, ShieldCheck, Sparkles, Sprout } from "lucide-react";

export default function HomePage({ user, health, historyCount, onNavigate }) {
  return (
    <div>
      <section className="hero">
        <div className="eyebrow">
          <Sparkles size={14} /> HELLO, {user?.name?.toUpperCase() || "FARMER"} • READY TO CHECK YOUR CROPS
        </div>
        <h1>
          Spot leaf diseases early.
          <br />
          <em>Protect every harvest.</em>
        </h1>
        <p>
          Take a quick photo of any plant leaf to see what is affecting your crop, get clear care and
          precaution steps, and keep a clean record of all your field checks.
        </p>
        <div className="upload-actions" style={{ maxWidth: 460, marginBottom: 20 }}>
          <button className="primary" onClick={() => onNavigate("diagnose")}>
            <Sparkles size={17} /> Check a Leaf Photo <ArrowRight size={16} />
          </button>
          <button className="secondary" onClick={() => onNavigate("library")}>
            <BookOpen size={16} /> Browse Crop Guides
          </button>
        </div>
        <div className="trust">
          <span><ShieldCheck size={16} /> Filters out non-leaf photos</span>
          <span><Activity size={16} /> Fast, clear disease match</span>
          <span><Sprout size={16} /> Simple step-by-step precautions</span>
        </div>
      </section>

      <section className="grid-4">
        <div className="stat-card">
          <span>Leaf Conditions</span>
          <strong>{health?.total_classes ?? 64}</strong>
        </div>
        <div className="stat-card">
          <span>Crops Supported</span>
          <strong>{health?.total_plants ?? 19}</strong>
        </div>
        <div className="stat-card">
          <span>Care Reference Guides</span>
          <strong>{health?.kb_files?.length ?? 5}</strong>
        </div>
        <div className="stat-card">
          <span>Your Past Checks</span>
          <strong>{historyCount}</strong>
        </div>
      </section>

      <section className="grid-3">
        <button className="card-link" onClick={() => onNavigate("diagnose")}>
          <Leaf size={26} color="#15803d" />
          <h3>1. Check Leaf Health</h3>
          <p>Upload a leaf photo to find the crop condition, warning signs, and easy precautions.</p>
        </button>
        <button className="card-link" onClick={() => onNavigate("library")}>
          <BookOpen size={26} color="#15803d" />
          <h3>2. Crop Encyclopedia</h3>
          <p>Search simple care guides for any plant or add your own reference guide files.</p>
        </button>
        <button className="card-link" onClick={() => onNavigate("history")}>
          <History size={26} color="#15803d" />
          <h3>3. Scan History</h3>
          <p>See all your previous leaf checks in one table and print a clean summary anytime.</p>
        </button>
      </section>
    </div>
  );
}
