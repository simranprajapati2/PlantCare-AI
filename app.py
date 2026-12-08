"""
PlantCare AI — Streamlit Web Application (Horizontal Topbar UI + All 5 Smart Features).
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

try:
    for k, v in st.secrets.items():
        if isinstance(v, (str, int, float, bool)):
            os.environ[k] = str(v)
except Exception:
    pass

from backend.auth import authenticate_user, register_user
from backend.care_features import fetch_weather_risk
from backend.ml.inference import SUPPORTED_CLASSES, format_label, get_supported_plants, load_model
from backend.rag.ingest import KB, ingest_knowledge
from backend.rag.workflow import answer_followup, get_vectorstore, run_diagnosis_pipeline
from backend.report_pdf import generate_care_report_pdf

UI_TEXT = {
    "en": {
        "nav_dash": "🏠 Dashboard",
        "nav_diag": "✨ Leaf Diagnosis",
        "nav_lib": "📚 Crop Library",
        "nav_hist": "📊 Scan History",
        "logout": "🚪 Logout",
        "hero_title": "Spot leaf diseases early.",
        "hero_em": "Protect every harvest.",
        "hero_sub": "Check any leaf photo for diseases, get live weather risk alerts, follow a 7-day care checklist, and download PDF care reports.",
        "btn_check_leaf": "✨ Check a Leaf Photo",
        "btn_browse": "📚 Browse Crop Guides",
        "wx_title": "🌦️ Live Weather Disease-Risk Alert",
        "wx_sub": "Check local humidity & temperature to prevent fungal disease spread.",
        "wx_btn": "Check Risk",
        "step1_title": "Upload or Capture Leaf Photo",
        "step1_sub": "Use a clear, bright close-up photo of one leaf for best accuracy.",
        "tab_upload": "📁 Upload Photo",
        "tab_camera": "📸 Take Photo (Camera)",
        "analyze_btn": "✨ Check Leaf Health",
        "clear_btn": "Clear",
        "step2_title": "Health Report & Precautions",
        "step2_sub": "Crop identification, risk level, and recommended precautions.",
        "checklist_title": "🌿 7-Day Care & Spray Reminder Checklist",
        "specialist_title": "💬 Ask Crop Specialist",
        "specialist_sub": "Tap a quick question or ask anything about caring for this crop.",
        "quick_qs": [
            "What precautions should I follow?",
            "Any organic or neem spray options?",
            "How should I water this crop?",
            "Give me another prevention tip",
        ],
        "pdf_btn": "📄 Download PDF Care Report",
        "csv_btn": "📥 Export CSV",
    },
    "hi": {
        "nav_dash": "🏠 डैशबोर्ड",
        "nav_diag": "✨ पत्ती जांच",
        "nav_lib": "📚 फसल गाइड",
        "nav_hist": "📊 जांच इतिहास",
        "logout": "🚪 लॉगआउट",
        "hero_title": "पत्ती के रोग को जल्दी पहचानें।",
        "hero_em": "अपनी फसल को सुरक्षित रखें।",
        "hero_sub": "किसी भी पत्ती की फोटो से रोग की जांच करें, मौसम का जोखिम देखें, 7-दिन की देखभाल चेकलिस्ट पाएं और PDF रिपोर्ट डाउनलोड करें।",
        "btn_check_leaf": "✨ पत्ती की जांच करें",
        "btn_browse": "📚 फसल गाइड देखें",
        "wx_title": "🌦️ लाइव मौसम रोग-जोखिम अलर्ट",
        "wx_sub": "अपने शहर की नमी और तापमान के अनुसार फंगल रोग का खतरा जांचें।",
        "wx_btn": "जोखिम जांचें",
        "step1_title": "पत्ती की फोटो अपलोड करें या खींचें",
        "step1_sub": "सही जांच के लिए रोशनी में एक पत्ती की साफ फोटो लें।",
        "tab_upload": "📁 फोटो अपलोड",
        "tab_camera": "📸 कैमरे से फोटो लें",
        "analyze_btn": "✨ पत्ती की जांच करें",
        "clear_btn": "साफ करें",
        "step2_title": "स्वास्थ्य रिपोर्ट और सावधानियां",
        "step2_sub": "फसल की पहचान, जोखिम स्तर और देखभाल के उपाय।",
        "checklist_title": "🌿 7-दिन की देखभाल और स्प्रे रिमाइंडर चेकलिस्ट",
        "specialist_title": "💬 फसल विशेषज्ञ से पूछें",
        "specialist_sub": "नीचे दिए सवाल पर क्लिक करें या अपना सवाल लिखें।",
        "quick_qs": [
            "मुझे क्या सावधानियां रखनी चाहिए?",
            "क्या कोई जैविक या नीम का उपाय है?",
            "इस फसल को पानी कैसे देना चाहिए?",
            "एक और बचाव का उपाय बताएं",
        ],
        "pdf_btn": "📄 PDF देखभाल रिपोर्ट डाउनलोड करें",
        "csv_btn": "📥 CSV डाउनलोड करें",
    },
}


def t(key: str):
    return UI_TEXT[st.session_state.get("lang", "en")][key]


def inject_css():
    st.markdown(
        """
        <style>
        [data-testid="stSidebar"], [data-testid="collapsedControl"] { display: none !important; }
        #MainMenu, footer { visibility: hidden; }
        .block-container { max-width: 1240px !important; padding-top: 1.1rem !important; padding-bottom: 2.5rem !important; }
        .stApp { background: radial-gradient(circle at top right, #e5f5ea 0%, #f3f7f4 48%); color: #102619; }

        button[kind="primary"] {
            background: linear-gradient(135deg, #16a34a 0%, #15803d 100%) !important;
            color: #ffffff !important; border: none !important; border-radius: 11px !important;
            font-weight: 700 !important; box-shadow: 0 3px 10px rgba(21, 128, 61, 0.18) !important;
        }
        button[kind="primary"]:hover { background: linear-gradient(135deg, #15803d 0%, #166534 100%) !important; }
        button[kind="secondary"] {
            background: #ffffff !important; color: #102619 !important;
            border: 1px solid #d5e5da !important; border-radius: 11px !important; font-weight: 600 !important;
        }
        button[kind="secondary"]:hover { background: #eef6f0 !important; border-color: #86efac !important; }

        .topbar-wrap {
            background: rgba(255, 255, 255, 0.94); border: 1px solid #d5e5da;
            border-radius: 16px; padding: 10px 18px; margin-bottom: 18px;
            box-shadow: 0 2px 10px rgba(16, 38, 25, 0.04);
        }
        .brand-logo { display: flex; align-items: center; gap: 8px; font-size: 19px; font-weight: 800; color: #102619; padding-top: 4px; }
        .brand-logo span { color: #15803d; }
        .brand-icon { background: #dcfce7; color: #15803d; padding: 5px 8px; border-radius: 9px; font-size: 17px; }
        .user-pill {
            display: inline-flex; align-items: center; justify-content: center;
            background: #eef6f0; border: 1px solid #d5e5da; color: #102619;
            padding: 6px 10px; border-radius: 999px; font-size: 12.5px; font-weight: 700; width: 100%; margin-top: 3px;
        }
        .hero-box {
            background: linear-gradient(135deg, #ffffff 0%, #e7f6ec 100%);
            border: 1px solid #d5e5da; border-radius: 20px; padding: 28px; margin-bottom: 18px;
        }
        .hero-badge {
            display: inline-block; background: #dcfce7; color: #15803d;
            font-weight: 700; font-size: 12px; padding: 4px 12px; border-radius: 999px; margin-bottom: 10px;
        }
        .card-box {
            background: #ffffff; border: 1px solid #d5e5da; border-radius: 16px; padding: 18px; margin-bottom: 12px;
        }
        .step-tag { font-size: 11px; font-weight: 800; color: #15803d; letter-spacing: 0.06em; margin-bottom: 2px; }
        .result-banner {
            background: linear-gradient(135deg, #f3faf5 0%, #e7f6ec 100%);
            border: 1px solid #bfe3ca; border-radius: 16px; padding: 18px; margin-bottom: 14px;
        }
        .sev-pill { display: inline-block; padding: 4px 12px; border-radius: 999px; font-size: 12px; font-weight: 800; margin-top: 6px; }
        .sev-green { background: #dcfce7; color: #166534; }
        .sev-amber { background: #fef3c7; color: #92400e; }
        .sev-red { background: #fee2e2; color: #991b1b; }
        .crop-pill {
            display: inline-block; background: #eef6f0; border: 1px solid #d5e5da; color: #102619;
            padding: 4px 10px; border-radius: 999px; font-size: 12px; font-weight: 600; margin: 3px 4px 3px 0;
        }
        .app-footer {
            margin-top: 26px; padding-top: 14px; border-top: 1px solid #d5e5da;
            display: flex; justify-content: space-between; color: #4f6c5a; font-size: 13px;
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
    defaults = {
        "user": None,
        "page": "Leaf Diagnosis",
        "lang": "en",
        "history": [],
        "last_result": None,
        "last_image_bytes": None,
        "chat": [],
        "checklist_done": {},
        "weather_city": "Pune",
        "weather_data": None,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


def render_topbar():
    user = st.session_state.user
    st.markdown('<div class="topbar-wrap">', unsafe_allow_html=True)
    cols = st.columns([2.0, 1.25, 1.35, 1.35, 1.25, 0.95, 1.1, 1.0], gap="small")

    with cols[0]:
        st.markdown('<div class="brand-logo"><span class="brand-icon">🌿</span> PlantCare <span>AI</span></div>', unsafe_allow_html=True)

    nav_items = [
        (t("nav_dash"), "Dashboard"),
        (t("nav_diag"), "Leaf Diagnosis"),
        (t("nav_lib"), "Crop Encyclopedia"),
        (t("nav_hist"), "Scan History"),
    ]
    for i, (label, page_key) in enumerate(nav_items, start=1):
        with cols[i]:
            btn_type = "primary" if st.session_state.page == page_key else "secondary"
            if st.button(label, key=f"nav_{page_key}", type=btn_type, use_container_width=True):
                st.session_state.page = page_key
                st.rerun()

    with cols[5]:
        next_lang_label = "🌐 हिंदी" if st.session_state.lang == "en" else "🌐 EN"
        if st.button(next_lang_label, key="lang_toggle", type="secondary", use_container_width=True):
            st.session_state.lang = "hi" if st.session_state.lang == "en" else "en"
            st.rerun()

    with cols[6]:
        st.markdown(f'<div class="user-pill">👤 {user["name"]}</div>', unsafe_allow_html=True)

    with cols[7]:
        if st.button(t("logout"), key="top_logout", type="secondary", use_container_width=True):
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
                <h1 style="color:white; margin-top: 24px; font-size: 2.1rem; line-height: 1.2;">
                    Smart Crop Health &amp; Leaf Disease Advisory
                </h1>
                <p style="color:#dcfce7; font-size:15.5px; margin-top:14px;">
                    Check leaves via upload or live camera, track weather disease risk, follow a 7-day
                    care reminder checklist, and switch anytime between English and हिंदी.
                </p>
                <div style="color:#ecfdf5; margin-top:22px; line-height:2;">
                    ✅ Instant leaf disease check across 60+ conditions<br/>
                    🌦️ Live humidity &amp; fungal risk alerts<br/>
                    🌿 7-Day care checklist &amp; downloadable PDF reports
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
                st.caption("Sign in to access leaf diagnosis, weather alerts, and scan history.")
                with st.form("login_form"):
                    email = st.text_input("Email Address", placeholder="name@example.com")
                    password = st.text_input("Password", type="password", placeholder="Enter password")
                    if st.form_submit_button("Sign In", type="primary", use_container_width=True):
                        try:
                            st.session_state.user = authenticate_user(email, password)
                            st.session_state.page = "Leaf Diagnosis"
                            st.rerun()
                        except ValueError as exc:
                            st.error(str(exc))

                if st.button("Continue with Demo Farmer Account", type="secondary", use_container_width=True):
                    st.session_state.user = authenticate_user("farmer@plantcare.ai", "farmer123")
                    st.session_state.page = "Leaf Diagnosis"
                    st.rerun()

            with tab_up:
                st.subheader("Create your grower account")
                with st.form("register_form"):
                    name = st.text_input("Full Name", placeholder="e.g. Simran Prajapati")
                    reg_email = st.text_input("Email Address", placeholder="name@example.com")
                    reg_pass = st.text_input("Password (min 6 characters)", type="password")
                    if st.form_submit_button("Create Account", type="primary", use_container_width=True):
                        try:
                            st.session_state.user = register_user(name, reg_email, reg_pass)
                            st.session_state.page = "Leaf Diagnosis"
                            st.rerun()
                        except ValueError as exc:
                            st.error(str(exc))


def render_weather_widget():
    with st.container(border=True):
        st.subheader(t("wx_title"))
        st.caption(t("wx_sub"))
        c1, c2 = st.columns([3, 1])
        with c1:
            city = st.text_input("City / District", value=st.session_state.weather_city, label_visibility="collapsed", placeholder="Enter city (e.g. Pune, Indore, Delhi)")
        with c2:
            if st.button(t("wx_btn"), key="wx_check_btn", type="primary", use_container_width=True):
                st.session_state.weather_city = city
                try:
                    st.session_state.weather_data = fetch_weather_risk(city, lang=st.session_state.lang)
                except Exception as exc:
                    st.error(str(exc))

        wx = st.session_state.weather_data
        if wx:
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Location", wx["location"].split(",")[0])
            m2.metric("Temp", f"{wx['temperature_c']}°C")
            m3.metric("Humidity", f"{wx['humidity']}%")
            m4.metric("Risk", wx["risk_level"])
            if wx["risk_level"] == "High":
                st.warning(wx["alert"])
            elif wx["risk_level"] == "Medium":
                st.info(wx["alert"])
            else:
                st.success(wx["alert"])


def render_dashboard():
    user = st.session_state.user
    st.markdown(
        f"""
        <div class="hero-box">
            <span class="hero-badge">HELLO, {user['name'].upper()}</span>
            <h1 style="margin:6px 0;">{t("hero_title")} <span style="color:#15803d;">{t("hero_em")}</span></h1>
            <p style="color:#4f6c5a; font-size:16px; max-width:740px;">{t("hero_sub")}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    c1, c2, _ = st.columns([1.2, 1.2, 2])
    with c1:
        if st.button(t("btn_check_leaf"), type="primary", use_container_width=True):
            st.session_state.page = "Leaf Diagnosis"
            st.rerun()
    with c2:
        if st.button(t("btn_browse"), type="secondary", use_container_width=True):
            st.session_state.page = "Crop Encyclopedia"
            st.rerun()

    st.write("")
    kb_count = len([p for p in KB.glob("*") if p.is_file() and p.name.lower() not in {"readme.md", "disease_care_template.md"}]) if KB.exists() else 0
    m1, m2, m3, m4 = st.columns(4)
    for col, lbl, val in [
        (m1, "Leaf Conditions", len(SUPPORTED_CLASSES)),
        (m2, "Crops Supported", len(get_supported_plants())),
        (m3, "Care Guides", kb_count),
        (m4, "Saved Checks", len(st.session_state.history)),
    ]:
        with col:
            with st.container(border=True):
                st.metric(lbl, val)

    st.write("")
    render_weather_widget()


def ask_specialist(pred: dict, q: str):
    prev_chat = list(st.session_state.chat)
    st.session_state.chat.append({"role": "user", "text": q})
    resp = answer_followup(
        plant=pred["plant"],
        disease=pred["disease"],
        question=q,
        class_name=pred.get("class_name", ""),
        history=prev_chat,
        lang=st.session_state.lang,
    )
    st.session_state.chat.append({"role": "assistant", "text": resp["answer"]})


def render_diagnose():
    col_l, col_r = st.columns([1, 1.25], gap="large")

    with col_l:
        with st.container(border=True):
            st.markdown('<div class="step-tag">STEP 01</div>', unsafe_allow_html=True)
            st.subheader(t("step1_title"))
            st.caption(t("step1_sub"))

            tab_u, tab_c = st.tabs([t("tab_upload"), t("tab_camera")])
            raw_bytes = None
            photo_name = "leaf_photo.jpg"

            with tab_u:
                uploaded = st.file_uploader("JPG, PNG, or WEBP", type=["jpg", "jpeg", "png", "webp"])
                if uploaded:
                    raw_bytes = uploaded.getvalue()
                    photo_name = uploaded.name

            with tab_c:
                cam_photo = st.camera_input("Snap a leaf photo")
                if cam_photo:
                    raw_bytes = cam_photo.getvalue()
                    photo_name = f"camera_{datetime.now().strftime('%H%M%S')}.jpg"

            if raw_bytes:
                img = Image.open(io.BytesIO(raw_bytes))
                st.image(img, caption=photo_name, use_container_width=True)
                b1, b2 = st.columns([2, 1])
                with b1:
                    check_btn = st.button(t("analyze_btn"), type="primary", use_container_width=True)
                with b2:
                    if st.button(t("clear_btn"), type="secondary", use_container_width=True):
                        st.session_state.last_result = None
                        st.session_state.last_image_bytes = None
                        st.session_state.chat = []
                        st.rerun()

                if check_btn:
                    with st.spinner("Checking leaf photo..."):
                        init_services()
                        res = run_diagnosis_pipeline(raw_bytes, lang=st.session_state.lang)
                        st.session_state.last_result = res
                        st.session_state.last_image_bytes = raw_bytes
                        st.session_state.chat = []
                        st.session_state.checklist_done = {}
                        st.session_state.history.insert(0, {
                            "Date & Time": datetime.now().strftime("%Y-%m-%d %H:%M"),
                            "Photo File": photo_name,
                            "Status": "Matched" if res.get("accepted") else "Skipped",
                            "Crop": res.get("prediction", {}).get("plant", "Unsupported"),
                            "Condition": res.get("prediction", {}).get("disease", res.get("detected_object", "Not Recognized")),
                            "Confidence": f"{res.get('confidence', 0) * 100:.1f}%",
                        })
            else:
                st.info("Upload a photo or use the camera tab above.")

        render_weather_widget()

    with col_r:
        with st.container(border=True):
            st.markdown('<div class="step-tag">STEP 02</div>', unsafe_allow_html=True)
            st.subheader(t("step2_title"))
            st.caption(t("step2_sub"))
            res = st.session_state.last_result
            if res is None:
                st.info("Upload or snap a leaf photo on the left and click Check Leaf Health.")
            elif not res.get("accepted"):
                st.warning(f"**This photo does not match a supported crop leaf**\n\n{res.get('message', '')}")
            else:
                pred = res["prediction"]
                sev = res.get("severity", {"label": "Medium Risk", "color": "amber", "summary": ""})
                sev_cls = f"sev-{sev.get('color', 'amber')}"
                st.markdown(
                    f"""
                    <div class="result-banner">
                        <div style="font-size:12px; font-weight:800; color:#15803d;">CROP IDENTIFIED</div>
                        <h2 style="margin:2px 0;">{pred['plant']} — {pred['disease']}</h2>
                        <div style="font-weight:700; color:#166534;">Match Confidence: {pred['confidence'] * 100:.1f}%</div>
                        <span class="sev-pill {sev_cls}">Severity: {sev['label']}</span>
                        <div style="font-size:13px; color:#4f6c5a; margin-top:6px;">{sev.get('summary', '')}</div>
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
                    label=t("pdf_btn"),
                    data=pdf_bytes,
                    file_name=pdf_filename,
                    mime="application/pdf",
                    type="primary",
                    use_container_width=True,
                )

    res = st.session_state.last_result
    if res and res.get("accepted"):
        st.write("")
        c_chk, c_chat = st.columns([1, 1.35], gap="large")

        with c_chk:
            with st.container(border=True):
                st.markdown('<div class="step-tag">PLANNER</div>', unsafe_allow_html=True)
                st.subheader(t("checklist_title"))
                checklist = res.get("checklist", [])
                done_count = 0
                for item in checklist:
                    key = f"chk_{item['id']}"
                    checked = st.checkbox(f"**{item['day']}:** {item['task']}", value=st.session_state.checklist_done.get(key, False), key=key)
                    st.session_state.checklist_done[key] = checked
                    if checked:
                        done_count += 1
                if checklist:
                    st.progress(done_count / len(checklist))
                    st.caption(f"{done_count} / {len(checklist)} steps completed")

        with c_chat:
            with st.container(border=True):
                st.markdown('<div class="step-tag">STEP 03</div>', unsafe_allow_html=True)
                st.subheader(t("specialist_title"))
                st.caption(t("specialist_sub"))
                pred = res["prediction"]

                q_cols = st.columns(2)
                for idx, q_txt in enumerate(t("quick_qs")):
                    if q_cols[idx % 2].button(q_txt, key=f"qq_{idx}", type="secondary", use_container_width=True):
                        with st.spinner("Preparing answer..."):
                            ask_specialist(pred, q_txt)
                        st.rerun()

                for msg in st.session_state.chat:
                    with st.chat_message("user" if msg["role"] == "user" else "assistant"):
                        st.markdown(clean_markdown(msg["text"]))

                custom_q = st.chat_input("Ask anything else...")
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
                    t("csv_btn"),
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
