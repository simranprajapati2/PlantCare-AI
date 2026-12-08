# PlantCare AI — Presentation Slide Deck Outline (12 Slides)

1. **Title Slide:** PlantCare AI — Smart Crop Health & Leaf Disease Advisory System
2. **Problem Statement & Motivation:** Yield losses, lack of expert access, limitations of raw CNN classifiers
3. **Project Objectives & Innovations:** 64 conditions / 19+ crops, Leaf Guard, LangGraph + Qdrant RAG, 5 smart farmer features
4. **Technology Stack:** PyTorch MobileNetV2, LangChain/LangGraph, Qdrant, Gemini, FastAPI, React 18, Streamlit, Open-Meteo
5. **System Architecture:** Embedded diagram (`screenshots/06_system_architecture.png`)
6. **Deep Learning Vision Pipeline:** Preprocessing, MobileNetV2, Top-3 prediction, Confidence >= 0.28 guard
7. **LangGraph Agentic RAG Pipeline:** Embedded workflow diagram (`screenshots/07_langgraph_workflow.png`)
8. **Complete 8-Screen Web UI:** Embedded mockup (`screenshots/01_ui_overview_8screens.jpg`)
9. **Web UI — Auth & Leaf Guard:** Login (`02_ui_login_screen.png`) & Streamlit Diagnosis (`03_ui_leaf_diagnosis_streamlit.png`)
10. **Web UI — React Disease Detection:** Upload/Inspect (`04_ui_react_upload_inspect.jpg`) & Care Report (`05_ui_disease_detection_react.jpg`)
11. **Testing, Validation & Smart Farmer Features:** Vite build, ChatRequest fix, Qdrant singleton fix, Weather, 7-Day Checklist, PDF/CSV
12. **Conclusion & Future Scope:** Summary + Edge Mobile AI, Voice Q&A, Sensor Fusion
