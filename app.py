"""
PlantCare AI — Streamlit Web Application (8-Screen Crop Care Platform matching Mockup).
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
    initial_sidebar_state="expanded",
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

DEFAULT_FARM_CROPS = [
    {"id": "c1", "name": "Tomato", "plot": "North Field", "planted": "2026-10-12", "status": "Healthy"},
    {"id": "c2", "name": "Rice", "plot": "East Paddy", "planted": "2026-09-28", "status": "Monitor"},
    {"id": "c3", "name": "Wheat", "plot": "South Plot", "planted": "2026-11-04", "status": "Healthy"},
    {"id": "c4", "name": "Potato", "plot": "West Ridge", "planted": "2026-10-20", "status": "Healthy"},
]

UI_TEXT = {
    "en": {
        "overview": "🏠 Overview",
        "detect": "✨ Disease Detection",
        "farm": "🌱 My Farm",
        "history": "📊 Scan History",
        "assistant": "💬 Crop Assistant",
        "library": "📚 Disease Library",
        "weather": "🌦️ Weather & Tips",
        "logout": "🚪 Logout",
        "quick_qs": [
            "What precautions should I follow?",
            "Any organic or neem spray options?",
            "How should I water this crop?",
            "Give me another prevention tip",
        ],
    },
    "hi": {
        "overview": "🏠 डैशबोर्ड",
        "detect": "✨ रोग पहचान",
        "farm": "🌱 मेरा खेत",
        "history": "📊 जांच इतिहास",
        "assistant": "💬 फसल सहायक",
        "library": "📚 रोग लाइब्रेरी",
        "weather": "🌦️ मौसम और सुझाव",
        "logout": "🚪 लॉगआउट",
        "quick_qs": [
            "मुझे क्या सावधानियां रखनी चाहिए?",
            "क्या कोई जैविक या नीम का उपाय है?",
            "इस फसल को पानी कैसे देना चाहिए?",
            "एक और बचाव का उपाय बताएं",
        ],
    },
}


def t(key: str):
    return UI_TEXT[st.session_state.get("lang", "en")][key]


def inject_css():
    st.markdown(
        """
        <style>
        #MainMenu, footer { visibility: hidden; }
        [data-testid="stHeaderActionElements"], a.header-anchor { display: none !important; }
        [data-testid="stHeader"] {
            background: rgba(243, 247, 244, 0.85) !important;
            backdrop-filter: blur(6px);
        }
        .block-container, [data-testid="stMainBlockContainer"] {
            max-width: 1240px !important;
            padding-top: 4.2rem !important;
            padding-bottom: 2.5rem !important;
        }
        .stApp { background: #f3f7f4; color: #102619; }

        /* Landing Navbar & Hero matching React localhost UI */
        .st-key-landing_nav {
            background: #ffffff;
            border: 1px solid #d5e5da;
            border-radius: 16px;
            padding: 10px 20px;
            margin-bottom: 18px;
            box-shadow: 0 4px 16px rgba(13, 59, 34, 0.05);
        }
        .st-key-hero_box {
            background: linear-gradient(120deg, #072916 0%, #0f4d2b 55%, #1a6e3e 100%);
            border-radius: 24px;
            padding: 46px 42px;
            margin-bottom: 26px;
            box-shadow: 0 18px 40px rgba(7, 41, 22, 0.16);
        }
        .st-key-hero_box p, .st-key-hero_box h1 { color: #ffffff !important; }
        .st-key-hero_box button[kind="primary"] {
            background: #22c55e !important;
            color: #052e16 !important;
            font-weight: 800 !important;
        }
        .st-key-hero_box button[kind="secondary"] {
            background: rgba(255, 255, 255, 0.14) !important;
            color: #ffffff !important;
            border: 1px solid rgba(255, 255, 255, 0.32) !important;
        }
        .feat-icon-badge {
            display: inline-flex; align-items: center; justify-content: center;
            width: 42px; height: 42px; border-radius: 12px;
            background: #dcfce7; color: #15803d; font-size: 20px; margin-bottom: 10px;
        }

        /* Deep Forest Green Sidebar matching mockup */
        [data-testid="stSidebar"] {
            background: linear-gradient(180deg, #0b331d 0%, #0d3b22 100%) !important;
        }
        [data-testid="stSidebar"] * { color: #e6f4ec !important; }
        [data-testid="stSidebar"] button {
            background: rgba(255, 255, 255, 0.08) !important;
            border: 1px solid rgba(255, 255, 255, 0.14) !important;
            color: #ffffff !important;
            border-radius: 10px !important;
            font-weight: 600 !important;
        }
        [data-testid="stSidebar"] button[kind="primary"] {
            background: #1b6b3f !important;
            border-color: #86efac !important;
        }

        button[kind="primary"] {
            background: linear-gradient(135deg, #16a34a 0%, #15803d 100%) !important;
            color: #ffffff !important; border: none !important; border-radius: 11px !important; font-weight: 700 !important;
        }
        button[kind="secondary"] {
            background: #ffffff !important; color: #102619 !important;
            border: 1px solid #d5e5da !important; border-radius: 11px !important; font-weight: 600 !important;
        }

        .hero-dark {
            background: linear-gradient(120deg, #072916 0%, #0f4d2b 55%, #1a6e3e 100%);
            color: #ffffff; border-radius: 22px; padding: 44px 36px; margin-bottom: 20px;
        }
        .welcome-banner {
            background: linear-gradient(120deg, #e2f5e8 0%, #c6ebd3 100%);
            border: 1px solid #b5dfc3; border-radius: 18px; padding: 24px 28px; margin-bottom: 18px;
        }
        .card-box {
            background: #ffffff; border: 1px solid #d5e5da; border-radius: 16px;
            padding: 18px; margin-bottom: 12px; min-height: 150px;
            box-shadow: 0 4px 12px rgba(13, 59, 34, 0.04);
        }
        .farm-banner {
            background: linear-gradient(135deg, #166534 0%, #22c55e 100%);
            color: #ffffff; padding: 14px 16px; border-radius: 12px; font-weight: 800; font-size: 18px; margin-bottom: 10px;
        }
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
        "show_auth": False,
        "page": "overview",
        "lang": "en",
        "history": [],
        "farm_crops": list(DEFAULT_FARM_CROPS),
        "last_result": None,
        "last_image_bytes": None,
        "chat": [],
        "assistant_chat": [],
        "checklist_done": {},
        "weather_city": "Pune",
        "weather_data": None,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


def render_landing():
    is_hi = st.session_state.lang == "hi"

    with st.container(key="landing_nav"):
        c1, c_links, c2, c3 = st.columns([1.8, 2.2, 0.75, 0.85], vertical_alignment="center")
        with c1:
            st.markdown(
                "<div style='display:flex;align-items:center;gap:8px;font-weight:800;font-size:21px;color:#0d3b22;'>"
                "<span style='background:#dcfce7;padding:5px 8px;border-radius:10px;font-size:16px;'>🌿</span>"
                "PlantCare <span style='color:#16a34a;'>AI</span></div>",
                unsafe_allow_html=True,
            )
        with c_links:
            nav_items = ("होम", "सुविधाएं", "जानकारी", "संपर्क") if is_hi else ("Home", "Features", "About", "Contact")
            st.markdown(
                f"<div style='display:flex;justify-content:center;gap:24px;font-size:14px;font-weight:600;color:#35503f;'>"
                f"<a href='#home-top' style='text-decoration:none;color:#35503f;'>{nav_items[0]}</a>"
                f"<a href='#features-sec' style='text-decoration:none;color:#35503f;'>{nav_items[1]}</a>"
                f"<a href='#about-sec' style='text-decoration:none;color:#35503f;'>{nav_items[2]}</a>"
                f"<a href='#about-sec' style='text-decoration:none;color:#35503f;'>{nav_items[3]}</a>"
                f"</div>",
                unsafe_allow_html=True,
            )
        with c2:
            if st.button("🌐 हिंदी" if not is_hi else "🌐 EN", use_container_width=True):
                st.session_state.lang = "hi" if not is_hi else "en"
                st.rerun()
        with c3:
            if st.button("Login" if not is_hi else "लॉगिन", type="primary", use_container_width=True):
                st.session_state.show_auth = True
                st.rerun()

    st.markdown('<div id="home-top"></div>', unsafe_allow_html=True)
    with st.container(key="hero_box"):
        st.markdown(
            f"""
            <h1 style="color:white; margin:0 0 14px; font-size:2.75rem; line-height:1.15; font-weight:800;">
                {"स्मार्ट तकनीक से अपनी फसलों की सुरक्षा करें" if is_hi else "Protect Your Crops with<br/>Smart Insights"}
            </h1>
            <p style="color:#dcfce7; font-size:17px; max-width:650px; margin:0 0 24px; line-height:1.6;">
                {"पत्ती की फोटो से रोग पहचानें, लक्षण समझें, अपने खेत ट्रैक करें और सही देखभाल पाएं।" if is_hi else "Detect leaf diseases early, understand symptoms, track your farm plots, and get clear crop care recommendations."}
            </p>
            """,
            unsafe_allow_html=True,
        )
        b1, b2, _ = st.columns([1.25, 1.55, 2.8])
        with b1:
            if st.button("Get Started →" if not is_hi else "शुरू करें →", type="primary", use_container_width=True):
                st.session_state.show_auth = True
                st.rerun()
        with b2:
            if st.button("Demo Farmer Access" if not is_hi else "डेमो किसान लॉगिन", type="secondary", use_container_width=True):
                st.session_state.user = {"name": "Demo Farmer", "email": "farmer@plantcare.ai"}
                st.rerun()

    st.markdown(
        f"""
        <div id="features-sec" style="text-align:center; margin:10px 0 20px;">
            <div style="font-size:12px; font-weight:800; letter-spacing:1.2px; color:#15803d;">
                {"मुख्य सुविधाएं" if is_hi else "PLATFORM FEATURES"}
            </div>
            <h2 style="margin:4px 0 0; color:#0d3b22; font-size:1.75rem; font-weight:800;">
                {"खेती और फसल सुरक्षा के लिए सब कुछ एक जगह" if is_hi else "Everything You Need for Healthier Crops"}
            </h2>
        </div>
        """,
        unsafe_allow_html=True,
    )

    cols = st.columns(4)
    cards = (
        [
            ("🌿", "शीघ्र रोग पहचान", "फोटो या लाइव कैमरे से 19+ फसलों की पत्ती की तुरंत जांच।"),
            ("✨", "स्मार्ट उपचार सलाह", "फसल विशेषज्ञ चैट और 7-दिन की देखभाल चेकलिस्ट।"),
            ("📈", "फसल स्वास्थ्य विश्लेषण", "अपने खेत के प्लॉट, मौसम जोखिम और इतिहास ट्रैक करें।"),
            ("🌱", "टिकाऊ खेती", "सुरक्षित जैविक उपाय और PDF देखभाल रिपोर्ट डाउनलोड करें।"),
        ]
        if is_hi
        else [
            ("🌿", "Early Disease Detection", "Identify leaf conditions quickly from uploaded photos or live camera."),
            ("✨", "Smart Treatment Advice", "Clear precautions, organic steps, and 7-day action reminders."),
            ("📈", "Crop Health Analytics", "Monitor farm plots, weather fungal risk, and scan trends."),
            ("🌱", "Sustainable Farming", "Promote balanced crop care and export printable PDF reports."),
        ]
    )
    for col, (ico, title, desc) in zip(cols, cards):
        with col:
            st.markdown(
                f'<div class="card-box" style="min-height:190px;">'
                f'<div class="feat-icon-badge">{ico}</div>'
                f'<h4 style="margin:0 0 8px;color:#0d3b22;">{title}</h4>'
                f'<p style="color:#4f6c5a;font-size:14px;margin:0;line-height:1.5;">{desc}</p>'
                f'</div>',
                unsafe_allow_html=True,
            )

    st.markdown('<div id="about-sec" style="height:10px;"></div>', unsafe_allow_html=True)
    ab1, ab2 = st.columns(2, gap="large")
    with ab1:
        st.markdown(
            f'<div class="card-box">'
            f'<h4 style="margin:0 0 8px;color:#0d3b22;">🛡️ {"PlantCare AI के बारे में" if is_hi else "About PlantCare AI"}</h4>'
            f'<p style="color:#4f6c5a;font-size:14px;margin:0;line-height:1.6;">'
            f'{"PlantCare AI किसानों और बागवानों के लिए बनाया गया एक सरल प्लेटफॉर्म है, जो पत्ती की फोटो देखकर रोग की पहचान करता है और सुरक्षित देखभाल सुझाता है।" if is_hi else "PlantCare AI helps growers and gardeners catch leaf problems early, check weather-driven fungal risks, and organize crop care across fields."}'
            f'</p></div>',
            unsafe_allow_html=True,
        )
    with ab2:
        st.markdown(
            f'<div class="card-box">'
            f'<h4 style="margin:0 0 8px;color:#0d3b22;">📩 {"संपर्क और सहायता" if is_hi else "Contact & Field Support"}</h4>'
            f'<p style="color:#4f6c5a;font-size:14px;margin:0;line-height:1.6;">'
            f'{"सहायता ईमेल: support@plantcare.ai • तुरंत उपयोग के लिए Login या Demo Farmer चुनें।" if is_hi else "Support Email: support@plantcare.ai • Click Login to sign in with your account or try Demo Farmer Access."}'
            f'</p></div>',
            unsafe_allow_html=True,
        )


def render_login():
    if st.button("← Back to Home"):
        st.session_state.show_auth = False
        st.rerun()

    col_l, col_r = st.columns([1.08, 1], gap="large")
    with col_l:
        st.markdown(
            """
            <div class="hero-dark" style="min-height: 430px;">
                <h2 style="color:white; margin:0;">🌿 PlantCare AI</h2>
                <h1 style="color:white; margin-top: 22px; font-size: 2rem;">Smart Crop Health &amp; Leaf Disease Advisory</h1>
                <p style="color:#dcfce7; font-size:15px; margin-top:12px;">
                    Check leaves via upload or live camera, manage your farm plots, track weather disease risk,
                    and download PDF care reports.
                </p>
                <div style="color:#ecfdf5; margin-top:20px; line-height:2;">
                    ✅ Instant leaf disease screening across 60+ conditions<br/>
                    🌦️ Live humidity &amp; fungal risk alerts<br/>
                    🌿 7-Day care checklist &amp; Crop Assistant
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
                with st.form("login_form"):
                    email = st.text_input("Email Address", placeholder="name@example.com")
                    password = st.text_input("Password", type="password", placeholder="Enter password")
                    if st.form_submit_button("Sign In", type="primary", use_container_width=True):
                        try:
                            st.session_state.user = authenticate_user(email, password)
                            st.session_state.page = "overview"
                            st.rerun()
                        except ValueError as exc:
                            st.error(str(exc))
                if st.button("Continue with Demo Farmer Account", use_container_width=True):
                    st.session_state.user = authenticate_user("farmer@plantcare.ai", "farmer123")
                    st.session_state.page = "overview"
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
                            st.session_state.page = "overview"
                            st.rerun()
                        except ValueError as exc:
                            st.error(str(exc))


def render_weather_widget():
    is_hi = st.session_state.lang == "hi"
    with st.container(border=True):
        st.subheader("🌦️ लाइव मौसम रोग-जोखिम अलर्ट" if is_hi else "🌦️ Live Weather Disease-Risk Alert")
        c1, c2 = st.columns([3, 1])
        with c1:
            city = st.text_input("City", value=st.session_state.weather_city, label_visibility="collapsed", placeholder="Enter city (e.g. Pune, Indore)")
        with c2:
            if st.button("जोखिम जांचें" if is_hi else "Check Risk", key="wx_btn", type="primary", use_container_width=True):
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
            else:
                st.success(wx["alert"])


def render_overview():
    user = st.session_state.user
    is_hi = st.session_state.lang == "hi"
    st.markdown(
        f"""
        <div class="welcome-banner">
            <h2 style="margin:0; color:#0b331d;">{"नमस्ते" if is_hi else "Good Day"}, {user['name']}! 🌿</h2>
            <p style="margin:4px 0 0; color:#24573a;">
                {"यहाँ आपके खेतों और फसल स्वास्थ्य का आज का सारांश है।" if is_hi else "Here is your farm overview and crop health activity today."}
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    hist = st.session_state.history
    healthy = sum(1 for h in hist if h["Status"] == "Matched" and "healthy" in h["Condition"].lower())
    diseased = sum(1 for h in hist if h["Status"] == "Matched" and "healthy" not in h["Condition"].lower())

    m1, m2, m3, m4 = st.columns(4)
    for col, lbl, val in [
        (m1, "Total Scans", len(hist)),
        (m2, "Healthy Leaves", healthy),
        (m3, "Diseases Detected", diseased),
        (m4, "Crops Monitored", len(st.session_state.farm_crops)),
    ]:
        with col:
            with st.container(border=True):
                st.metric(lbl, val)

    c1, c2 = st.columns([1.2, 1], gap="large")
    with c1:
        with st.container(border=True):
            st.subheader("📈 Crop Health Analytics")
            st.line_chart({"Healthy Scans": [3, 5, 4, 7, 8, max(healthy, 6)], "Disease Alerts": [2, 3, 2, 1, 2, max(diseased, 1)]})
    with c2:
        with st.container(border=True):
            st.subheader("⚡ Quick Actions")
            if st.button("✨ Scan a Leaf Photo", type="primary", use_container_width=True):
                st.session_state.page = "detect"
                st.rerun()
            if st.button("🌱 Manage My Farm Crops", use_container_width=True):
                st.session_state.page = "farm"
                st.rerun()
            if st.button("💬 Ask Crop Assistant", use_container_width=True):
                st.session_state.page = "assistant"
                st.rerun()


def render_my_farm():
    is_hi = st.session_state.lang == "hi"
    st.subheader("🌱 मेरा खेत प्रबंधन" if is_hi else "🌱 My Farm — Crop Management")
    st.caption("Track your planted plots, planting dates, and field health status.")

    with st.expander("➕ Add New Crop to Farm", expanded=False):
        with st.form("add_crop_form"):
            c1, c2, c3, c4 = st.columns(4)
            cname = c1.text_input("Crop Name", placeholder="e.g. Soybean")
            cplot = c2.text_input("Plot / Field", value="North Field")
            cdate = c3.date_input("Planting Date")
            cstat = c4.selectbox("Status", ["Healthy", "Monitor", "Needs Care"])
            if st.form_submit_button("Save Crop", type="primary"):
                if cname.strip():
                    st.session_state.farm_crops.insert(0, {
                        "id": str(datetime.now().timestamp()),
                        "name": cname.strip(),
                        "plot": cplot.strip(),
                        "planted": str(cdate),
                        "status": cstat,
                    })
                    st.rerun()

    cols = st.columns(4)
    for idx, crop in enumerate(st.session_state.farm_crops):
        with cols[idx % 4]:
            with st.container(border=True):
                st.markdown(f'<div class="farm-banner">🌿 {crop["name"]}</div>', unsafe_allow_html=True)
                st.write(f"**Plot:** {crop['plot']}")
                st.write(f"**Planted:** {crop['planted']}")
                st.write(f"**Status:** `{crop['status']}`")
                if st.button("Scan Leaf →", key=f"farm_scan_{crop['id']}", use_container_width=True):
                    st.session_state.page = "detect"
                    st.rerun()


def render_crop_assistant():
    is_hi = st.session_state.lang == "hi"
    st.subheader("💬 फसल देखभाल सहायक" if is_hi else "💬 Crop Care Assistant")
    st.caption("Select any crop and ask about symptoms, organic sprays, watering, or precautions.")

    c1, c2 = st.columns(2)
    plant = c1.selectbox("Select Crop", ["General Crops"] + get_supported_plants())
    topic = c2.text_input("Condition / Topic", value="Crop Care")

    q_cols = st.columns(2)
    for idx, q_txt in enumerate(t("quick_qs")):
        if q_cols[idx % 2].button(q_txt, key=f"ca_q_{idx}", use_container_width=True):
            prev = list(st.session_state.assistant_chat)
            st.session_state.assistant_chat.append({"role": "user", "text": q_txt})
            resp = answer_followup(plant=plant, disease=topic, question=q_txt, history=prev, lang=st.session_state.lang)
            st.session_state.assistant_chat.append({"role": "assistant", "text": resp["answer"]})
            st.rerun()

    for m in st.session_state.assistant_chat:
        with st.chat_message("user" if m["role"] == "user" else "assistant"):
            st.markdown(clean_markdown(m["text"]))

    user_q = st.chat_input("Ask anything about crops, pests, or care...")
    if user_q:
        prev = list(st.session_state.assistant_chat)
        st.session_state.assistant_chat.append({"role": "user", "text": user_q})
        resp = answer_followup(plant=plant, disease=topic, question=user_q, history=prev, lang=st.session_state.lang)
        st.session_state.assistant_chat.append({"role": "assistant", "text": resp["answer"]})
        st.rerun()


def render_diagnose():
    col_l, col_r = st.columns([1, 1.25], gap="large")
    with col_l:
        with st.container(border=True):
            st.subheader("Step 1 — Upload or Capture Leaf Photo")
            tab_u, tab_c = st.tabs(["📁 Upload Photo", "📸 Take Photo (Camera)"])
            raw_bytes, photo_name = None, "leaf_photo.jpg"
            with tab_u:
                up = st.file_uploader("JPG, PNG, or WEBP", type=["jpg", "jpeg", "png", "webp"])
                if up:
                    raw_bytes, photo_name = up.getvalue(), up.name
            with tab_c:
                cam = st.camera_input("Snap a leaf photo")
                if cam:
                    raw_bytes, photo_name = cam.getvalue(), f"camera_{datetime.now().strftime('%H%M%S')}.jpg"

            if raw_bytes:
                st.image(Image.open(io.BytesIO(raw_bytes)), caption=photo_name, use_container_width=True)
                b1, b2 = st.columns([2, 1])
                if b1.button("✨ Check Leaf Health", type="primary", use_container_width=True):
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
                if b2.button("Clear", use_container_width=True):
                    st.session_state.last_result = None
                    st.session_state.chat = []
                    st.rerun()
            else:
                st.info("Upload a photo or use the camera tab above.")

    with col_r:
        with st.container(border=True):
            st.subheader("Step 2 — Health Report & Precautions")
            res = st.session_state.last_result
            if res is None:
                st.info("Upload or capture a leaf photo on the left and click Check Leaf Health.")
            elif not res.get("accepted"):
                st.warning(f"**This photo does not match a supported crop leaf**\n\n{res.get('message', '')}")
            else:
                pred = res["prediction"]
                sev = res.get("severity", {"label": "Medium Risk", "color": "amber", "summary": ""})
                st.markdown(
                    f"""
                    <div class="result-banner">
                        <div style="font-size:12px; font-weight:800; color:#15803d;">CROP IDENTIFIED</div>
                        <h2 style="margin:2px 0;">{pred['plant']} — {pred['disease']}</h2>
                        <div style="font-weight:700; color:#166534;">Match Confidence: {pred['confidence'] * 100:.1f}%</div>
                        <span class="sev-pill sev-{sev.get('color', 'amber')}">Severity: {sev['label']}</span>
                        <div style="font-size:13px; color:#4f6c5a; margin-top:6px;">{sev.get('summary', '')}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                if res.get("predictions"):
                    for i, p in enumerate(res["predictions"], start=1):
                        st.write(f"{i}. {p['plant']} — {p['disease']} (**{p['confidence'] * 100:.1f}%**)")
                        st.progress(min(max(float(p["confidence"]), 0.0), 1.0))

                st.write("---")
                advisory_txt = res.get("advisory", {}).get("answer", "")
                st.markdown(clean_markdown(advisory_txt))
                sources = res.get("advisory", {}).get("sources", [])
                pdf_bytes = generate_care_report_pdf(
                    plant=pred["plant"],
                    disease=pred["disease"],
                    confidence=float(pred["confidence"]),
                    advisory_text=advisory_txt,
                    user_name=st.session_state.user.get("name", "Grower"),
                    leaf_image_bytes=st.session_state.get("last_image_bytes"),
                    sources=sources,
                )
                st.download_button(
                    "📄 Download PDF Care Report",
                    data=pdf_bytes,
                    file_name=f"plantcare_{pred['plant']}_{pred['disease']}".lower().replace(" ", "_") + ".pdf",
                    mime="application/pdf",
                    type="primary",
                    use_container_width=True,
                )

    res = st.session_state.last_result
    if res and res.get("accepted"):
        c_chk, c_chat = st.columns([1, 1.3], gap="large")
        with c_chk:
            with st.container(border=True):
                st.subheader("🌿 7-Day Care & Spray Checklist")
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
                st.subheader("💬 Ask Crop Specialist")
                pred = res["prediction"]
                q_cols = st.columns(2)
                for idx, q_txt in enumerate(t("quick_qs")):
                    if q_cols[idx % 2].button(q_txt, key=f"diag_q_{idx}", use_container_width=True):
                        prev = list(st.session_state.chat)
                        st.session_state.chat.append({"role": "user", "text": q_txt})
                        resp = answer_followup(pred["plant"], pred["disease"], q_txt, pred.get("class_name", ""), prev, st.session_state.lang)
                        st.session_state.chat.append({"role": "assistant", "text": resp["answer"]})
                        st.rerun()
                for m in st.session_state.chat:
                    with st.chat_message("user" if m["role"] == "user" else "assistant"):
                        st.markdown(clean_markdown(m["text"]))
                cq = st.chat_input("Ask anything else...")
                if cq:
                    prev = list(st.session_state.chat)
                    st.session_state.chat.append({"role": "user", "text": cq})
                    resp = answer_followup(pred["plant"], pred["disease"], cq, pred.get("class_name", ""), prev, st.session_state.lang)
                    st.session_state.chat.append({"role": "assistant", "text": resp["answer"]})
                    st.rerun()


def render_library():
    col_l, col_r = st.columns([1.15, 1], gap="large")
    with col_l:
        with st.container(border=True):
            st.subheader("Search Care & Precautions")
            q_chips = ["Apple Black Rot", "Tomato Blight", "Soybean Rust", "Rice Blast"]
            c_cols = st.columns(4)
            selected = None
            for idx, chip in enumerate(q_chips):
                if c_cols[idx].button(chip, key=f"lib_{idx}", use_container_width=True):
                    selected = chip
            query = st.text_input("Type plant, symptom, or disease", value=selected or "")
            if query.strip():
                vs = get_vectorstore()
                for d in vs.similarity_search(query.strip(), k=4):
                    with st.expander(f"📄 {d.metadata.get('source', 'Guide')} • {str(d.metadata.get('class_label', '')).replace('___', ' — ')}", expanded=True):
                        st.markdown(clean_markdown(d.page_content))
    with col_r:
        with st.container(border=True):
            st.subheader("Upload New Crop Reference Guide")
            guide_file = st.file_uploader("Choose .md, .txt, or .pdf", type=["md", "txt", "pdf"])
            if guide_file and st.button("Upload & Add to Library", type="primary"):
                KB.mkdir(parents=True, exist_ok=True)
                (KB / Path(guide_file.name).name).write_bytes(guide_file.getvalue())
                count = ingest_knowledge()
                get_vectorstore(force_refresh=True)
                init_services.clear()
                st.success(f"Added '{guide_file.name}' ({count} sections indexed).")

    grouped: dict[str, list[str]] = {}
    for cls in SUPPORTED_CLASSES:
        p, d = format_label(cls)
        grouped.setdefault(p, []).append(d)
    st.subheader(f"All Supported Crops ({len(grouped)})")
    cols = st.columns(3)
    for idx, (plant, diseases) in enumerate(grouped.items()):
        with cols[idx % 3]:
            pills = "".join(f'<span class="crop-pill">{d}</span>' for d in diseases)
            st.markdown(f'<div class="card-box"><h4>🌿 {plant} ({len(diseases)})</h4>{pills}</div>', unsafe_allow_html=True)


def render_history():
    hist = st.session_state.history
    matched = sum(1 for x in hist if x["Status"] == "Matched")
    m1, m2, m3 = st.columns(3)
    m1.metric("Total Checks", len(hist))
    m2.metric("Matched Leaves", matched)
    m3.metric("Skipped", len(hist) - matched)

    if hist:
        buf = io.StringIO()
        w = csv.DictWriter(buf, fieldnames=list(hist[0].keys()))
        w.writeheader()
        w.writerows(hist)
        st.download_button("📥 Export CSV", data=buf.getvalue().encode("utf-8"), file_name="plantcare_scan_history.csv", mime="text/csv", type="primary")
        st.dataframe(hist, use_container_width=True)
    else:
        st.info("No checks recorded yet.")


def main():
    inject_css()
    init_session()

    if not st.session_state.user:
        if st.session_state.show_auth:
            render_login()
        else:
            render_landing()
        return

    with st.sidebar:
        st.markdown("## 🌿 PlantCare AI")
        st.caption(f"Signed in as **{st.session_state.user['name']}**")
        st.divider()
        for key_name, page_id in [
            ("overview", "overview"),
            ("detect", "detect"),
            ("farm", "farm"),
            ("history", "history"),
            ("assistant", "assistant"),
            ("library", "library"),
            ("weather", "weather"),
        ]:
            btn_type = "primary" if st.session_state.page == page_id else "secondary"
            if st.button(t(key_name), key=f"sb_{page_id}", type=btn_type, use_container_width=True):
                st.session_state.page = page_id
                st.rerun()

        st.divider()
        if st.button("🌐 हिंदी" if st.session_state.lang == "en" else "🌐 EN", use_container_width=True):
            st.session_state.lang = "hi" if st.session_state.lang == "en" else "en"
            st.rerun()
        if st.button(t("logout"), use_container_width=True):
            st.session_state.user = None
            st.session_state.show_auth = False
            st.rerun()

    page = st.session_state.page
    if page == "overview":
        render_overview()
    elif page == "detect":
        render_diagnose()
    elif page == "farm":
        render_my_farm()
    elif page == "history":
        render_history()
    elif page == "assistant":
        render_crop_assistant()
    elif page == "library":
        render_library()
    elif page == "weather":
        render_weather_widget()


if __name__ == "__main__":
    main()
