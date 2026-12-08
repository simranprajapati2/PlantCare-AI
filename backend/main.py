"""
FastAPI Backend for PlantCare AI.
Provides user authentication, leaf diagnosis, crop encyclopedia search, and care advisory endpoints.
"""

import os
import threading
from pathlib import Path
from typing import Any
from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pydantic import BaseModel

from backend.auth import authenticate_user, register_user
from backend.care_features import fetch_weather_risk
from backend.ml.inference import SUPPORTED_CLASSES, format_label, get_supported_plants, load_model
from backend.rag.ingest import KB, LOCAL_QDRANT_DIR, ingest_knowledge
from backend.rag.workflow import answer_followup, get_vectorstore, run_diagnosis_pipeline
from backend.report_pdf import generate_care_report_pdf

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

app = FastAPI(title="PlantCare AI API", version="2.0")


@app.on_event("startup")
def _warmup_models():
    def _bg():
        try:
            load_model()
            get_vectorstore()
        except Exception:
            pass
    threading.Thread(target=_bg, daemon=True).start()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class RegisterRequest(BaseModel):
    name: str
    email: str
    password: str


class LoginRequest(BaseModel):
    email: str
    password: str


@app.post("/api/auth/register")
def api_register(req: RegisterRequest):
    try:
        return {"user": register_user(req.name, req.email, req.password)}
    except ValueError as e:
        raise HTTPException(400, str(e)) from e


@app.post("/api/auth/login")
def api_login(req: LoginRequest):
    try:
        return {"user": authenticate_user(req.email, req.password)}
    except ValueError as e:
        raise HTTPException(401, str(e)) from e


@app.get("/api/health")
def health():
    qdrant_ready = LOCAL_QDRANT_DIR.exists() or bool(os.getenv("QDRANT_URL", "").strip())
    kb_files = [
        p.name
        for p in sorted(KB.glob("*"))
        if p.is_file() and p.name.lower() not in {"readme.md", "disease_care_template.md"}
    ] if KB.exists() else []
    return {
        "status": "ok",
        "qdrant_ready": qdrant_ready,
        "total_classes": len(SUPPORTED_CLASSES),
        "total_plants": len(get_supported_plants()),
        "kb_files": kb_files,
    }


@app.get("/api/plants")
def list_plants():
    grouped: dict[str, list[dict[str, str]]] = {}
    for cls in SUPPORTED_CLASSES:
        plant, disease = format_label(cls)
        grouped.setdefault(plant, []).append({"class_label": cls, "disease": disease})
    return {
        "plants": get_supported_plants(),
        "classes": SUPPORTED_CLASSES,
        "grouped": grouped,
    }


@app.post("/api/predict")
async def predict(file: UploadFile = File(...), lang: str = Form("en")):
    if not file.filename or not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(400, "Please select a leaf image file.")
    raw = await file.read()
    if not raw:
        raise HTTPException(400, "No image received. Please insert an image.")
    if len(raw) > 8 * 1024 * 1024:
        raise HTTPException(413, "Image must be smaller than 8 MB.")
    try:
        return run_diagnosis_pipeline(raw, lang=lang)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    except RuntimeError as e:
        raise HTTPException(503, str(e)) from e
    except Exception as e:
        raise HTTPException(500, f"Diagnosis error: {e}") from e


class ChatRequest(BaseModel):
    plant: str = "General Crops"
    disease: str = "Crop Care"
    question: str
    confidence: float | None = None
    class_name: str = ""
    history: list[dict[str, Any]] = []
    lang: str = "en"


@app.post("/api/ask")
@app.post("/api/chat")
def chat(req: ChatRequest):
    try:
        return answer_followup(
            plant=req.plant,
            disease=req.disease,
            question=req.question,
            class_name=req.class_name,
            history=req.history,
            lang=req.lang,
        )
    except RuntimeError as e:
        raise HTTPException(503, str(e)) from e
    except Exception as e:
        raise HTTPException(500, f"Advisory error: {e}") from e


@app.get("/api/weather")
def weather_risk(city: str = "", lang: str = "en"):
    try:
        return fetch_weather_risk(city=city, lang=lang)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    except Exception as e:
        raise HTTPException(503, f"Weather service unavailable: {e}") from e


@app.get("/api/search-kb")
def search_kb(q: str = "", limit: int = 6):
    query = q.strip()
    if not query:
        raise HTTPException(400, "Search query cannot be empty.")
    try:
        vs = get_vectorstore()
        docs = vs.similarity_search(query, k=min(max(limit, 1), 15))
        return {
            "query": query,
            "results": [
                {
                    "text": d.page_content,
                    "source": str(d.metadata.get("source", "knowledge_base")),
                    "class_label": str(d.metadata.get("class_label", "general")),
                }
                for d in docs
            ],
        }
    except Exception as e:
        raise HTTPException(500, f"Search error: {e}") from e


@app.post("/api/upload-kb")
async def upload_kb(file: UploadFile = File(...)):
    filename = Path(file.filename or "").name
    if Path(filename).suffix.lower() not in {".md", ".txt", ".pdf"}:
        raise HTTPException(400, "Only .md, .txt, or .pdf files are supported.")
    KB.mkdir(parents=True, exist_ok=True)
    dest = KB / filename
    dest.write_bytes(await file.read())
    try:
        count = ingest_knowledge()
        get_vectorstore(force_refresh=True)
        return {"status": "ok", "filename": filename, "chunks": count}
    except Exception as e:
        raise HTTPException(500, f"Uploaded file, but indexing failed: {e}") from e


@app.post("/api/ingest")
def rebuild_index():
    try:
        count = ingest_knowledge()
        get_vectorstore(force_refresh=True)
        return {"status": "ok", "chunks": count}
    except Exception as e:
        raise HTTPException(500, f"Index refresh failed: {e}") from e


@app.post("/api/report-pdf")
async def export_report_pdf(
    plant: str = Form(...),
    disease: str = Form(...),
    confidence: float = Form(...),
    advisory_text: str = Form(""),
    user_name: str = Form("Grower"),
    sources: str = Form(""),
    file: UploadFile | None = File(None),
):
    img_bytes = await file.read() if file is not None else None
    src_list = [s.strip() for s in sources.split(",") if s.strip()]
    pdf_bytes = generate_care_report_pdf(
        plant=plant,
        disease=disease,
        confidence=confidence,
        advisory_text=advisory_text,
        user_name=user_name,
        leaf_image_bytes=img_bytes,
        sources=src_list,
    )
    safe_name = f"plantcare_{plant}_{disease}".lower().replace(" ", "_") + ".pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{safe_name}"'},
    )
