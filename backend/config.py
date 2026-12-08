from pathlib import Path
import os
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

DATA_DIR = ROOT / "data"
TRAIN_DIR = DATA_DIR / "processed" / "train"
VAL_DIR = DATA_DIR / "processed" / "val"
TEST_DIR = DATA_DIR / "processed" / "test"
MODEL_DIR = ROOT / "models"
MODEL_PATH = MODEL_DIR / "plantcare_efficientnet_b0.pth"
CLASS_NAMES_PATH = MODEL_DIR / "class_names.json"
KNOWLEDGE_DIR = ROOT / "knowledge_base"

DEVICE = "cpu"  # This starter is configured for local CPU training/inference.
IMAGE_SIZE = int(os.getenv("IMAGE_SIZE", "224"))
BATCH_SIZE = int(os.getenv("BATCH_SIZE", "8"))
EPOCHS = int(os.getenv("EPOCHS", "12"))
LEARNING_RATE = float(os.getenv("LEARNING_RATE", "0.0003"))
MIN_CONFIDENCE = float(os.getenv("MIN_CONFIDENCE", "0.60"))
CLIP_GATE_ENABLED = os.getenv("CLIP_GATE_ENABLED", "true").lower() == "true"
CLIP_MODEL_ID = os.getenv("CLIP_MODEL_ID", "openai/clip-vit-base-patch32")
