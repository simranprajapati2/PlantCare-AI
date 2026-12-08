"""
import json
import os
from pathlib import Path

from dotenv import load_dotenv
import torch
from torch import nn
from torch.utils.data import DataLoader
from torchvision import datasets, transforms, models
from sklearn.metrics import classification_report, accuracy_score

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")

DATA = ROOT / "data" / "imagefolder"
MODEL_DIR = Path(__file__).resolve().parents[1] / "models"
MODEL_DIR.mkdir(parents=True, exist_ok=True)

IMG = int(os.getenv("IMG_SIZE", 96))
BATCH = int(os.getenv("BATCH_SIZE", 4))
EPOCHS = int(os.getenv("EPOCHS", 3))
LR = float(os.getenv("LEARNING_RATE", 0.0003))

DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")

# Reduce CPU thread usage for laptops
torch.set_num_threads(2)


def main():

    print("Device:", DEVICE)
    print("Image size:", IMG)
    print("Batch size:", BATCH)
    print("Epochs:", EPOCHS)

    train_dir = DATA / "train"
    val_dir = DATA / "validation"
    test_dir = DATA / "test"

    if not train_dir.exists() or not any(train_dir.iterdir()):
        raise SystemExit(
            "No training images. Run fetch_datasets.py first."
        )

    train_tf = transforms.Compose([
        transforms.Resize((IMG, IMG)),
        transforms.RandomHorizontalFlip(),
        transforms.RandomRotation(10),
        transforms.ToTensor(),
        transforms.Normalize(
            [0.485, 0.456, 0.406],
            [0.229, 0.224, 0.225]
        )
    ])

    eval_tf = transforms.Compose([
        transforms.Resize((IMG, IMG)),
        transforms.ToTensor(),
        transforms.Normalize(
            [0.485, 0.456, 0.406],
            [0.229, 0.224, 0.225]
        )
    ])

    train_ds = datasets.ImageFolder(
        train_dir,
        transform=train_tf
    )

    classes = train_ds.classes

    if len(classes) < 2:
        raise SystemExit("Need at least two classes.")

    print("Number of classes:", len(classes))
    print("Training images:", len(train_ds))

    val_ds = None
    test_ds = None

    if val_dir.exists() and any(val_dir.iterdir()):
        temp = datasets.ImageFolder(val_dir, transform=eval_tf)

        if temp.classes == classes:
            val_ds = temp
        else:
            print("[WARN] Validation classes differ. Skipping validation.")

    if test_dir.exists() and any(test_dir.iterdir()):
        temp = datasets.ImageFolder(test_dir, transform=eval_tf)

        if temp.classes == classes:
            test_ds = temp
        else:
            print("[WARN] Test classes differ. Skipping test evaluation.")

    train_loader = DataLoader(
        train_ds,
        batch_size=BATCH,
        shuffle=True,
        num_workers=0
    )

    val_loader = (
        DataLoader(val_ds, batch_size=BATCH, shuffle=False, num_workers=0)
        if val_ds else None
    )

    # Load pretrained MobileNetV3 Small
    print("\nLoading MobileNetV3 Small...")

    weights = models.MobileNet_V3_Small_Weights.DEFAULT
    model = models.mobilenet_v3_small(weights=weights)

    # Freeze feature extractor to reduce memory and training time
    for parameter in model.features.parameters():
        parameter.requires_grad = False

    # Replace final classification layer
    model.classifier[3] = nn.Linear(
        model.classifier[3].in_features,
        len(classes)
    )

    model.to(DEVICE)

    criterion = nn.CrossEntropyLoss()

    # Train only the classifier
    optimizer = torch.optim.AdamW(
        model.classifier.parameters(),
        lr=LR
    )

    best_loss = float("inf")
    best_path = MODEL_DIR / "best_temp.pth"

    print("\nStarting lightweight training...\n")

    for epoch in range(EPOCHS):

        model.train()

        # Keep frozen feature extractor in evaluation mode
        model.features.eval()

        total = 0
        correct = 0
        loss_sum = 0

        for x, y in train_loader:

            x = x.to(DEVICE)
            y = y.to(DEVICE)

            optimizer.zero_grad()

            logits = model(x)
            loss = criterion(logits, y)

            loss.backward()
            optimizer.step()

            loss_sum += loss.item() * len(y)
            total += len(y)
            correct += (logits.argmax(1) == y).sum().item()

        train_loss = loss_sum / max(total, 1)
        train_acc = correct / max(total, 1)

        val_loss = train_loss

        if val_loader:

            model.eval()

            val_total = 0
            val_loss_sum = 0

            with torch.no_grad():

                for x, y in val_loader:

                    x = x.to(DEVICE)
                    y = y.to(DEVICE)

                    logits = model(x)
                    loss = criterion(logits, y)

                    val_loss_sum += loss.item() * len(y)
                    val_total += len(y)

            val_loss = val_loss_sum / max(val_total, 1)

        print(
            f"Epoch {epoch + 1}/{EPOCHS} | "
            f"Train Loss: {train_loss:.4f} | "
            f"Train Accuracy: {train_acc:.4f} | "
            f"Validation Loss: {val_loss:.4f}"
        )

        # Save best weights on disk instead of copying model in RAM
        if val_loss < best_loss:
            best_loss = val_loss
            torch.save(model.state_dict(), best_path)

    # Load best saved weights
    if best_path.exists():
        state = torch.load(best_path, map_location=DEVICE, weights_only=True)
        model.load_state_dict(state)
        best_path.unlink()

    model_path = MODEL_DIR / "plantcare_mobilenet.pth"

    torch.save(
        {
            "state_dict": model.state_dict(),
            "classes": classes,
            "img_size": IMG
        },
        model_path
    )

    (MODEL_DIR / "classes.json").write_text(
        json.dumps(classes, indent=2),
        encoding="utf-8"
    )

    print("\nModel saved successfully!")
    print("Model path:", model_path)
    print("Total classes:", len(classes))

    # Test evaluation
    if test_ds:

        print("\nEvaluating test dataset...")

        test_loader = DataLoader(
            test_ds,
            batch_size=BATCH,
            shuffle=False,
            num_workers=0
        )

        model.eval()
        ys = []
        predictions = []

        with torch.no_grad():

            for x, y in test_loader:

                x = x.to(DEVICE)

                logits = model(x)
                pred = logits.argmax(1).cpu().tolist()

                predictions.extend(pred)
                ys.extend(y.tolist())

        print(
            "\nTest Accuracy:",
            accuracy_score(ys, predictions)
        )

        print(
            classification_report(
                ys,
                predictions,
                labels=list(range(len(classes))),
                target_names=classes,
                zero_division=0
            )
        )

    print("\nTraining completed!")


if __name__ == "__main__":
    main()
"""
import base64
import io
import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path

from PIL import Image, UnidentifiedImageError
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")

MODEL_PATH = Path(__file__).resolve().parents[1] / "models" / "plantcare_mobilenet.pth"
THRESHOLD = float(os.getenv("CONFIDENCE_THRESHOLD", 0.60))

DEFAULT_CLASSES = [
    "apple___apple_scab", "apple___black_rot", "apple___cedar_apple_rust",
    "apple___frog_eye_leaf_spot", "apple___healthy",
    "banana___black_sigatoka", "banana___panama_disease", "banana___yellow_sigatoka",
    "blueberry___healthy", "cherry___healthy", "cherry___powdery_mildew",
    "corn___cercospora_leaf_spot", "corn___common_rust", "corn___healthy",
    "corn___northern_leaf_blight", "cotton___diseased", "cotton___healthy",
    "eggplant___begomovirus", "eggplant___cercospora_leaf_spot",
    "eggplant___healthy", "eggplant___verticillium_wilt",
    "grape___black_rot", "grape___esca", "grape___healthy", "grape___leaf_blight",
    "orange___haunglongbing", "peach___bacterial_spot", "peach___healthy",
    "pepper_bell___bacterial_spot", "pepper_bell___healthy",
    "potato___early_blight", "potato___healthy", "potato___late_blight",
    "raspberry___healthy", "rice___bacterial_leaf_blight", "rice___brown_spot",
    "rice___healthy", "rice___leaf_blast", "rice___leaf_scald", "rice___sheath_blight",
    "soybean___caterpillar_semilooper_pest", "soybean___frog_leaf_eye",
    "soybean___healthy", "soybean___mosaic", "soybean___rust",
    "soybean___septoria_brown_spot",
    "squash___powdery_mildew", "strawberry___healthy", "strawberry___leaf_scorch",
    "tomato___bacterial_spot", "tomato___early_blight", "tomato___healthy",
    "tomato___late_blight", "tomato___leaf_mold", "tomato___septoria_leaf_spot",
    "tomato___spider_mites", "tomato___spotted_wilt_virus", "tomato___target_spot",
    "tomato___tomato_mosaic_virus", "tomato___tomato_yellow_leaf_curl_virus",
    "wheat___yellow_rust",
]

_classes = None
_norm_map = None


def _norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.strip().lower()).strip("_")


def load_model():
    global _classes, _norm_map
    if _classes is not None:
        return

    loaded = None
    if MODEL_PATH.exists():
        try:
            import torch
            ckpt = torch.load(MODEL_PATH, map_location="cpu", weights_only=False)
            if isinstance(ckpt, dict) and "classes" in ckpt:
                loaded = [c for c in ckpt["classes"] if not str(c).startswith("Unmapped___")]
        except Exception:
            loaded = None

    _classes = loaded if loaded else DEFAULT_CLASSES
    _norm_map = {_norm(c): c for c in _classes}


def _call_gemini_vision(image: Image.Image) -> dict:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY missing in .env file.")
    model_name = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()

    img = image.copy()
    img.thumbnail((1024, 1024))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=90)
    img_b64 = base64.b64encode(buf.getvalue()).decode("utf-8")

    classes_list = "\n".join(f"- {c}" for c in _classes)
    prompt = (
        "You are an expert plant pathologist. Inspect this image and return ONLY valid JSON with keys:\n"
        '{"is_leaf_image": boolean, "is_supported_plant": boolean, "detected_object": string, '
        '"class_name": string, "confidence": number}\n\n'
        "Rules:\n"
        "1. If the image is NOT a plant leaf (e.g. cat, dog, person, object, screenshot), set "
        'is_leaf_image=false, is_supported_plant=false, class_name="UNSUPPORTED".\n'
        "2. If it is a plant leaf NOT matching any class in the list below, set "
        'is_supported_plant=false, class_name="UNSUPPORTED".\n'
        "3. Otherwise pick the SINGLE exact class_name from this list:\n"
        f"{classes_list}\n"
        "4. confidence must be between 0.0 and 1.0."
    )

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"
    payload = {
        "contents": [{
            "parts": [
                {"text": prompt},
                {"inline_data": {"mime_type": "image/jpeg", "data": img_b64}},
            ]
        }],
        "generationConfig": {
            "temperature": 0.1,
            "responseMimeType": "application/json",
        },
    }

    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=45) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        detail = err.read().decode("utf-8", errors="ignore")
        raise RuntimeError(f"Gemini Vision API error ({err.code}): {detail}") from err

    raw_text = body["candidates"][0]["content"]["parts"][0]["text"]
    return json.loads(raw_text)


def predict_bytes(raw):
    load_model()
    try:
        image = Image.open(io.BytesIO(raw)).convert("RGB")
    except (UnidentifiedImageError, OSError):
        raise ValueError("Please upload a valid JPG, PNG or WEBP image.")
    if image.width < 80 or image.height < 80:
        raise ValueError("Image is too small. Upload a clear leaf photo.")

    result = _call_gemini_vision(image)
    is_leaf = bool(result.get("is_leaf_image", False))
    is_supported = bool(result.get("is_supported_plant", False))
    detected_obj = str(result.get("detected_object", "Unknown"))
    conf = float(result.get("confidence", 0.0))
    raw_label = str(result.get("class_name", "UNSUPPORTED"))
    matched_label = _norm_map.get(_norm(raw_label))

    if not is_leaf:
        return {
            "accepted": False,
            "message": f"Uploaded image is not a plant leaf (detected: {detected_obj}). Please upload a clear leaf image.",
            "confidence": round(conf, 4),
        }

    if not is_supported or matched_label is None:
        return {
            "accepted": False,
            "message": f"This plant/image ({detected_obj}) is not in our supported plant classes. Please upload a supported leaf image.",
            "confidence": round(conf, 4),
        }

    if conf < THRESHOLD:
        return {
            "accepted": False,
            "message": (
                f"Image could not be classified confidently "
                f"(best guess: {matched_label} at {conf * 100:.1f}%, required >= {THRESHOLD * 100:.0f}%). "
                "Upload a clear supported leaf image."
            ),
            "confidence": round(conf, 4),
        }

    if "___" not in matched_label:
        return {
            "accepted": False,
            "message": f"This label ({matched_label}) is not mapped to a known plant. Please try another supported leaf image.",
            "confidence": round(conf, 4),
        }

    plant, disease = matched_label.split("___", 1)
    return {
        "accepted": True,
        "plant": plant.replace("_", " ").title(),
        "disease": disease.replace("_", " ").title(),
        "class_name": matched_label,
        "confidence": round(conf, 4),
    }