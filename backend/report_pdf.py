"""
Generates a clean A4 PDF Care Report using Pillow (already installed — zero extra dependencies).
Includes PlantCare AI header, grower info, uploaded leaf thumbnail, identified crop & condition,
match confidence, and wrapped care, treatment, and precautions guidance.
"""

import io
import re
import textwrap
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont


def _load_font(size: int, bold: bool = False):
    candidates = [
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for path in candidates:
        try:
            return ImageFont.truetype(path, size=size)
        except Exception:
            continue
    return ImageFont.load_default()


def _clean_text(raw: str) -> str:
    txt = str(raw or "")
    lines = []
    for ln in txt.splitlines():
        s = ln.strip()
        if s.startswith("## Class:"):
            continue
        s = re.sub(r"^#{1,4}\s+", "", s)
        s = s.replace("**", "").replace("*", "")
        # Keep ASCII/Latin-friendly punctuation
        s = s.replace("—", "-").replace("–", "-").replace("•", "-")
        lines.append(s)
    return "\n".join(lines).strip()


def generate_care_report_pdf(
    plant: str,
    disease: str,
    confidence: float,
    advisory_text: str,
    user_name: str = "Grower",
    leaf_image_bytes: bytes | None = None,
    sources: list[str] | None = None,
) -> bytes:
    width, height = 1240, 1754  # A4 @ 150 DPI
    page = Image.new("RGB", (width, height), "#ffffff")
    draw = ImageDraw.Draw(page)

    f_title = _load_font(38, bold=True)
    f_sub = _load_font(20, bold=False)
    f_h2 = _load_font(26, bold=True)
    f_bold = _load_font(22, bold=True)
    f_body = _load_font(20, bold=False)
    f_small = _load_font(17, bold=False)

    # Top green banner
    draw.rectangle([(0, 0), (width, 150)], fill="#15803d")
    draw.text((56, 36), "PlantCare AI - Leaf Health & Care Report", fill="#ffffff", font=f_title)
    date_str = datetime.now().strftime("%d %b %Y, %I:%M %p")
    draw.text((56, 92), f"Prepared for: {user_name}   |   Date: {date_str}", fill="#dcfce7", font=f_sub)

    # Summary card
    card_top = 185
    card_bottom = 445
    draw.rounded_rectangle([(56, card_top), (width - 56, card_bottom)], radius=18, fill="#f3faf5", outline="#bfe3ca", width=2)

    text_x = 84
    if leaf_image_bytes:
        try:
            thumb = Image.open(io.BytesIO(leaf_image_bytes)).convert("RGB")
            thumb.thumbnail((220, 220))
            page.paste(thumb, (width - 56 - 24 - thumb.width, card_top + 20))
        except Exception:
            pass

    draw.text((text_x, card_top + 24), "IDENTIFIED CROP", fill="#15803d", font=f_small)
    draw.text((text_x, card_top + 52), str(plant), fill="#102619", font=f_title)
    draw.text((text_x, card_top + 108), f"Condition: {disease}", fill="#166534", font=f_h2)
    draw.text((text_x, card_top + 154), f"Match Confidence: {confidence * 100:.1f}%", fill="#102619", font=f_bold)
    if sources:
        src_text = ", ".join(dict.fromkeys(str(s) for s in sources))
        draw.text((text_x, card_top + 196), f"Reference Guide: {src_text}", fill="#4f6c5a", font=f_small)

    # Body: Care, Treatment & Precautions
    y = card_bottom + 42
    draw.text((56, y), "Care, Treatment & Precautions", fill="#15803d", font=f_h2)
    y += 42
    draw.line([(56, y), (width - 56, y)], fill="#d5e5da", width=2)
    y += 22

    cleaned = _clean_text(advisory_text)
    max_chars = 88
    for para in cleaned.splitlines():
        if y > height - 110:
            break
        if not para.strip():
            y += 12
            continue
        wrapped = textwrap.wrap(para, width=max_chars) or [para]
        for line in wrapped:
            if y > height - 110:
                break
            is_bullet = line.strip().startswith("-")
            draw.text((72 if is_bullet else 56, y), line, fill="#102619", font=f_body)
            y += 30

    # Footer
    draw.line([(56, height - 80), (width - 56, height - 80)], fill="#d5e5da", width=2)
    draw.text(
        (56, height - 60),
        "PlantCare AI Advisory - Verify severe outbreaks and chemical sprays with local agricultural experts.",
        fill="#4f6c5a",
        font=f_small,
    )

    out = io.BytesIO()
    page.save(out, format="PDF", resolution=150.0)
    return out.getvalue()
