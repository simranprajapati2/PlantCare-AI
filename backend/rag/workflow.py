"""
LangGraph + LangChain + Qdrant RAG Workflow for PlantCare-AI.
Connects PyTorch CNN prediction -> Conditional Routing -> Qdrant Retrieval -> Precautions Advisory.
"""

import os
import re
from pathlib import Path
from typing import Any, TypedDict
from dotenv import load_dotenv

from langgraph.graph import END, StateGraph
from langchain_core.prompts import ChatPromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_qdrant import QdrantVectorStore
from qdrant_client.models import FieldCondition, Filter, MatchValue

from backend.ml.inference import predict_bytes
from backend.rag.ingest import COLLECTION, LOCAL_QDRANT_DIR, get_embeddings, get_qdrant_client, ingest_knowledge

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")


class PlantCareState(TypedDict, total=False):
    raw_bytes: bytes
    ml_result: dict[str, Any]
    question: str
    history: list[dict[str, str]]
    retrieved_chunks: list[dict[str, str]]
    advisory_answer: str
    sources: list[str]


_CACHED_VS: QdrantVectorStore | None = None


def get_vectorstore(force_refresh: bool = False) -> QdrantVectorStore:
    global _CACHED_VS
    if force_refresh:
        _CACHED_VS = None

    if _CACHED_VS is None:
        embeddings = get_embeddings()
        url = os.getenv("QDRANT_URL", "").strip()
        if not url and not LOCAL_QDRANT_DIR.exists():
            ingest_knowledge()
        client = get_qdrant_client()
        if not client.collection_exists(COLLECTION):
            ingest_knowledge()

        _CACHED_VS = QdrantVectorStore(
            client=client,
            collection_name=COLLECTION,
            embedding=embeddings,
        )
    return _CACHED_VS


def cnn_classify_node(state: PlantCareState) -> PlantCareState:
    return {"ml_result": predict_bytes(state["raw_bytes"])}


def route_after_cnn(state: PlantCareState) -> str:
    return "retrieve_qdrant" if state["ml_result"].get("accepted") else END


def retrieve_qdrant_node(state: PlantCareState) -> PlantCareState:
    ml = state["ml_result"]
    plant = ml.get("plant", "")
    disease = ml.get("disease", "")
    class_name = ml.get("class_name", "")
    question = state.get("question", "").strip()

    vs = get_vectorstore()
    query = f"{plant} {disease} {question}".strip() if question else f"{plant} {disease} symptoms details treatment precautions"
    norm_cls = re.sub(r"[^a-z0-9]+", "_", class_name.lower()).strip("_")

    docs = []
    if norm_cls:
        try:
            flt = Filter(
                must=[FieldCondition(key="metadata.class_label_norm", match=MatchValue(value=norm_cls))]
            )
            docs = vs.similarity_search(query, k=4, filter=flt)
        except Exception:
            docs = []

    if not docs:
        docs = vs.similarity_search(query, k=4)

    chunks = [
        {
            "text": d.page_content,
            "source": str(d.metadata.get("source", "knowledge_base")),
            "class_label": str(d.metadata.get("class_label", "general")),
        }
        for d in docs
    ]
    sources = list(dict.fromkeys(c["source"] for c in chunks))
    return {"retrieved_chunks": chunks, "sources": sources}


def _extract_field(body: str, field_name: str) -> str:
    pattern = rf"^\s*[-*]?\s*\*\*{re.escape(field_name)}[^*]*\*\*:\s*(.+)$"
    matches = re.findall(pattern, body, flags=re.IGNORECASE | re.MULTILINE)
    if matches:
        return "\n".join(f"- {m.strip()}" for m in matches)
    return ""


def _format_offline_fallback(
    plant: str,
    disease: str,
    chunks: list[dict[str, str]],
    question: str = "",
    history: list[dict[str, str]] | None = None,
) -> str:
    history = history or []
    prev_assistant_msgs = [m.get("text", "") for m in history if m.get("role") == "assistant"]

    if not chunks and not question.strip():
        return f"### {plant} — {disease}\n\nNo specific care guide found yet for this condition."

    cleaned_blocks = []
    for c in chunks:
        lines = [ln for ln in c["text"].splitlines() if not ln.strip().startswith("## Class:")]
        cleaned_blocks.append("\n".join(lines).strip())
    body = "\n\n".join(b for b in cleaned_blocks if b)

    # Initial diagnosis card (no follow-up question yet)
    if not question.strip():
        return f"### {plant} — {disease}\n\n{body}"

    q = question.lower().strip()
    symptoms_txt = _extract_field(body, "Symptoms")
    treatment_txt = _extract_field(body, "Treatment")
    precaution_txt = _extract_field(body, "Precautions")

    # Topic-specific answers
    if any(w in q for w in ("symptom", "sign", "look", "spot", "leaf")):
        ans = symptoms_txt or body
        return f"### Visual Symptoms for {plant} ({disease})\n\n{ans}"

    if any(w in q for w in ("organic", "natural", "neem", "home", "bio")):
        return (
            f"### Organic & Low-Chemical Options for {plant} ({disease})\n\n"
            "- Spray cold-pressed **neem oil** or potassium bicarbonate early in the morning or late afternoon.\n"
            "- Remove heavily infected lower leaves to lower spore load naturally.\n"
            "- Apply compost tea or *Trichoderma*-enriched organic matter around the root zone to boost vigor."
        )

    if any(w in q for w in ("treat", "cure", "medicine", "fungicide", "spray", "chemical", "control")):
        ans = treatment_txt or (
            "- Prune and safely dispose of severely affected leaves.\n"
            "- Apply a crop-appropriate bio-fungicide or copper/sulfur protectant per label directions.\n"
            "- Always consult a local agriculture officer before mixing chemical sprays."
        )
        return f"### Recommended Treatment & Management for {plant} ({disease})\n\n{ans}"

    if any(w in q for w in ("water", "irrigat", "rain", "humid", "moisture")):
        return (
            f"### Watering & Moisture Precautions for {plant} ({disease})\n\n"
            "- Switch to **root-zone / drip irrigation** and avoid wetting foliage from overhead.\n"
            "- Water early in the morning so leaves dry quickly before nightfall.\n"
            "- Improve field/pot drainage and add organic mulch to stop soil-splash onto lower leaves."
        )

    # Progressive non-repeating tips for "precaution", "another", "more", "next", etc.
    precaution_stages = [
        (
            f"### Primary Precautions for {plant} ({disease})\n\n"
            + (precaution_txt + "\n" if precaution_txt else "")
            + "- Promptly remove and destroy infected leaves/mummified fruit (do not compost).\n"
            "- Avoid working among plants while foliage is wet to stop pathogen spread."
        ),
        (
            f"### Watering & Canopy Airflow Precautions ({plant})\n\n"
            "- Water strictly at the base in the morning; avoid evening overhead sprinklers.\n"
            "- Prune overcrowded inner shoots so sunlight and air dry the canopy quickly.\n"
            "- Mulch soil around the stem to block rain-splash spores."
        ),
        (
            f"### Sanitation, Tools & Crop Rotation Precautions ({plant})\n\n"
            "- Disinfect pruning shears and stakes with 70% alcohol or 10% bleach between plants.\n"
            "- Clear weeds and crop debris from field borders after harvest.\n"
            "- Rotate away from closely related host crops for 2–3 seasons and use certified resistant seed."
        ),
        (
            f"### Monitoring & Long-Term Prevention ({plant})\n\n"
            "- Scout lower and inner leaves every 5–7 days during warm or humid weather.\n"
            "- Maintain balanced NPK + micronutrients (avoid excess nitrogen that creates soft susceptible growth).\n"
            "- Contact your local agricultural extension center if lesions spread rapidly across upper leaves."
        ),
    ]

    for stage_answer in precaution_stages:
        if stage_answer not in prev_assistant_msgs:
            return stage_answer

    # If all stages have been shown, cycle deterministically with a clear note
    idx = len(prev_assistant_msgs) % len(precaution_stages)
    return precaution_stages[idx]


def generate_advisory_node(state: PlantCareState) -> PlantCareState:
    ml = state["ml_result"]
    chunks = state.get("retrieved_chunks", [])
    question = state.get("question", "").strip()
    history = state.get("history", [])
    context = "\n\n---\n\n".join(f"Source: {c['source']}\n{c['text']}" for c in chunks)

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key or not api_key.startswith("AIza"):
        return {
            "advisory_answer": _format_offline_fallback(
                ml.get("plant", "Plant"),
                ml.get("disease", "Condition"),
                chunks,
                question,
                history=history,
            )
        }

    model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()
    if not model or model == "gemini-3.8-flash":
        model = "gemini-2.5-flash"

    history_text = "\n".join(
        f"{m.get('role', 'user').title()}: {m.get('text', '')}" for m in history[-6:]
    )

    try:
        llm = ChatGoogleGenerativeAI(model=model, google_api_key=api_key, temperature=0.25)
        prompt = ChatPromptTemplate.from_messages([
            (
                "system",
                "You are PlantCare AI, a cautious agricultural assistant. Answer strictly using the retrieved knowledge below. "
                "Do not repeat earlier answers verbatim; if the user asks 'another' or 'more', provide new distinct precautions or tips. "
                "Do not invent pesticide dosages. Recommend consulting local agricultural experts for severe outbreaks.",
            ),
            (
                "human",
                "Plant: {plant}\nCondition: {disease}\nConfidence: {confidence}%\n"
                "Visual Symptoms: {symptoms}\n"
                "Recent Conversation:\n{history}\n\n"
                "Current User Question: {question}\n\n"
                "Retrieved Reference Knowledge:\n{context}",
            ),
        ])

        resp = (prompt | llm).invoke({
            "plant": ml.get("plant", "Unknown"),
            "disease": ml.get("disease", "Unknown"),
            "confidence": f"{ml.get('confidence', 0) * 100:.1f}",
            "symptoms": ml.get("visual_symptoms", "Not specified"),
            "history": history_text or "None",
            "question": question or "Explain this prediction and provide disease details, treatment, and precautions.",
            "context": context or "No relevant documents found in reference library.",
        })
        return {"advisory_answer": resp.content}
    except Exception:
        return {
            "advisory_answer": _format_offline_fallback(
                ml.get("plant", "Plant"),
                ml.get("disease", "Condition"),
                chunks,
                question,
                history=history,
            )
        }


def build_graph():
    g = StateGraph(PlantCareState)
    g.add_node("cnn_classify", cnn_classify_node)
    g.add_node("retrieve_qdrant", retrieve_qdrant_node)
    g.add_node("generate_advisory", generate_advisory_node)

    g.set_entry_point("cnn_classify")
    g.add_conditional_edges(
        "cnn_classify",
        route_after_cnn,
        {"retrieve_qdrant": "retrieve_qdrant", END: END},
    )
    g.add_edge("retrieve_qdrant", "generate_advisory")
    g.add_edge("generate_advisory", END)
    return g.compile()


_GRAPH = None


def run_diagnosis_pipeline(raw_bytes: bytes) -> dict[str, Any]:
    global _GRAPH
    if _GRAPH is None:
        _GRAPH = build_graph()

    state = _GRAPH.invoke({"raw_bytes": raw_bytes})
    ml = state["ml_result"]
    if not ml.get("accepted"):
        return ml

    return {
        "accepted": True,
        "status": "ok",
        "plant": ml["plant"],
        "disease": ml["disease"],
        "class_name": ml["class_name"],
        "confidence": ml["confidence"],
        "classifier_engine": ml.get("classifier_engine", "PyTorch MobileNetV2 CNN"),
        "prediction": ml["prediction"],
        "predictions": ml["predictions"],
        "advisory": {
            "answer": state.get("advisory_answer", ""),
            "sources": state.get("sources", []),
        },
        "retrieved_chunks": state.get("retrieved_chunks", []),
    }


def answer_followup(
    plant: str,
    disease: str,
    question: str,
    class_name: str = "",
    history: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    state: PlantCareState = {
        "ml_result": {
            "plant": plant,
            "disease": disease,
            "class_name": class_name or f"{plant}___{disease}".lower().replace(" ", "_"),
            "confidence": 1.0,
        },
        "question": question,
        "history": history or [],
    }
    state.update(retrieve_qdrant_node(state))
    state.update(generate_advisory_node(state))
    return {
        "answer": state.get("advisory_answer", ""),
        "sources": state.get("sources", []),
    }
