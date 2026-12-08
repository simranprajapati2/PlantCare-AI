# 🌿 PlantCare AI — Multi-Plant Leaf Disease Detection & Advisory System

**PlantCare AI** is a full-stack crop health and leaf disease advisory application combining a **PyTorch MobileNetV2 CNN** image classifier with an **Agentic RAG (LangChain + LangGraph + Qdrant)** knowledge pipeline. It supports **19 crops and 64 leaf conditions**, rejects non-leaf or unsupported photos, and provides grounded treatment and precaution guidance through both a **React + FastAPI** web app and a **Streamlit** deployment.

---

## Key Features

- **User Authentication:** Sign In, Create Account, Demo Farmer login (`farmer@plantcare.ai` / `farmer123`), and Logout (`backend/auth.py`).
- **PyTorch CNN + Leaf Validation:** Pretrained MobileNetV2 CNN (`linkanjarad/mobilenet_v2_1.0_224-plant-disease-identification`) with non-leaf and unknown-plant rejection (`backend/ml/inference.py`).
- **LangGraph + LangChain + Qdrant RAG:** Conditional LangGraph workflow (`cnn_classify -> retrieve_qdrant -> generate_advisory`) retrieving disease details, symptoms, management steps, and precautions (`backend/rag/workflow.py`).
- **Crop Encyclopedia & Live Upload:** Browse supported crops, search care guides semantically, and upload new `.md`, `.txt`, or `.pdf` reference guides directly from the UI (`sample_upload_guides/`).
- **Interactive Follow-up Q&A:** Context-aware follow-up chat with quick question chips and non-repeating precaution guidance.
- **Scan History & Reports:** Tracks matched and skipped leaf checks with search/filter and printable reports.
- **Dual Frontend Support:** Run with **React + Vite + FastAPI** locally or deploy via **Streamlit (`app.py`)** on Streamlit Community Cloud.

---

## Tech Stack

- **Vision / Deep Learning:** PyTorch, Torchvision, Hugging Face `transformers` (`MobileNetV2`)
- **RAG & Orchestration:** LangChain, LangGraph, `sentence-transformers/all-MiniLM-L6-v2`, Qdrant (Cloud or local persistent/in-memory fallback)
- **LLM (Optional Enhancement):** Google Gemini (`gemini-2.5-flash` via Google AI Studio key `AIza...`) with full offline Qdrant fallback
- **Backend:** FastAPI, Uvicorn, Pydantic
- **Frontends:** React 18 + Vite + Lucide Icons (`frontend/`) and Streamlit (`app.py`)

---

## Project Structure

```text
PlantCare-AI/
├── .streamlit/
│   └── config.toml                 # Emerald green Streamlit theme
├── backend/
│   ├── ml/
│   │   ├── inference.py            # PyTorch MobileNetV2 CNN + leaf/64-class guard
│   │   └── ...                     # Dataset & training utilities
│   ├── rag/
│   │   ├── ingest.py               # LangChain chunking + HuggingFace embeddings + Qdrant
│   │   └── workflow.py             # LangGraph StateGraph + follow-up Q&A logic
│   ├── auth.py                     # PBKDF2 user registration & login
│   ├── main.py                     # FastAPI REST API server
│   └── requirements.txt
├── frontend/                       # React + Vite web application
│   ├── src/
│   │   ├── components/MarkdownView.jsx
│   │   ├── pages/
│   │   │   ├── LoginPage.jsx
│   │   │   ├── HomePage.jsx
│   │   │   ├── DiagnosePage.jsx
│   │   │   ├── LibraryPage.jsx
│   │   │   └── HistoryPage.jsx
│   │   ├── App.jsx
│   │   ├── App.css
│   │   └── main.jsx
│   └── package.json
├── knowledge_base/                 # Plant disease & precaution guides (.md/.txt/.pdf)
├── sample_upload_guides/           # Ready-to-test upload guides (Mango & Sugarcane)
├── app.py                          # Streamlit application entry point
├── requirements.txt                # Root dependencies for Streamlit Cloud
└── .gitignore
```

---

## Environment Configuration (`.env`)

Create a `.env` file in the project root (never commit `.env` to GitHub):

```env
# Confidence threshold for CNN acceptance (0.28 recommended for field photos)
CONFIDENCE_THRESHOLD=0.28

# Optional: Google AI Studio API key (starts with AIza...) from https://aistudio.google.com/apikey
GEMINI_API_KEY=
GEMINI_MODEL=gemini-2.5-flash

# Optional: Qdrant Cloud credentials (leave blank to use local Qdrant storage)
QDRANT_URL=
QDRANT_API_KEY=
QDRANT_COLLECTION=plantcare_knowledge
HF_EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
```

> **Note:** Even without `GEMINI_API_KEY` or `QDRANT_URL`, the app still classifies leaves using the PyTorch MobileNetV2 CNN and retrieves structured precautions from local Qdrant knowledge chunks.

---

## Option A: Run React + FastAPI Locally (VS Code)

### 1. Backend Setup (Terminal 1)
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m backend.rag.ingest
uvicorn backend.main:app --reload
```
- FastAPI server: `http://127.0.0.1:8000`
- Interactive API docs: `http://127.0.0.1:8000/docs`

### 2. React Frontend Setup (Terminal 2)
```powershell
cd frontend
npm install
npm run dev
```
- Open **`http://localhost:5173`** in your browser.

---

## Option B: Run or Deploy with Streamlit

### Run Locally
```powershell
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

### Deploy on Streamlit Community Cloud (`share.streamlit.io`)
1. Push this repository to GitHub (`.gitignore` protects `.env`, `.venv/`, `data/`, `qdrant_db/`, and `node_modules/`).
2. On `share.streamlit.io`, click **Create app** and select:
   - **Branch:** `main`
   - **Main file path:** `app.py`
3. Under **Advanced settings → Secrets**, add your keys:
   ```toml
   CONFIDENCE_THRESHOLD = "0.28"
   QDRANT_URL = "your_qdrant_cloud_url"
   QDRANT_API_KEY = "your_qdrant_api_key"
   QDRANT_COLLECTION = "plantcare_knowledge"
   GEMINI_API_KEY = "AIza_your_google_ai_studio_key"
   ```
4. Click **Deploy**.

---

## Testing Guide Uploads

Two sample guides are included in `sample_upload_guides/`:
- `sample_upload_guides/mango_diseases_guide.md`
- `sample_upload_guides/sugarcane_care_guide.txt`

Go to **Crop Encyclopedia → Upload New Crop Reference Guide**, upload either file, and search `"Mango Anthracnose"` or `"Sugarcane Red Rot"` to verify live indexing.

---

## Disclaimer

PlantCare AI is a decision-support tool for educational and agricultural assistance purposes. Always verify severe crop disease outbreaks and chemical treatments with local agricultural extension experts.
