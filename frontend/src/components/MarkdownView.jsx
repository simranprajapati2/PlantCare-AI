import React from "react";

function renderInline(text) {
  const parts = String(text).split(/(\*\*[^*]+\*\*|\*[^*]+\*)/g);
  return parts.map((part, idx) => {
    if (part.startsWith("**") && part.endsWith("**") && part.length > 4) {
      return <strong key={idx}>{part.slice(2, -2)}</strong>;
    }
    if (part.startsWith("*") && part.endsWith("*") && part.length > 2) {
      return <em key={idx}>{part.slice(1, -1)}</em>;
    }
    return <React.Fragment key={idx}>{part}</React.Fragment>;
  });
}

export default function MarkdownView({ text }) {
  if (!text) return null;
  let safeText = text;
  if (typeof text !== "string") {
    safeText = Array.isArray(text)
      ? text.map((p) => (typeof p === "string" ? p : p?.text || JSON.stringify(p))).join("\n")
      : text?.text || JSON.stringify(text);
  }
  const lines = String(safeText).split(/\r?\n/);
  const blocks = [];
  let bullets = [];

  const flushBullets = (keyPrefix) => {
    if (bullets.length > 0) {
      blocks.push(
        <ul key={`${keyPrefix}-ul`} style={{ marginLeft: 18, marginBottom: 8 }}>
          {bullets.map((b, i) => (
            <li key={i} style={{ marginBottom: 3 }}>{renderInline(b)}</li>
          ))}
        </ul>
      );
      bullets = [];
    }
  };

  lines.forEach((rawLine, i) => {
    const line = rawLine.trim();
    if (!line || line === "---") {
      flushBullets(`b-${i}`);
      return;
    }
    if (line.startsWith("## Class:")) {
      return;
    }
    if (line.startsWith("### ") || line.startsWith("## ")) {
      flushBullets(`h-${i}`);
      const heading = line.replace(/^#{2,3}\s+/, "");
      blocks.push(
        <h4 key={`h-${i}`} style={{ color: "#15803d", margin: "10px 0 4px", fontSize: "0.98rem" }}>
          {renderInline(heading)}
        </h4>
      );
      return;
    }
    if (line.startsWith("- ") || line.startsWith("* ")) {
      bullets.push(line.slice(2));
      return;
    }
    flushBullets(`p-${i}`);
    blocks.push(
      <p key={`p-${i}`} style={{ marginBottom: 6 }}>
        {renderInline(line)}
      </p>
    );
  });

  flushBullets("end");
  return <div>{blocks}</div>;
}
