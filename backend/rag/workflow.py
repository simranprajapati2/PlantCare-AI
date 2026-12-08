"""
LangGraph + LangChain + Qdrant RAG Workflow for PlantCare-AI.
Supports English & Hindi output, severity assessment, 7-day checklist, and non-repeating follow-up Q&A.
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

from backend.care_features import assess_severity, get_7_day_checklist
from backend.ml.inference import predict_bytes
from backend.rag.ingest import COLLECTION, get_embeddings, get_qdrant_client, ingest_knowledge

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")


class PlantCareState(TypedDict, total=False):
    raw_bytes: bytes
    lang: str
    ml_result: dict[str, Any]
    question: str
    history: list[dict[str, Any]]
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
    query = (
        f"{plant} {disease} {question}".strip()
        if question
        else f"{plant} {disease} symptoms details treatment precautions"
    )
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


def _pick_non_repeating(candidates: list[str], prev_msgs: list[str]) -> str:
    for cand in candidates:
        if cand not in prev_msgs:
            return cand
    return candidates[len(prev_msgs) % len(candidates)]


def _has_keyword(q: str, words: tuple[str, ...]) -> bool:
    for w in words:
        if re.search(rf"(?<!\w){re.escape(w)}(?!\w)", q) or (len(w) >= 5 and w in q):
            return True
    return False


def _format_offline_fallback(
    plant: str,
    disease: str,
    chunks: list[dict[str, str]],
    question: str = "",
    history: list[dict[str, Any]] | None = None,
    lang: str = "en",
) -> str:
    history = history or []
    prev_assistant_msgs = [
        str(m.get("text", "")) for m in history if isinstance(m, dict) and m.get("role") == "assistant"
    ]
    is_hi = lang == "hi"

    cleaned_blocks = []
    for c in chunks:
        lines = [ln for ln in c["text"].splitlines() if not ln.strip().startswith("## Class:")]
        cleaned_blocks.append("\n".join(lines).strip())
    body = "\n\n".join(b for b in cleaned_blocks if b)

    symptoms_txt = _extract_field(body, "Symptoms")
    treatment_txt = _extract_field(body, "Treatment")
    precaution_txt = _extract_field(body, "Precautions")

    if not question.strip():
        if is_hi:
            return (
                f"### {plant} — {disease} (देखभाल गाइड)\n\n"
                f"**प्रमुख लक्षण:**\n{symptoms_txt or '- पत्तियों पर धब्बे, पीलापन या मुरझाने के लक्षण देखें।'}\n\n"
                f"**उपचार एवं प्रबंधन:**\n{treatment_txt or '- प्रभावित पत्तियों को सावधानी से हटाएं और विशेषज्ञ की सलाह से सुरक्षित स्प्रे करें।'}\n\n"
                f"**मुख्य सावधानियां:**\n{precaution_txt or '- सुबह जड़ों में पानी दें, पत्तियों को सूखा रखें और औजार साफ रखें।'}"
            )
        if not chunks:
            return f"### {plant} — {disease}\n\nNo specific care guide found yet for this condition."
        return f"### {plant} — {disease}\n\n{body}"

    q = question.lower().strip()

    if _has_keyword(q, ("yellow", "chlorosis", "turning yellow", "peela", "pila", "पीली")):
        if is_hi:
            return (
                f"### {plant}: पत्तियां पीली पड़ने के मुख्य कारण\n\n"
                "- **पोषक तत्वों की कमी:** विशेषकर नाइट्रोजन (N) या मैग्नीशियम की कमी से पुरानी पत्तियां पीली पड़ती हैं।\n"
                "- **अधिक पानी या खराब जल निकासी:** जड़ों में पानी भरने से पत्तियां पीली होकर मुरझा सकती हैं।\n"
                "- **शुरुआती रोग या रस चूसक कीट:** निचली पत्तियों पर धब्बे या सफेद मक्खी/माइट्स की जांच करें।\n\n"
                "**तुरंत उपाय:**\n"
                "- मिट्टी की नमी जांचें और केवल जरूरत होने पर सुबह पानी दें।\n"
                "- संतुलित जैविक खाद या कम्पोस्ट दें और संक्रमित निचली पत्तियां हटा दें।"
            )
        return (
            f"### Why {plant} Leaves Turn Yellow\n\n"
            "- **Nutrient Deficiency:** Nitrogen or magnesium deficiency often turns older lower leaves yellow.\n"
            "- **Overwatering / Poor Drainage:** Soggy roots block nutrient uptake and cause uniform yellowing.\n"
            "- **Early Fungal / Viral Stress:** Check leaf undersides for spots, whiteflies, or spider mites.\n\n"
            "**Recommended Immediate Steps:**\n"
            "- Check topsoil moisture before watering and ensure good drainage.\n"
            "- Remove heavily yellowed lower leaves and apply balanced compost or NPK nutrition."
        )

    if _has_keyword(q, ("plan", "short", "shoert", "schedule", "routine", "योजना")):
        if is_hi:
            return (
                f"### {plant} ({disease}) — संक्षिप्त देखभाल योजना\n\n"
                "- **दिन 1:** पीली या रोगग्रस्त पत्तियों को सावधानी से काटकर नष्ट करें।\n"
                "- **दिन 2:** सुबह जड़ों में पानी दें; शाम को पत्तियों को गीला न करें।\n"
                "- **दिन 4:** हल्के मौसम में जैविक नीम तेल या सुरक्षित फंगीसाइड का छिड़काव करें।\n"
                "- **दिन 7:** नई पत्तियों की दोबारा जांच करें।"
            )
        return (
            f"### Short Care Plan for {plant} ({disease})\n\n"
            "- **Day 1:** Prune and dispose of heavily spotted or yellowing leaves.\n"
            "- **Day 2:** Water only at the root zone in the morning; avoid wet foliage overnight.\n"
            "- **Day 4:** Apply an organic neem spray or extension-approved protectant if symptoms persist.\n"
            "- **Day 7:** Inspect fresh upper leaves and re-scan if new spots appear."
        )

    if _has_keyword(q, ("process", "care", "step", "how", "sumthing", "something", "kya", "kaise", "paani", "batao")):
        if is_hi:
            care_hi = [
                (
                    f"### {plant} की देखभाल प्रक्रिया (चरण-दर-चरण)\n\n"
                    "- **1. दैनिक जांच:** सुबह ऊपरी और निचली पत्तियों पर धब्बे या कीट देखें।\n"
                    "- **2. सही सिंचाई:** केवल सुबह जड़ों के पास पानी दें; रात में पत्तियां गीली न छोड़ें।\n"
                    "- **3. छंटाई और सफाई:** सूखी या पीली पत्तियां हटाएं और खेत/गमले से खरपतवार साफ रखें।\n"
                    "- **4. जैविक सुरक्षा:** हर 10–14 दिन में नीम तेल या कम्पोस्ट टी का हल्का छिड़काव करें।"
                ),
                (
                    f"### {plant} के लिए अतिरिक्त मिट्टी और पोषण सलाह\n\n"
                    "- **हवा और धूप:** पौधों के बीच पर्याप्त दूरी रखें ताकि सुबह की ओस जल्दी सूखे।\n"
                    "- **मल्चिंग:** जड़ों के पास सूखी घास/पुआल की परत बिछाएं ताकि मिट्टी के छींटे पत्तों पर न पड़ें।\n"
                    "- **संतुलित खाद:** अधिक यूरिया से बचें; वर्मीकम्पोस्ट और पोटाश का संतुलन बनाए रखें।"
                ),
            ]
            return _pick_non_repeating(care_hi, prev_assistant_msgs)

        care_en = [
            (
                f"### Step-by-Step Care Process for {plant}\n\n"
                "- **1. Daily Check:** Inspect both upper and lower leaf surfaces for early spots or pests.\n"
                "- **2. Smart Watering:** Water at the soil base in the morning; avoid wet leaves at night.\n"
                "- **3. Prune & Clean:** Remove yellowed or damaged lower leaves and keep soil weed-free.\n"
                "- **4. Safe Protection:** Use neem oil or organic compost tea preventively every 10–14 days."
            ),
            (
                f"### Additional Crop Care & Soil Tips ({plant})\n\n"
                "- **Airflow & Spacing:** Ensure plants have enough room so sunlight dries morning dew quickly.\n"
                "- **Mulching:** Add dry straw or organic mulch to keep moisture steady and stop soil splash.\n"
                "- **Balanced Nutrition:** Avoid excess nitrogen; provide balanced compost, potash, and micronutrients."
            ),
        ]
        return _pick_non_repeating(care_en, prev_assistant_msgs)

    if _has_keyword(q, ("symptom", "sign", "look", "spot", "leaf", "लक्षण")):
        if is_hi:
            return f"### {plant} ({disease}) के लक्षण\n\n{symptoms_txt or '- पत्तियों पर असामान्य धब्बे, रंग बदलना या किनारे सूखना।'}"
        return f"### Visual Symptoms for {plant} ({disease})\n\n{symptoms_txt or body}"

    if _has_keyword(q, ("organic", "natural", "neem", "home", "bio", "जैविक", "नीम")):
        if is_hi:
            return (
                f"### {plant} ({disease}) के लिए जैविक उपाय\n\n"
                "- सुबह या शाम ठंडे समय में **नीम तेल (Neem Oil)** का छिड़काव करें।\n"
                "- अधिक संक्रमित निचली पत्तियों को काटकर खेत/गमले से दूर नष्ट करें।\n"
                "- मिट्टी की सेहत बढ़ाने के लिए कम्पोस्ट या ट्राइकोडर्मा (Trichoderma) का उपयोग करें।"
            )
        return (
            f"### Organic & Low-Chemical Options for {plant} ({disease})\n\n"
            "- Spray cold-pressed **neem oil** or potassium bicarbonate early in the morning or late afternoon.\n"
            "- Remove heavily infected lower leaves to lower spore load naturally.\n"
            "- Apply compost tea or *Trichoderma*-enriched organic matter around the root zone to boost vigor."
        )

    if _has_keyword(q, ("treat", "cure", "medicine", "fungicide", "spray", "chemical", "control", "उपचार", "दवा")):
        if is_hi:
            return (
                f"### {plant} ({disease}) का उपचार\n\n"
                f"{treatment_txt or '- संक्रमित पत्तियों की छंटाई करें और स्थानीय कृषि अधिकारी की सलाह से सुरक्षित फंगीसाइड या कॉपर स्प्रे का उपयोग करें।'}"
            )
        ans = treatment_txt or (
            "- Prune and safely dispose of severely affected leaves.\n"
            "- Apply a crop-appropriate bio-fungicide or copper/sulfur protectant per label directions.\n"
            "- Always consult a local agriculture officer before mixing chemical sprays."
        )
        return f"### Recommended Treatment & Management for {plant} ({disease})\n\n{ans}"

    if _has_keyword(q, ("water", "irrigat", "rain", "humid", "moisture", "पानी", "सिंचाई", "बारिश")):
        if is_hi:
            return (
                f"### {plant} के लिए सिंचाई सावधानियां\n\n"
                "- केवल **सुबह के समय जड़ों के पास** पानी दें ताकि शाम से पहले पत्तियां सूख जाएं।\n"
                "- पत्तियों के ऊपर से पानी छिड़कना (overhead watering) बंद करें।\n"
                "- जल निकासी सही रखें और मिट्टी पर मल्चिंग करें ताकि मिट्टी के छींटे पत्तों पर न पड़ें।"
            )
        return (
            f"### Watering & Moisture Precautions for {plant} ({disease})\n\n"
            "- Switch to **root-zone / drip irrigation** and avoid wetting foliage from overhead.\n"
            "- Water early in the morning so leaves dry quickly before nightfall.\n"
            "- Improve field/pot drainage and add organic mulch to stop soil-splash onto lower leaves."
        )

    if is_hi:
        stages = [
            (
                f"### {plant} ({disease}) — मुख्य सावधानियां\n\n"
                "- संक्रमित पत्तियों और गिरे हुए फलों को तुरंत हटाकर नष्ट करें (कम्पोस्ट न बनाएं)।\n"
                "- गीली पत्तियों को छूने या उनमें काम करने से बचें ताकि रोग दूसरे पौधों में न फैले।"
            ),
            (
                f"### सिंचाई और हवा का प्रवाह ({plant})\n\n"
                "- सुबह जड़ों में पानी दें; शाम को पत्तों पर सिंचाई बिल्कुल न करें।\n"
                "- घनी शाखाओं की हल्की छंटाई करें ताकि धूप और हवा अंदर तक पहुंचे।"
            ),
            (
                f"### स्वच्छता, औजार और फसल चक्र ({plant})\n\n"
                "- हर पौधे के बाद केंची और औजारों को 70% अल्कोहल या साफ घोल से धोएं।\n"
                "- अगली बुवाई में प्रमाणित रोग-मुक्त बीज चुनें और 2–3 साल का फसल चक्र अपनाएं।"
            ),
            (
                f"### नियमित निगरानी ({plant})\n\n"
                "- हर 5–7 दिन में निचली और नई पत्तियों की जांच करें।\n"
                "- रोग तेजी से फैलने पर नजदीकी कृषि विज्ञान केंद्र (KVK) से संपर्क करें।"
            ),
        ]
    else:
        stages = [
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

    return _pick_non_repeating(stages, prev_assistant_msgs)


def generate_advisory_node(state: PlantCareState) -> PlantCareState:
    ml = state["ml_result"]
    chunks = state.get("retrieved_chunks", [])
    question = state.get("question", "").strip()
    history = state.get("history", [])
    lang = state.get("lang", "en")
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
                lang=lang,
            )
        }

    model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()
    if not model or model == "gemini-3.8-flash":
        model = "gemini-2.5-flash"

    history_text = "\n".join(
        f"{str(m.get('role', 'user')).title()}: {str(m.get('text', ''))}"
        for m in history[-6:]
        if isinstance(m, dict)
    )
    lang_instruction = (
        "Respond clearly in simple Hindi (हिंदी देवनागरी) so farmers can easily understand."
        if lang == "hi"
        else "Respond clearly in simple English."
    )

    try:
        llm = ChatGoogleGenerativeAI(model=model, google_api_key=api_key, temperature=0.25)
        prompt = ChatPromptTemplate.from_messages([
            (
                "system",
                f"You are PlantCare AI, a friendly, human-like agricultural assistant. {lang_instruction} "
                "Understand casual human phrasing, typos, and Hinglish (such as 'or sumthing', 'process to care plant', 'paani kab dein'). "
                "Answer naturally using the retrieved knowledge below. Do not repeat earlier answers verbatim; "
                "if the user asks 'another' or 'more', provide new distinct precautions. "
                "Do not invent chemical dosages. Recommend consulting local agricultural experts for severe outbreaks.",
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
            "question": question or "Explain this condition and provide disease details, treatment, and precautions.",
            "context": context or "No relevant documents found in reference library.",
        })
        content = resp.content
        if isinstance(content, list):
            content = "\n".join(
                str(part.get("text", part)) if isinstance(part, dict) else str(part)
                for part in content
            )
        return {"advisory_answer": str(content)}
    except Exception:
        return {
            "advisory_answer": _format_offline_fallback(
                ml.get("plant", "Plant"),
                ml.get("disease", "Condition"),
                chunks,
                question,
                history=history,
                lang=lang,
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


def run_diagnosis_pipeline(raw_bytes: bytes, lang: str = "en") -> dict[str, Any]:
    global _GRAPH
    if _GRAPH is None:
        _GRAPH = build_graph()

    state = _GRAPH.invoke({"raw_bytes": raw_bytes, "lang": lang})
    ml = state["ml_result"]
    if not ml.get("accepted"):
        return ml

    severity = assess_severity(ml["disease"], ml["confidence"], lang=lang)
    checklist = get_7_day_checklist(ml["plant"], ml["disease"], severity["level"], lang=lang)

    return {
        "accepted": True,
        "status": "ok",
        "plant": ml["plant"],
        "disease": ml["disease"],
        "class_name": ml["class_name"],
        "confidence": ml["confidence"],
        "severity": severity,
        "checklist": checklist,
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
    history: list[dict[str, Any]] | None = None,
    lang: str = "en",
) -> dict[str, Any]:
    clean_plant = (plant or "General Crops").strip()
    clean_disease = (disease or "Crop Care").strip()
    state: PlantCareState = {
        "ml_result": {
            "plant": clean_plant,
            "disease": clean_disease,
            "class_name": class_name
            or (f"{clean_plant}___{clean_disease}".lower().replace(" ", "_") if clean_plant != "General Crops" else ""),
            "confidence": 1.0,
        },
        "question": question,
        "history": history or [],
        "lang": lang,
    }
    state.update(retrieve_qdrant_node(state))
    state.update(generate_advisory_node(state))
    return {
        "answer": state.get("advisory_answer", ""),
        "sources": state.get("sources", []),
    }
