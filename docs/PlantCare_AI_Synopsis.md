# PlantCare AI — Project Synopsis

## 1. Title
**PlantCare AI: Smart Crop Health & Leaf Disease Advisory System Using Hybrid CNN and Agentic RAG**

## 2. Problem Statement
Farmers often struggle to identify plant leaf diseases early and accurately. Standard deep-learning classifiers output bare class labels without treatment steps, preventive care, bilingual guidance, or rejection of non-leaf images.

## 3. Objectives
- Classify **64 leaf conditions across 19+ crops** using PyTorch MobileNetV2 CNN (`linkanjarad/mobilenet_v2_1.0_224-plant-disease-identification`).
- Enforce automated non-leaf and low-confidence image rejection (`CONFIDENCE_THRESHOLD = 0.28`).
- Ground advisories in Qdrant vector retrieval (`all-MiniLM-L6-v2`) orchestrated by LangGraph and enhanced with Google Gemini.
- Provide bilingual **English / Hindi** UI, **Severity Risk Badges**, **7-Day Care Checklists**, **Open-Meteo Weather Disease-Risk Alerts**, **1-Click PDF Care Reports**, and **CSV Scan History**.

## 4. Architecture & Modules
- **Frontend:** React 18 + Vite (8 pages) & Streamlit (`app.py`)
- **Backend:** FastAPI (`backend/main.py`), PBKDF2 Auth (`backend/auth.py`)
- **ML Inference:** `backend/ml/inference.py`
- **RAG Workflow:** `backend/rag/ingest.py`, `backend/rag/workflow.py`
- **Smart Care & PDF:** `backend/care_features.py`, `backend/report_pdf.py`

## 5. Included Web UI & Diagram Assets
- `screenshots/01_ui_overview_8screens.jpg`
- `screenshots/02_ui_login_screen.png`
- `screenshots/03_ui_leaf_diagnosis_streamlit.png`
- `screenshots/04_ui_react_upload_inspect.jpg`
- `screenshots/05_ui_disease_detection_react.jpg`
- `screenshots/06_system_architecture.png`
- `screenshots/07_langgraph_workflow.png`
