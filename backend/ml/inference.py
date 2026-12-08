"""
Hybrid PyTorch MobileNetV2 CNN + Leaf / Extended-Crop Guard for PlantCare-AI.
- Primary classifier: Pretrained PyTorch MobileNetV2 CNN (38 PlantVillage classes).
- Leaf & Extended-Crop Guard: Rejects non-leaf images (cats, dogs, objects) and handles
  additional crops (Rice, Banana, Eggplant, Cotton, Wheat, extra Soybean) via Gemini Vision.
"""

import io
import json
import math
import os
import re
from pathlib import Path
from typing import Any

import torch
import torch.nn.functional as F
from PIL import Image, UnidentifiedImageError
from dotenv import load_dotenv
from google import genai
from google.genai import types
from transformers import AutoImageProcessor, AutoModelForImageClassification, MobileNetV2ImageProcessor

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")

CNN_MODEL_ID = os.getenv(
    "CNN_MODEL_ID",
    "linkanjarad/mobilenet_v2_1.0_224-plant-disease-identification",
).strip()
THRESHOLD = float(os.getenv("CONFIDENCE_THRESHOLD", 0.28))
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")

SUPPORTED_CLASSES: list[str] = [
    "Apple___Apple_scab", "Apple___Black_rot", "Apple___Cedar_apple_rust",
    "Apple___Frog_eye_leaf_spot", "Apple___healthy",
    "Banana___black_sigatoka", "Banana___yellow_sigatoka", "Banana___panama_disease",
    "Blueberry___healthy",
    "Cherry_(including_sour)___Powdery_mildew", "Cherry_(including_sour)___healthy",
    "Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot", "Corn_(maize)___Common_rust_",
    "Corn_(maize)___Northern_Leaf_Blight", "Corn_(maize)___healthy",
    "Cotton___Bacterial_blight", "Cotton___diseased", "Cotton___healthy",
    "Eggplant___begomovirus", "Eggplant___cercospora_leaf_spot",
    "Eggplant___verticillium_wilt", "Eggplant___healthy",
    "Grape___Black_rot", "Grape___Esca_(Black_Measles)",
    "Grape___Leaf_blight_(Isariopsis_Leaf_Spot)", "Grape___healthy",
    "Orange___Haunglongbing_(Citrus_greening)",
    "Peach___Bacterial_spot", "Peach___healthy",
    "Pepper,_bell___Bacterial_spot", "Pepper,_bell___healthy",
    "Potato___Early_blight", "Potato___Late_blight", "Potato___healthy",
    "Raspberry___healthy", "Squash___Powdery_mildew",
    "Strawberry___Leaf_scorch", "Strawberry___healthy",
    "Rice___Bacterial_leaf_blight", "Rice___Brown_spot", "Rice___Leaf_blast",
    "Rice___leaf_scald", "Rice___sheath_blight", "Rice___healthy",
    "Soybean___Bacterial_blight", "Soybean___Caterpillar_Semilooper_Pest",
    "Soybean___Diabrotica_speciosa", "Soybean___Frogeye_leaf_spot",
    "Soybean___mosaic", "Soybean___rust", "Soybean___septoria_brown_spot", "Soybean___healthy",
    "Tomato___Bacterial_spot", "Tomato___Early_blight", "Tomato___Late_blight",
    "Tomato___Leaf_Mold", "Tomato___Septoria_leaf_spot",
    "Tomato___Spider_mites Two-spotted_spider_mite", "Tomato___Target_Spot",
    "Tomato___Tomato_Yellow_Leaf_Curl_Virus", "Tomato___Tomato_mosaic_virus",
    "Tomato___spotted_wilt_virus", "Tomato___healthy",
    "Wheat___Yellow_Rust",
]


def norm_label(label: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", label.strip().lower()).strip("_")


NORM_TO_CANONICAL: dict[str, str] = {norm_label(c): c for c in SUPPORTED_CLASSES}


def format_label(raw_label: str) -> tuple[str, str]:
    if "___" in raw_label:
        plant, disease = raw_label.split("___", 1)
    elif " with " in raw_label.lower():
        idx = raw_label.lower().index(" with ")
        plant, disease = raw_label[:idx], raw_label[idx + 6 :]
    elif " healthy" in raw_label.lower() or raw_label.lower().startswith("healthy "):
        plant = re.sub(r"\b(healthy|plant|leaf)\b", "", raw_label, flags=re.IGNORECASE).strip()
        disease = "healthy"
    elif "_" in raw_label:
        plant, disease = raw_label.split("_", 1)
    else:
        plant, disease = raw_label, "Leaf Condition"
    return plant.replace("_", " ").strip().title(), disease.replace("_", " ").strip().title()


def get_supported_plants() -> list[str]:
    return sorted({format_label(c)[0] for c in SUPPORTED_CLASSES})


_cnn_processor = None
_cnn_model = None


def load_model():
    global _cnn_processor, _cnn_model
    if _cnn_model is None:
        try:
            _cnn_processor = AutoImageProcessor.from_pretrained(CNN_MODEL_ID)
        except ValueError:
            _cnn_processor = MobileNetV2ImageProcessor(
                do_resize=True,
                size={"height": 224, "width": 224},
                do_center_crop=True,
                crop_size={"height": 224, "width": 224},
                do_rescale=True,
                do_normalize=True,
                image_mean=[0.5, 0.5, 0.5],
                image_std=[0.5, 0.5, 0.5],
            )
        _cnn_model = AutoModelForImageClassification.from_pretrained(CNN_MODEL_ID)
        _cnn_model.to(DEVICE)
        _cnn_model.eval()


KNOWN_PLANTS = (
    "pepper, bell", "bell pepper", "pepper bell", "cherry (including sour)", "corn (maize)",
    "apple", "blueberry", "cherry", "corn", "grape", "orange", "peach",
    "pepper", "potato", "raspberry", "soybean", "squash", "strawberry", "tomato",
)


def _map_hf_label(hf_label: str) -> tuple[str, str, str]:
    clean = re.sub(r"\bwith\b", "___", hf_label, flags=re.IGNORECASE)
    canon = NORM_TO_CANONICAL.get(norm_label(clean))
    if canon:
        p, d = format_label(canon)
        return canon, p, d

    low = hf_label.strip().lower()
    if "healthy" in low:
        plant_raw = re.sub(r"\b(healthy|plant|leaf|leaves)\b", "", low).strip(" ,_-")
        plant_title = plant_raw.title() if plant_raw else "Plant"
        canon_guess = NORM_TO_CANONICAL.get(norm_label(f"{plant_raw}___healthy"), f"{plant_raw}___healthy")
        return canon_guess, plant_title, "Healthy"

    for kp in KNOWN_PLANTS:
        if low.startswith(kp):
            rest = low[len(kp):].strip(" ,_-")
            plant_clean = "Bell Pepper" if "pepper" in kp else kp.split("(")[0].strip().title()
            disease_clean = rest.title() if rest else "Leaf Condition"
            # Try matching canonical like Apple___Apple_scab or Corn_(maize)___Northern_Leaf_Blight
            for cand_key, cand_val in NORM_TO_CANONICAL.items():
                if cand_key.startswith(norm_label(plant_clean)) and norm_label(rest) in cand_key:
                    p, d = format_label(cand_val)
                    return cand_val, p, d
            return f"{norm_label(plant_clean)}___{norm_label(disease_clean)}", plant_clean, disease_clean

    plant, disease = format_label(hf_label)
    canon = NORM_TO_CANONICAL.get(norm_label(f"{plant}___{disease}"), f"{plant}___{disease}")
    return canon, plant, disease


def run_pytorch_cnn(image: Image.Image) -> dict[str, Any]:
    load_model()
    inputs = _cnn_processor(images=image, return_tensors="pt").to(DEVICE)
    with torch.no_grad():
        logits = _cnn_model(**inputs).logits
        probs = F.softmax(logits, dim=-1).squeeze(0)

    num_classes = probs.shape[0]
    k = min(3, num_classes)
    top_probs, top_indices = torch.topk(probs, k=k)
    id2label = _cnn_model.config.id2label

    preds = []
    for p, idx in zip(top_probs.tolist(), top_indices.tolist()):
        raw_lbl = id2label[idx]
        canon, plant, disease = _map_hf_label(raw_lbl)
        preds.append({
            "label": canon,
            "raw_cnn_label": raw_lbl,
            "plant": plant,
            "disease": disease,
            "confidence": round(float(p), 4),
        })

    entropy = -torch.sum(probs * torch.log(probs.clamp(min=1e-12))).item()
    entropy_ratio = entropy / math.log(max(num_classes, 2))
    return {"top_predictions": preds, "entropy_ratio": round(entropy_ratio, 4)}


def _get_gemini_model_name() -> str:
    m = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()
    return "gemini-2.5-flash" if not m or m == "gemini-3.8-flash" else m


def _run_gemini_leaf_guard(image: Image.Image) -> dict[str, Any] | None:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key or not api_key.startswith("AIza"):
        return None

    img = image.copy()
    img.thumbnail((768, 768))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=88)

    classes_str = "\n".join(f"- {c}" for c in SUPPORTED_CLASSES)
    plants_str = ", ".join(get_supported_plants())

    prompt = (
        "You are a plant leaf verification and disease classifier. Return ONLY JSON with keys:\n"
        '{"is_leaf_image": boolean, "is_supported_plant": boolean, "detected_object": string, '
        '"matched_class_label": string, "confidence": number, "visual_symptoms": string}\n\n'
        "Rules:\n"
        "1. If image is NOT a plant leaf (animal, person, object, screenshot), set is_leaf_image=false, is_supported_plant=false, matched_class_label='UNSUPPORTED'.\n"
        f"2. Supported plants ONLY: {plants_str}.\n"
        "3. If leaf is NOT from supported plants, set is_supported_plant=false, matched_class_label='UNSUPPORTED'.\n"
        "4. Otherwise pick the best exact matched_class_label from:\n"
        f"{classes_str}\n"
        "5. confidence between 0.0 and 1.0."
    )

    try:
        client = genai.Client(api_key=api_key)
        resp = client.models.generate_content(
            model=_get_gemini_model_name(),
            contents=[
                prompt,
                types.Part.from_bytes(data=buf.getvalue(), mime_type="image/jpeg"),
            ],
            config=types.GenerateContentConfig(
                temperature=0.1,
                response_mime_type="application/json",
            ),
        )
        return json.loads(resp.text)
    except Exception:
        return None


def predict_bytes(raw: bytes) -> dict[str, Any]:
    try:
        image = Image.open(io.BytesIO(raw)).convert("RGB")
    except (UnidentifiedImageError, OSError):
        raise ValueError("Please upload a valid JPG, PNG, or WEBP image.")

    if image.width < 80 or image.height < 80:
        raise ValueError("Image is too small. Upload a clear leaf photo.")

    threshold = float(os.getenv("CONFIDENCE_THRESHOLD", THRESHOLD))

    # Step 1: Run PyTorch MobileNetV2 CNN
    cnn_out = run_pytorch_cnn(image)
    cnn_preds = cnn_out["top_predictions"]
    cnn_top1 = cnn_preds[0]

    # Step 2: Leaf / Extended-Crop Guard (Gemini Vision if key configured, else CLIP / threshold guard)
    guard = _run_gemini_leaf_guard(image)
    if guard is not None:
        is_leaf = bool(guard.get("is_leaf_image", False))
        is_supported = bool(guard.get("is_supported_plant", False))
        detected_obj = str(guard.get("detected_object", "Unknown"))
        guard_label = str(guard.get("matched_class_label", "UNSUPPORTED"))
        guard_conf = float(guard.get("confidence", 0.0))
        symptoms = str(guard.get("visual_symptoms", ""))

        if not is_leaf:
            return {
                "accepted": False,
                "status": "uncertain",
                "classifier_engine": "PyTorch MobileNetV2 CNN + Leaf Guard",
                "message": f"Uploaded image is not a plant leaf (detected: {detected_obj}). Please upload a clear leaf photo.",
                "detected_object": detected_obj,
                "confidence": 0.0,
            }

        if not is_supported:
            return {
                "accepted": False,
                "status": "uncertain",
                "classifier_engine": "PyTorch MobileNetV2 CNN + Leaf Guard",
                "message": (
                    f"This plant ({detected_obj}) is not in our {len(SUPPORTED_CLASSES)} supported plant classes. "
                    f"Supported plants: {', '.join(get_supported_plants())}."
                ),
                "detected_object": detected_obj,
                "confidence": 0.0,
            }

        if cnn_top1["confidence"] >= threshold:
            chosen = cnn_top1
            preds_list = cnn_preds
            engine = "PyTorch MobileNetV2 CNN"
        else:
            canon = NORM_TO_CANONICAL.get(norm_label(guard_label))
            if canon and guard_conf >= threshold:
                p, d = format_label(canon)
                chosen = {
                    "label": canon,
                    "plant": p,
                    "disease": d,
                    "confidence": round(guard_conf, 4),
                }
                preds_list = [chosen] + cnn_preds[:2]
                engine = "PyTorch MobileNetV2 CNN + Extended Crop Classifier"
            else:
                return {
                    "accepted": False,
                    "status": "uncertain",
                    "classifier_engine": "PyTorch MobileNetV2 CNN",
                    "message": (
                        f"Image could not be classified confidently (CNN guess: {cnn_top1['label']} at "
                        f"{cnn_top1['confidence'] * 100:.1f}%, required >= {threshold * 100:.0f}%)."
                    ),
                    "confidence": cnn_top1["confidence"],
                }
    else:
        # Fast local foliage sanity check (avoids slow 600 MB CLIP download on first run) + pure PyTorch CNN
        hsv = image.resize((128, 128)).convert("HSV")
        pixels = list(hsv.getdata())
        # Foliage hues in PIL HSV (0-255): green/yellow/olive/brown ~20..125 with reasonable saturation
        plant_px = sum(1 for h, s, v in pixels if 16 <= h <= 135 and s >= 30 and v >= 25)
        plant_ratio = plant_px / max(len(pixels), 1)
        if plant_ratio < 0.12:
            return {
                "accepted": False,
                "status": "uncertain",
                "classifier_engine": "PyTorch MobileNetV2 CNN",
                "message": "This does not look like a plant leaf photo. Please upload a clear leaf image.",
                "confidence": 0.0,
            }

        if cnn_top1["confidence"] < threshold or cnn_out["entropy_ratio"] > 0.80:
            return {
                "accepted": False,
                "status": "uncertain",
                "classifier_engine": "PyTorch MobileNetV2 CNN",
                "message": (
                    f"Image could not be classified confidently (CNN guess: {cnn_top1['label']} at "
                    f"{cnn_top1['confidence'] * 100:.1f}%, required >= {threshold * 100:.0f}%). "
                    "Upload a clear supported plant leaf image."
                ),
                "confidence": cnn_top1["confidence"],
            }

        chosen = cnn_top1
        preds_list = cnn_preds
        engine = "PyTorch MobileNetV2 CNN"
        symptoms = f"CNN detected visual features matching {chosen['plant']} {chosen['disease']}."

    return {
        "accepted": True,
        "status": "ok",
        "classifier_engine": engine,
        "plant": chosen["plant"],
        "disease": chosen["disease"],
        "class_name": chosen["label"],
        "confidence": chosen["confidence"],
        "visual_symptoms": symptoms,
        "prediction": {
            "plant": chosen["plant"],
            "disease": chosen["disease"],
            "class_name": chosen["label"],
            "confidence": chosen["confidence"],
            "visual_symptoms": symptoms,
            "classifier_engine": engine,
        },
        "predictions": preds_list,
    }
