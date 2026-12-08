import json, torch
from PIL import Image
from torchvision import transforms
from backend.config import MODEL_PATH, CLASS_NAMES_PATH, IMAGE_SIZE, DEVICE
from backend.ml.model import build_model

_model=None; _classes=None
def load_classifier():
    global _model,_classes
    if _model is None:
        if not MODEL_PATH.exists() or not CLASS_NAMES_PATH.exists():
            raise RuntimeError("Trained model missing. Complete dataset setup and run: python -m backend.ml.train")
        _classes=json.loads(CLASS_NAMES_PATH.read_text(encoding="utf-8"))
        ckpt=torch.load(MODEL_PATH,map_location=DEVICE,weights_only=False)
        _model=build_model(len(_classes)); _model.load_state_dict(ckpt["state_dict"]); _model.to(DEVICE).eval()
    return _model,_classes

def predict_image(image: Image.Image, top_k=3):
    model,classes=load_classifier()
    tf=transforms.Compose([transforms.Resize((IMAGE_SIZE,IMAGE_SIZE)),transforms.ToTensor(),
        transforms.Normalize([.485,.456,.406],[.229,.224,.225])])
    x=tf(image.convert("RGB")).unsqueeze(0).to(DEVICE)
    with torch.no_grad():
        probs=torch.softmax(model(x),dim=1)[0]
    values,indices=torch.topk(probs,min(top_k,len(classes)))
    results=[]
    for score,idx in zip(values.tolist(),indices.tolist()):
        raw=classes[idx]
        parts=raw.replace("___","__").split("__",1)
        plant=parts[0].replace("_"," ").title()
        disease=parts[1].replace("_"," ").title() if len(parts)>1 else "Unknown"
        results.append({"label":raw,"plant":plant,"disease":disease,"confidence":round(score,4)})
    return results
