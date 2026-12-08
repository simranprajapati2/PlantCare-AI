"""
PlantCare AI — Streamlit Web Application (Local + Streamlit Community Cloud Ready).
"""

import os
import re
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv
import streamlit as st
from PIL import Image

st.set_page_config(
    page_title="PlantCare AI — Smart Crop Health",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="expanded",
)

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")

# Bridge Streamlit Cloud Secrets into os.environ when deployed on share.streamlit.io
try:
    for k, v in st.secrets.items():
        if isinstance(v, (str, int, float, bool)) and not os.getenv(k):
            os.environ[k] = str(v)
except Exception:
    pass

from backend.auth import authenticate_user, register_user
from backend.ml.inference import SUPPORTED_CLASSES, format_label, get_supported_plants, load_model
from backend.rag.ingest import KB, ingest_knowledge
from backend.rag.workflow import answer_followup, get_vectorstore, run_diagnosis_pipeline


def inject_css():
    st.markdown(
        """
        <style>
        .stApp { background-color: #f3f7f4; color: #102619; }
        .hero-box {
            background: linear-gradient(135deg, #ffffff 0%, #e7f6ec 100%);
            border: 1px solid #d5e5da;
            border-radius: 18px;
            padding: 28px;
            margin-bottom: 20px;
        }
        .hero-badge {
            display: inline-block;
            background: #dcfce7;
            color: #15803d;
            font-weight: 700;
            font-size: 12px;
            padding: 4px 12px;
            border-radius: 999px;
            margin-bottom: 10px;
        }
        .card-box {
            background: #ffffff;
            border: 1px solid #d5e5da;
            border-radius: 16px;
            padding: 20px;
            margin-bottom: 14px;
        }
        .result-banner {
            background: linear-gradient(135deg, #f3faf5 0%, #e7f6ec 100%);
            border: 1px solid #bfe3ca;
            border-radius: 16px;
            padding: 18px;
            margin-bottom: 14px;
        }
        .crop-pill {
            display: inline-block;
            background: #eef6f0;
            border: 1px solid #d5e5da;
            color: #102619;
            padding: 3px 10px;
            border-radius: 999px;
            font-size: 12px;
            font-weight: 600;
            margin: 3px 4px 3px 0;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


@st.cache_resource
def init_services():
    load_model()
    return get_vectorstore()


def clean_markdown(text: str) -> str:
    lines = [ln for ln in str(text).splitlines() if not ln.strip().startswith("## Class:")]
    return "\n".join(lines).strip()


def init_session():
    if "user" not in st.session_state:
        st.session_state.user = None
    if "page" not in st.session_state:
        st.session_state.page = "Dashboard"
    if "history" not in st.session_state:
        st.session_state.history = []
    if "last_result" not in st.session_state:
        st.session_state.last_result = None
    if "chat" not in st.session_state:
        st.session_state.chat = []


def render_login():
    col_l, col_r = st.columns([1.1, 1], gap="large")
    with col_l:
        st.markdown(
            """
            <div class="hero-box" style="background: linear-gradient(155deg, #0d3820 0%, #15803d 100%); color: white; min-height: 430px;">
                <h2 style="color:white;">🌿 PlantCare AI</h2>
                <h1 style="color:white; margin-top: 24px;">Smart Crop Health &amp; Leaf Disease Advisory</h1>
                <p style="color:#dcfce7; font-size:16px; margin-top:12px;">
                    Identify leaf diseases in seconds across 19+ crops, receive safe treatment and prevention
                    guidelines, and keep track of every field inspection in one place.
                </p>
                <ul style="color:#ecfdf5; margin-top:20px;">
                    <li>Instant leaf disease screening across 60+ conditions</li>
                    <li>Practical care steps and crop precautions</li>
                    <li>Automatic rejection of non-leaf or unsupported photos</li>
                </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col_r:
        tab_in, tab_up = st.tabs(["Sign In", "Create Account"])
        with tab_in:
            st.subheader("Welcome back")
            st.caption("Sign in to access leaf diagnosis, crop guides, and scan history.")
            with st.form("login_form"):
                email = st.text_input("Email Address", placeholder="name@example.com")
                password = st.text_input("Password", type="password", placeholder="Enter password")
                submitted = st.form_submit_button("Sign In", type="primary", use_container_width=True)
                if submitted:
                    try:
                        user = authenticate_user(email, password)
                        st.session_state.user = user
                        st.session_state.page = "Dashboard"
                        st.rerun()
                    except ValueError as exc:
                        st.error(str(exc))

            if st.button("Continue with Demo Farmer Account", use_container_width=True):
                user = authenticate_user("farmer@plantcare.ai", "farmer123")
                st.session_state.user = user
                st.session_state.page = "Dashboard"
                st.rerun()

        with tab_up:
            st.subheader("Create your grower account")
            with st.form("register_form"):
                name = st.text_input("Full Name", placeholder="e.g. Simran Prajapati")
                reg_email = st.text_input("Email Address", placeholder="name@example.com")
                reg_pass = st.text_input("Password (min 6 characters)", type="password")
                reg_btn = st.form_submit_button("Create Account", type="primary", use_container_width=True)
                if reg_btn:
                    try:
                        user = register_user(name, reg_email, reg_pass)
                        st.session_state.user = user
                        st.session_state.page = "Dashboard"
                        st.rerun()
                    except ValueError as exc:
                        st.error(str(exc))


def render_dashboard():
    user = st.session_state.user
    st.markdown(
        f"""
        <div class="hero-box">
            <span class="hero-badge">HELLO, {user['name'].upper()} • READY TO CHECK YOUR CROPS</span>
            <h1 style="margin:6px 0;">Spot leaf diseases early. <span style="color:#15803d;">Protect every harvest.</span></h1>
            <p style="color:#4f6c5a; font-size:16px;">
                Take a quick photo of any plant leaf to see what is affecting your crop, get clear care and
                precaution steps, and keep a clean record of all your field checks.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    c1, c2 = st.columns([1, 1])
    with c1:
        if st.button("🔬 Check a Leaf Photo", type="primary", use_container_width=True):
            st.session_state.page = "Leaf Diagnosis"
            st.rerun()
    with c2:
        if st.button("📚 Browse Crop Guides", use_container_width=True):
            st.session_state.page = "Crop Encyclopedia"
            st.rerun()

    st.write("")
    kb_count = len([p for p in KB.glob("*") if p.is_file() and p.name.lower() not in {"readme.md", "disease_care_template.md"}]) if KB.exists() else 0
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Leaf Conditions", len(SUPPORTED_CLASSES))
    m2.metric("Crops Supported", len(get_supported_plants()))
    m3.metric("Care Reference Guides", kb_count)
    m4.metric("Your Past Checks", len(st.session_state.history))

    st.divider()
    f1, f2, f3 = st.columns(3)
    with f1:
        st.markdown('<div class="card-box"><h4>🌿 1. Check Leaf Health</h4><p style="color:#4f6c5a;">Upload a leaf photo to find the crop condition, warning signs, and easy precautions.</p></div>', unsafe_allow_html=True)
    with f2:
        st.markdown('<div class="card-box"><h4>📖 2. Crop Encyclopedia</h4><p style="color:#4f6c5a;">Search simple care guides for any plant or add your own reference guide files.</p></div>', unsafe_allow_html=True)
    with f3:
        st.markdown('<div class="card-box"><h4>📊 3. Scan History</h4><p style="color:#4f6c5a;">See all your previous leaf checks in one table and track field health over time.</p></div>', unsafe_allow_html=True)


def ask_specialist(pred: dict, q: str):
    prev_chat = list(st.session_state.chat)
    st.session_state.chat.append({"role": "user", "text": q})
    resp = answer_followup(
        plant=pred["plant"],
        disease=pred["disease"],
        question=q,
        class_name=pred.get("class_name", ""),
        history=prev_chat,
    )
    st.session_state.chat.append({"role": "assistant", "text": resp["answer"]})


def render_diagnose():
    col_l, col_r = st.columns([1, 1.25], gap="large")

    with col_l:
        st.subheader("Step 1 — Upload Leaf Photo")
        st.caption("Use a clear, bright close-up photo of one leaf for best accuracy.")
        uploaded = st.file_uploader("Choose a JPG, PNG, or WEBP photo", type=["jpg", "jpeg", "png", "webp"])
        if uploaded:
            img = Image.open(uploaded)
            st.image(img, caption="Selected leaf photo", use_container_width=True)
            b1, b2 = st.columns([2, 1])
            with b1:
                check_btn = st.button("✨ Check Leaf Health", type="primary", use_container_width=True)
            with b2:
                if st.button("Clear", use_container_width=True):
                    st.session_state.last_result = None
                    st.session_state.chat = []
                    st.rerun()

            if check_btn:
                with st.spinner("Checking your leaf photo and preparing care tips..."):
                    raw = uploaded.getvalue()
                    res = run_diagnosis_pipeline(raw)
                    st.session_state.last_result = res
                    st.session_state.chat = []
                    st.session_state.history.insert(0, {
                        "Date & Time": datetime.now().strftime("%Y-%m-%d %H:%M"),
                        "Photo File": uploaded.name,
                        "Status": "Matched" if res.get("accepted") else "Skipped",
                        "Crop": res.get("prediction", {}).get("plant", "Unsupported"),
                        "Condition": res.get("prediction", {}).get("disease", res.get("detected_object", "Not Recognized")),
                        "Confidence": f"{res.get('confidence', 0) * 100:.1f}%",
                    })
        else:
            st.info("Upload a leaf photo above to start.")

    with col_r:
        st.subheader("Step 2 — Health Report & Precautions")
        res = st.session_state.last_result
        if res is None:
            st.info("Your diagnosis report and care steps will appear here.")
        elif not res.get("accepted"):
            st.warning(f"**This photo does not match a supported crop leaf**\n\n{res.get('message', '')}")
        else:
            pred = res["prediction"]
            st.markdown(
                f"""
                <div class="result-banner">
                    <div style="font-size:12px; font-weight:800; color:#15803d;">CROP IDENTIFIED</div>
                    <h2 style="margin:2px 0;">{pred['plant']} — {pred['disease']}</h2>
                    <div style="font-weight:700; color:#166534;">Match Confidence: {pred['confidence'] * 100:.1f}%</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            if res.get("predictions"):
                st.write("**Other close matches**")
                for i, p in enumerate(res["predictions"], start=1):
                    st.write(f"{i}. {p['plant']} — {p['disease']} (**{p['confidence'] * 100:.1f}%**)")
                    st.progress(min(max(float(p["confidence"]), 0.0), 1.0))

            st.subheader("Simple Care, Treatment & Precautions")
            st.markdown(clean_markdown(res.get("advisory", {}).get("answer", "")))
            sources = res.get("advisory", {}).get("sources", [])
            if sources:
                st.caption(f"Guide used: {', '.join(dict.fromkeys(sources))}")

    res = st.session_state.last_result
    if res and res.get("accepted"):
        st.divider()
        st.subheader("Step 3 — Ask Crop Specialist")
        st.caption("Tap a quick question or type your own question about caring for this plant.")
        pred = res["prediction"]

        quick_qs = [
            "What precautions should I follow?",
            "Any organic or neem spray options?",
            "How should I water this crop?",
            "Give me another prevention tip",
        ]
        q_cols = st.columns(4)
        for idx, q_txt in enumerate(quick_qs):
            if q_cols[idx].button(q_txt, key=f"qq_{idx}", use_container_width=True):
                with st.spinner("Preparing answer..."):
                    ask_specialist(pred, q_txt)
                st.rerun()

        for msg in st.session_state.chat:
            with st.chat_message("user" if msg["role"] == "user" else "assistant"):
                st.markdown(clean_markdown(msg["text"]))

        custom_q = st.chat_input("Ask anything else, e.g. How to stop this from spreading?")
        if custom_q:
            with st.spinner("Preparing answer..."):
                ask_specialist(pred, custom_q)
            st.rerun()


def render_library():
    col_l, col_r = st.columns([1.15, 1], gap="large")

    with col_l:
        st.subheader("Search Care & Precautions")
        q_chips = ["Apple Black Rot", "Tomato Blight", "Soybean Rust", "Rice Blast"]
        c_cols = st.columns(4)
        selected_chip = None
        for idx, chip in enumerate(q_chips):
            if c_cols[idx].button(chip, key=f"lib_{idx}", use_container_width=True):
                selected_chip = chip

        query = st.text_input("Type any plant, symptom, or disease", value=selected_chip or "")
        if query.strip():
            try:
                vs = get_vectorstore()
                docs = vs.similarity_search(query.strip(), k=4)
                for d in docs:
                    src = d.metadata.get("source", "Care Guide")
                    cls = str(d.metadata.get("class_label", "")).replace("___", " — ")
                    with st.expander(f"📄 {src} • {cls}", expanded=True):
                        st.markdown(clean_markdown(d.page_content))
            except Exception as exc:
                st.error(f"Search unavailable: {exc}")

    with col_r:
        st.subheader("Upload New Crop Reference Guide")
        st.caption("Add .md, .txt, or .pdf crop guide files (test with files from sample_upload_guides/).")
        guide_file = st.file_uploader("Choose Guide File", type=["md", "txt", "pdf"])
        if guide_file and st.button("Upload & Add to Library", type="primary"):
            KB.mkdir(parents=True, exist_ok=True)
            dest = KB / Path(guide_file.name).name
            dest.write_bytes(guide_file.getvalue())
            with st.spinner("Updating care library..."):
                count = ingest_knowledge()
                get_vectorstore(force_refresh=True)
            st.success(f"Added '{guide_file.name}' ({count} guide sections ready to search).")

        if st.button("🔄 Refresh Care Library"):
            with st.spinner("Refreshing..."):
                count = ingest_knowledge()
                get_vectorstore(force_refresh=True)
            st.success(f"Library refreshed ({count} sections ready).")

    st.divider()
    grouped: dict[str, list[str]] = {}
    for cls in SUPPORTED_CLASSES:
        plant, disease = format_label(cls)
        grouped.setdefault(plant, []).append(disease)

    st.subheader(f"All Supported Crops & Conditions ({len(grouped)} Crops)")
    plant_filter = st.text_input("Filter crops or conditions", placeholder="e.g. Tomato, Rice, Soybean...")
    fq = plant_filter.strip().lower()
    filtered = [
        (p, ds) for p, ds in grouped.items()
        if not fq or fq in p.lower() or any(fq in d.lower() for d in ds)
    ]

    cols = st.columns(3)
    for idx, (plant, diseases) in enumerate(filtered):
        with cols[idx % 3]:
            pills = "".join(f'<span class="crop-pill">{d}</span>' for d in diseases)
            st.markdown(
                f'<div class="card-box"><h4>🌿 {plant} ({len(diseases)})</h4>{pills}</div>',
                unsafe_allow_html=True,
            )


def render_history():
    hist = st.session_state.history
    matched = sum(1 for x in hist if x["Status"] == "Matched")
    skipped = len(hist) - matched

    m1, m2, m3 = st.columns(3)
    m1.metric("Total Checks", len(hist))
    m2.metric("Matched Leaves", matched)
    m3.metric("Skipped / Unrecognized", skipped)

    st.divider()
    col_f, col_c = st.columns([3, 1])
    with col_f:
        f_txt = st.text_input("Filter history", placeholder="Search by crop, condition, or filename...")
    with col_c:
        st.write("")
        st.write("")
        if st.button("🗑️ Clear History", use_container_width=True):
            st.session_state.history = []
            st.rerun()

    if not hist:
        st.info("No checks recorded yet. Go to Leaf Diagnosis to check your first leaf photo!")
        return

    fq = f_txt.strip().lower()
    rows = [
        r for r in hist
        if not fq or fq in r["Crop"].lower() or fq in r["Condition"].lower() or fq in r["Photo File"].lower()
    ]
    st.dataframe(rows, use_container_width=True)


def main():
    inject_css()
    init_session()

    if not st.session_state.user:
        render_login()
        return

    try:
        init_services()
    except Exception:
        pass

    with st.sidebar:
        st.markdown("## 🌿 PlantCare AI")
        st.caption(f"Signed in as **{st.session_state.user['name']}**")
        st.divider()

        pages = ["Dashboard", "Leaf Diagnosis", "Crop Encyclopedia", "Scan History"]
        chosen = st.radio("Navigation", pages, index=pages.index(st.session_state.page))
        if chosen != st.session_state.page:
            st.session_state.page = chosen
            st.rerun()

        st.divider()
        if st.button("🚪 Logout", use_container_width=True):
            st.session_state.user = None
            st.session_state.last_result = None
            st.session_state.chat = []
            st.rerun()

    if st.session_state.page == "Dashboard":
        render_dashboard()
    elif st.session_state.page == "Leaf Diagnosis":
        render_diagnose()
    elif st.session_state.page == "Crop Encyclopedia":
        render_library()
    elif st.session_state.page == "Scan History":
        render_history()


if __name__ == "__main__":
    main()
