"""
PlantCare AI — Streamlit Web Application (Horizontal Topbar UI matching PlantCare AI React UX).
"""

import csv
import io
import os
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv
import streamlit as st
from PIL import Image

st.set_page_config(
    page_title="PlantCare AI — Smart Crop Health",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="collapsed",
)

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")

# Bridge Streamlit Cloud Secrets into os.environ when deployed on share.streamlit.io
try:
    for k, v in st.secrets.items():
        if isinstance(v, (str, int, float, bool)):
            os.environ[k] = str(v)
except Exception:
    pass

from backend.auth import authenticate_user, register_user
from backend.ml.inference import SUPPORTED_CLASSES, format_label, get_supported_plants, load_model
from backend.rag.ingest import KB, ingest_knowledge
from backend.rag.workflow import answer_followup, get_vectorstore, run_diagnosis_pipeline
from backend.report_pdf import generate_care_report_pdf


def inject_css():
    st.markdown(
        """
        <style>
        /* Hide Streamlit sidebar and extra chrome for a real web-app feel */
        [data-testid="stSidebar"], [data-testid="collapsedControl"] { display: none !important; }
        #MainMenu, footer { visibility: hidden; }
        .block-container {
            max-width: 1240px !important;
            padding-top: 1.2rem !important;
            padding-bottom: 2.5rem !important;
        }
        .stApp {
            background: radial-gradient(circle at top right, #e5f5ea 0%, #f3f7f4 48%);
            color: #102619;
        }

        /* Green primary buttons & clean secondary buttons */
        button[kind="primary"] {
            background: linear-gradient(135deg, #16a34a 0%, #15803d 100%) !important;
            color: #ffffff !important;
            border: none !important;
            border-radius: 11px !important;
            font-weight: 700 !important;
            box-shadow: 0 3px 10px rgba(21, 128, 61, 0.18) !important;
        }
        button[kind="primary"]:hover {
            background: linear-gradient(135deg, #15803d 0%, #166534 100%) !important;
        }
        button[kind="secondary"] {
            background: #ffffff !important;
            color: #102619 !important;
            border: 1px solid #d5e5da !important;
            border-radius: 11px !important;
            font-weight: 600 !important;
        }
        button[kind="secondary"]:hover {
            background: #eef6f0 !important;
            border-color: #86efac !important;
        }

        /* Clean Horizontal Navbar Strip */
        .topbar-wrap {
            background: rgba(255, 255, 255, 0.92);
            border: 1px solid #d5e5da;
            border-radius: 16px;
            padding: 12px 20px;
            margin-bottom: 20px;
            box-shadow: 0 2px 10px rgba(16, 38, 25, 0.04);
        }
        .brand-logo {
            display: flex;
            align-items: center;
            gap: 10px;
            font-size: 20px;
            font-weight: 800;
            color: #102619;
            padding-top: 4px;
        }
        .brand-logo span { color: #15803d; }
        .brand-icon {
            background: #dcfce7;
            color: #15803d;
            padding: 6px 9px;
            border-radius: 10px;
            font-size: 18px;
        }
        .user-pill {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            background: #eef6f0;
            border: 1px solid #d5e5da;
            color: #102619;
            padding: 7px 14px;
            border-radius: 999px;
            font-size: 13px;
            font-weight: 700;
            width: 100%;
            margin-top: 2px;
        }

        /* Cards & Hero */
        .hero-box {
            background: linear-gradient(135deg, #ffffff 0%, #e7f6ec 100%);
            border: 1px solid #d5e5da;
            border-radius: 20px;
            padding: 30px;
            margin-bottom: 20px;
            box-shadow: 0 2px 10px rgba(16, 38, 25, 0.04);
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
            border-radius: 18px;
            padding: 20px;
            margin-bottom: 14px;
            box-shadow: 0 2px 10px rgba(16, 38, 25, 0.04);
        }
        .step-tag {
            font-size: 11px;
            font-weight: 800;
            color: #15803d;
            letter-spacing: 0.06em;
            margin-bottom: 2px;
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
            padding: 4px 10px;
            border-radius: 999px;
            font-size: 12px;
            font-weight: 600;
            margin: 3px 4px 3px 0;
        }
        .app-footer {
            margin-top: 28px;
            padding-top: 14px;
            border-top: 1px solid #d5e5da;
            display: flex;
            justify-content: space-between;
            color: #4f6c5a;
            font-size: 13px;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


@st.cache_resource(show_spinner=False)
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
        st.session_state.page = "Leaf Diagnosis"
    if "history" not in st.session_state:
        st.session_state.history = []
    if "last_result" not in st.session_state:
        st.session_state.last_result = None
    if "last_image_bytes" not in st.session_state:
        st.session_state.last_image_bytes = None
    if "chat" not in st.session_state:
        st.session_state.chat = []


def render_topbar():
    user = st.session_state.user
    st.markdown('<div class="topbar-wrap">', unsafe_allow_html=True)
    cols = st.columns([2.2, 1.3, 1.4, 1.7, 1.3, 1.3, 1.1], gap="small")

    with cols[0]:
        st.markdown(
            '<div class="brand-logo"><span class="brand-icon">🌿</span> PlantCare <span>AI</span></div>',
            unsafe_allow_html=True,
        )

    nav_items = [
        ("🏠 Dashboard", "Dashboard"),
        ("✨ Leaf Diagnosis", "Leaf Diagnosis"),
        ("📚 Crop Encyclopedia", "Crop Encyclopedia"),
        ("📊 Scan History", "Scan History"),
    ]
    for i, (label, page_key) in enumerate(nav_items, start=1):
        with cols[i]:
            btn_type = "primary" if st.session_state.page == page_key else "secondary"
            if st.button(label, key=f"nav_{page_key}", type=btn_type, use_container_width=True):
                st.session_state.page = page_key
                st.rerun()

    with cols[5]:
        st.markdown(f'<div class="user-pill">👤 {user["name"]}</div>', unsafe_allow_html=True)

    with cols[6]:
        if st.button("🚪 Logout", key="top_logout", type="secondary", use_container_width=True):
            st.session_state.user = None
            st.session_state.last_result = None
            st.session_state.chat = []
            st.rerun()

    st.markdown("</div>", unsafe_allow_html=True)


def render_login():
    col_l, col_r = st.columns([1.08, 1], gap="large")
    with col_l:
        st.markdown(
            """
            <div class="hero-box" style="background: linear-gradient(155deg, #0d3820 0%, #15803d 100%); color: white; min-height: 440px;">
                <h2 style="color:white; margin:0;">🌿 PlantCare AI</h2>
                <h1 style="color:white; margin-top: 26px; font-size: 2.1rem; line-height: 1.2;">
                    Smart Crop Health &amp; Leaf Disease Advisory
                </h1>
                <p style="color:#dcfce7; font-size:15.5px; margin-top:14px;">
                    Identify leaf diseases in seconds across 19+ crops, receive safe treatment and prevention
                    guidelines, and keep track of every field inspection in one place.
                </p>
                <div style="color:#ecfdf5; margin-top:24px; line-height:2;">
                    ✅ Instant leaf disease screening across 60+ conditions<br/>
                    🌱 Practical care steps and crop precautions<br/>
                    🛡️ Automatic filtering of non-leaf or unsupported photos
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col_r:
        with st.container(border=True):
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
                            st.session_state.page = "Leaf Diagnosis"
                            st.rerun()
                        except ValueError as exc:
                            st.error(str(exc))

                if st.button("Continue with Demo Farmer Account", type="secondary", use_container_width=True):
                    user = authenticate_user("farmer@plantcare.ai", "farmer123")
                    st.session_state.user = user
                    st.session_state.page = "Leaf Diagnosis"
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
                            st.session_state.page = "Leaf Diagnosis"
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
            <p style="color:#4f6c5a; font-size:16px; max-width:720px;">
                Take a quick photo of any plant leaf to see what is affecting your crop, get clear care and
                precaution steps, and keep a clean record of all your field checks.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    c1, c2, _ = st.columns([1.2, 1.2, 2])
    with c1:
        if st.button("✨ Check a Leaf Photo", type="primary", use_container_width=True):
            st.session_state.page = "Leaf Diagnosis"
            st.rerun()
    with c2:
        if st.button("📚 Browse Crop Guides", type="secondary", use_container_width=True):
            st.session_state.page = "Crop Encyclopedia"
            st.rerun()

    st.write("")
    kb_count = len([p for p in KB.glob("*") if p.is_file() and p.name.lower() not in {"readme.md", "disease_care_template.md"}]) if KB.exists() else 0
    m1, m2, m3, m4 = st.columns(4)
    with m1:
        with st.container(border=True):
            st.metric("Leaf Conditions", len(SUPPORTED_CLASSES))
    with m2:
        with st.container(border=True):
            st.metric("Crops Supported", len(get_supported_plants()))
    with m3:
        with st.container(border=True):
            st.metric("Care Reference Guides", kb_count)
    with m4:
        with st.container(border=True):
            st.metric("Your Past Checks", len(st.session_state.history))

    st.write("")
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
        with st.container(border=True):
            st.markdown('<div class="step-tag">STEP 01</div>', unsafe_allow_html=True)
            st.subheader("Upload Leaf Photo")
            st.caption("Use a clear, bright close-up photo of one leaf for best accuracy.")
            uploaded = st.file_uploader("Choose a JPG, PNG, or WEBP photo", type=["jpg", "jpeg", "png", "webp"])
            if uploaded:
                img = Image.open(uploaded)
                st.image(img, caption="Selected leaf photo", use_container_width=True)
                b1, b2 = st.columns([2, 1])
                with b1:
                    check_btn = st.button("✨ Check Leaf Health", type="primary", use_container_width=True)
                with b2:
                    if st.button("Clear", type="secondary", use_container_width=True):
                        st.session_state.last_result = None
                        st.session_state.chat = []
                        st.rerun()

                if check_btn:
                    with st.spinner("Checking your leaf photo and preparing care tips..."):
                        init_services()
                        raw = uploaded.getvalue()
                        res = run_diagnosis_pipeline(raw)
                        st.session_state.last_result = res
                        st.session_state.last_image_bytes = raw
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
                st.info("Drop or pick a leaf photo above to start inspection.")
            st.caption("🛡️ Non-leaf images and unsupported plants are automatically skipped.")

    with col_r:
        with st.container(border=True):
            st.markdown('<div class="step-tag">STEP 02</div>', unsafe_allow_html=True)
            st.subheader("Health Report & Precautions")
            st.caption("Crop identification, condition details, and recommended precautions.")
            res = st.session_state.last_result
            if res is None:
                st.info("Upload a leaf picture on the left and click Check Leaf Health to view your report.")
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

                st.write("---")
                st.write("**Simple Care, Treatment & Precautions**")
                advisory_txt = res.get("advisory", {}).get("answer", "")
                st.markdown(clean_markdown(advisory_txt))
                sources = res.get("advisory", {}).get("sources", [])
                if sources:
                    st.caption(f"Reference guide used: {', '.join(dict.fromkeys(sources))}")

                pdf_bytes = generate_care_report_pdf(
                    plant=pred["plant"],
                    disease=pred["disease"],
                    confidence=float(pred["confidence"]),
                    advisory_text=advisory_txt,
                    user_name=st.session_state.user.get("name", "Grower"),
                    leaf_image_bytes=st.session_state.get("last_image_bytes"),
                    sources=sources,
                )
                pdf_filename = f"plantcare_{pred['plant']}_{pred['disease']}".lower().replace(" ", "_") + ".pdf"
                st.download_button(
                    label="📄 Download PDF Care Report",
                    data=pdf_bytes,
                    file_name=pdf_filename,
                    mime="application/pdf",
                    type="primary",
                    use_container_width=True,
                )

    res = st.session_state.last_result
    if res and res.get("accepted"):
        st.write("")
        with st.container(border=True):
            st.markdown('<div class="step-tag">STEP 03</div>', unsafe_allow_html=True)
            st.subheader("Ask Crop Specialist")
            st.caption("Tap a quick question below or type your own question about caring for this plant.")
            pred = res["prediction"]

            quick_qs = [
                "What precautions should I follow?",
                "Any organic or neem spray options?",
                "How should I water this crop?",
                "Give me another prevention tip",
            ]
            q_cols = st.columns(4)
            for idx, q_txt in enumerate(quick_qs):
                if q_cols[idx].button(q_txt, key=f"qq_{idx}", type="secondary", use_container_width=True):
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
        with st.container(border=True):
            st.markdown('<div class="step-tag">FIND ADVICE</div>', unsafe_allow_html=True)
            st.subheader("Search Care & Precautions")
            q_chips = ["Apple Black Rot", "Tomato Blight", "Soybean Rust", "Rice Blast"]
            c_cols = st.columns(4)
            selected_chip = None
            for idx, chip in enumerate(q_chips):
                if c_cols[idx].button(chip, key=f"lib_{idx}", type="secondary", use_container_width=True):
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
        with st.container(border=True):
            st.markdown('<div class="step-tag">ADD GUIDES</div>', unsafe_allow_html=True)
            st.subheader("Upload New Crop Reference Guide")
            st.caption("Add .md, .txt, or .pdf crop guide files (try files from sample_upload_guides/).")
            guide_file = st.file_uploader("Choose Guide File", type=["md", "txt", "pdf"])
            if guide_file and st.button("Upload & Add to Library", type="primary"):
                KB.mkdir(parents=True, exist_ok=True)
                dest = KB / Path(guide_file.name).name
                dest.write_bytes(guide_file.getvalue())
                with st.spinner("Updating care library..."):
                    count = ingest_knowledge()
                    get_vectorstore(force_refresh=True)
                    init_services.clear()
                st.success(f"Added '{guide_file.name}' ({count} guide sections ready to search).")

            if st.button("🔄 Refresh Care Library", type="secondary"):
                with st.spinner("Refreshing..."):
                    count = ingest_knowledge()
                    get_vectorstore(force_refresh=True)
                    init_services.clear()
                st.success(f"Library refreshed ({count} sections ready).")

    st.write("")
    grouped: dict[str, list[str]] = {}
    for cls in SUPPORTED_CLASSES:
        plant, disease = format_label(cls)
        grouped.setdefault(plant, []).append(disease)

    with st.container(border=True):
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
    with m1:
        with st.container(border=True):
            st.metric("Total Checks", len(hist))
    with m2:
        with st.container(border=True):
            st.metric("Matched Leaves", matched)
    with m3:
        with st.container(border=True):
            st.metric("Skipped / Unrecognized", skipped)

    st.write("")
    with st.container(border=True):
        col_f, col_csv, col_c = st.columns([2.6, 1.1, 1])
        with col_f:
            f_txt = st.text_input("Filter history", placeholder="Search by crop, condition, or filename...")
        with col_csv:
            st.write("")
            st.write("")
            if hist:
                buf = io.StringIO()
                writer = csv.DictWriter(buf, fieldnames=list(hist[0].keys()))
                writer.writeheader()
                writer.writerows(hist)
                st.download_button(
                    "📥 Export CSV",
                    data=buf.getvalue().encode("utf-8"),
                    file_name="plantcare_scan_history.csv",
                    mime="text/csv",
                    type="primary",
                    use_container_width=True,
                )
        with col_c:
            st.write("")
            st.write("")
            if st.button("🗑️ Clear History", type="secondary", use_container_width=True):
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

    render_topbar()

    if st.session_state.page == "Dashboard":
        render_dashboard()
    elif st.session_state.page == "Leaf Diagnosis":
        render_diagnose()
    elif st.session_state.page == "Crop Encyclopedia":
        render_library()
    elif st.session_state.page == "Scan History":
        render_history()

    st.markdown(
        '<div class="app-footer"><span>© 2026 PlantCare AI • Smart Crop Health &amp; Disease Advisory</span>'
        '<span>Verify severe crop outbreaks with local agricultural experts</span></div>',
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
