# PlantCare AI — Project Thesis & Technical Report

## Abstract
PlantCare AI is a full-stack crop health and leaf disease advisory application combining a **PyTorch MobileNetV2 CNN** image classifier with an **Agentic RAG (LangChain + LangGraph + Qdrant + Gemini)** knowledge pipeline across **64 plant conditions and 19+ crops**.

## Chapters Summary
1. **Introduction:** Crop pathology challenges, limitations of label-only CNN models, project objectives.
2. **Literature Review:** MobileNetV2 efficiency, open-set misclassification risks, grounded RAG advisories.
3. **System Architecture & Design:** Four-tier design (`screenshots/06_system_architecture.png`) and LangGraph conditional graph (`screenshots/07_langgraph_workflow.png`).
4. **Methodology & Implementation:** `backend/ml/inference.py`, `backend/rag/ingest.py`, `backend/rag/workflow.py`, `backend/care_features.py`, `backend/report_pdf.py`, `backend/auth.py`, `backend/main.py`.
5. **Web Application UI:** 8-screen React/Vite frontend (`frontend/src/`) and Streamlit Cloud app (`app.py`) with 5 embedded browser screenshots.
6. **Testing & Debugging:** Qdrant singleton lock resolution, Pydantic `ChatRequest.history` 422 fix, boundary-aware intent fallback, and Vite production build verification.
7. **Conclusion & Future Scope:** Edge TFLite/ONNX, regional voice Q&A, IoT sensor fusion, and outbreak heatmaps.
