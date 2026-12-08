"""
Canonical list of 40+ supported plant leaf disease classes (matching knowledge_base/*.md).
"""

import re

SUPPORTED_CLASSES: list[str] = [
    # Apple
    "Apple___Apple_scab",
    "Apple___Black_rot",
    "Apple___Cedar_apple_rust",
    "Apple___healthy",
    # Banana
    "Banana___black_sigatoka",
    "Banana___yellow_sigatoka",
    "Banana___panama_disease",
    # Blueberry & Cherry
    "Blueberry___healthy",
    "Cherry_(including_sour)___Powdery_mildew",
    "Cherry_(including_sour)___healthy",
    # Corn (Maize)
    "Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot",
    "Corn_(maize)___Common_rust_",
    "Corn_(maize)___Northern_Leaf_Blight",
    "Corn_(maize)___healthy",
    # Cotton
    "Cotton___Bacterial_blight",
    "Cotton___diseased",
    "Cotton___healthy",
    # Eggplant
    "Eggplant___begomovirus",
    "Eggplant___cercospora_leaf_spot",
    "Eggplant___verticillium_wilt",
    "Eggplant___healthy",
    # Grape
    "Grape___Black_rot",
    "Grape___Esca_(Black_Measles)",
    "Grape___Leaf_blight_(Isariopsis_Leaf_Spot)",
    "Grape___healthy",
    # Orange & Peach
    "Orange___Haunglongbing_(Citrus_greening)",
    "Peach___Bacterial_spot",
    "Peach___healthy",
    # Bell Pepper
    "Pepper,_bell___Bacterial_spot",
    "Pepper,_bell___healthy",
    # Potato
    "Potato___Early_blight",
    "Potato___Late_blight",
    "Potato___healthy",
    # Raspberry & Strawberry & Squash
    "Raspberry___healthy",
    "Squash___Powdery_mildew",
    "Strawberry___Leaf_scorch",
    "Strawberry___healthy",
    # Rice
    "Rice___Bacterial_leaf_blight",
    "Rice___Brown_spot",
    "Rice___Leaf_blast",
    "Rice___leaf_scald",
    "Rice___sheath_blight",
    "Rice___healthy",
    # Soybean
    "Soybean___Bacterial_blight",
    "Soybean___Caterpillar_Semilooper_Pest",
    "Soybean___Diabrotica_speciosa",
    "Soybean___Frogeye_leaf_spot",
    "Soybean___mosaic",
    "Soybean___rust",
    "Soybean___septoria_brown_spot",
    "Soybean___healthy",
    # Tomato
    "Tomato___Bacterial_spot",
    "Tomato___Early_blight",
    "Tomato___Late_blight",
    "Tomato___Leaf_Mold",
    "Tomato___Septoria_leaf_spot",
    "Tomato___Spider_mites Two-spotted_spider_mite",
    "Tomato___Target_Spot",
    "Tomato___Tomato_Yellow_Leaf_Curl_Virus",
    "Tomato___Tomato_mosaic_virus",
    "Tomato___spotted_wilt_virus",
    "Tomato___healthy",
    # Wheat
    "Wheat___Yellow_Rust",
]


def normalize_label(label: str) -> str:
    return re.sub(r"[^a-z0-9_]+", "_", label.strip().lower()).strip("_")


NORMALIZED_TO_CANONICAL: dict[str, str] = {
    normalize_label(cls): cls for cls in SUPPORTED_CLASSES
}


def format_class_label(raw_label: str) -> tuple[str, str]:
    if "___" in raw_label:
        plant, disease = raw_label.split("___", 1)
    elif "_" in raw_label:
        plant, disease = raw_label.split("_", 1)
    else:
        plant, disease = raw_label, "Unknown Condition"
    return plant.replace("_", " ").strip().title(), disease.replace("_", " ").strip().title()


def get_supported_plants() -> list[str]:
    return sorted({format_class_label(cls)[0] for cls in SUPPORTED_CLASSES})
