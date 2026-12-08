# PlantCare AI — VS Code starter (ML + RAG + React)

This starter downloads configured public Hugging Face datasets programmatically, prepares an ImageFolder dataset, trains a local MobileNetV3 model, exposes FastAPI endpoints, and provides a React/Vite UI.

## Important scope
- Public HF datasets normally do not need an API token. `HF_TOKEN` is optional for gated/private repositories.
- Dataset images are cached/downloaded locally because local training needs the image bytes.
- The configured datasets have overlapping crop coverage. The project reports the actual unique plants/classes found; it does not falsely promise 40 unique plants.
- Adding a crop name to a list does NOT teach the model. Add labeled leaf images for its disease/healthy classes, then retrain.
- 8 GB RAM: start with one dataset at a time, `IMG_SIZE=160`, `BATCH_SIZE=8`, CPU. Full multi-dataset training can take many hours and require substantial disk space.
- The leaf/non-leaf rejection in this starter is conservative image validation + confidence rejection, not a guaranteed universal non-leaf detector. For robust rejection, add a dedicated leaf-vs-nonleaf dataset and train its gate.

## 1. Setup (Windows PowerShell)
```powershell
cd PlantCare-AI
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r backend/requirements.txt
```

Install Node.js LTS, then:
```powershell
cd frontend
npm install
cd ..
```

## 2. Configure keys
Copy `.env.example` to `.env`.
- `HF_TOKEN` is optional for public datasets.
- `GEMINI_API_KEY` from https://aistudio.google.com/apikey
- Qdrant Cloud URL/key from your Qdrant Cloud cluster.
Never put secrets in React or commit `.env`.

## 3. Dataset fetch (from VS Code terminal)
```powershell
python -m backend.ml.fetch_datasets
```
It reads `backend/ml/dataset_sources.json`, loads the HF datasets through the Hugging Face `datasets` API, and writes labeled images into `data/imagefolder/{train,validation,test}/<plant___disease>/`.
First run downloads/caches the selected dataset. Check disk space first.

If a repository has a different schema, set `image_column` and `label_column` in its JSON config. If the label is an integer but not a `ClassLabel`, set `label_names` explicitly.

## 4. Train locally
```powershell
python -m backend.ml.train
```
Model and class map are saved to `backend/models/`. Training uses CPU by default. Tune via `.env` (`EPOCHS`, `BATCH_SIZE`, `IMG_SIZE`).

## 5. Run backend

uvicorn backend.main:app --reload

API docs: http://127.0.0.1:8000/docs

## 6. Run React frontend (second terminal)
```powershell
cd frontend
npm run dev
```
Open the Vite URL shown in terminal (usually http://localhost:5173).

## 7. RAG knowledge base
Put trusted disease notes (`.md` or `.txt`) into `knowledge_base/`, then:
```powershell
python -m backend.rag.ingest
```
Qdrant Cloud is used when `QDRANT_URL` and `QDRANT_API_KEY` are set. Gemini answers using retrieved context, not as the image classifier.

## Add a new plant/disease
1. Add a Hugging Face dataset entry to `backend/ml/dataset_sources.json` OR add a local folder:
   `data/manual/<split>/<Plant___Disease>/image.jpg`
2. Keep labels consistent and include enough distinct real images for every class.
3. Run `python -m backend.ml.fetch_datasets` (if using HF).
4. Run `python -m backend.ml.train`.
5. Restart the API. The class list is generated from actual training folders.

## Academic evaluation
Use a held-out test set and report accuracy, macro precision/recall/F1 and confusion matrix. Avoid claiming accuracy before training/testing. Do not use the same images in train and test.

## Primary 42-plant source
The starter's primary source is `cqin/unified_plant_disease`. Its Hugging Face dataset viewer currently shows 42 distinct values in `plant`, 92 values in `state`, and a large image dataset. The script streams a capped sample (default maximum 10,000 images and 60 per plant-disease pair) rather than pulling the full multi-GB dataset. Verify its current license, label quality, and provenance before publishing or submitting the project. The 42 plant values are not the same thing as 42 disease classes.
