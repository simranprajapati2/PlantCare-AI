"""
Optional CLIP semantic gate. It is a practical guard, not a perfect leaf detector.
First request downloads the model from Hugging Face and caches it locally.
"""
from functools import lru_cache
from backend.config import CLIP_GATE_ENABLED, CLIP_MODEL_ID

@lru_cache(maxsize=1)
def _load_clip():
    from transformers import CLIPModel, CLIPProcessor
    import torch
    processor=CLIPProcessor.from_pretrained(CLIP_MODEL_ID)
    model=CLIPModel.from_pretrained(CLIP_MODEL_ID)
    model.eval()
    return processor,model

def check_leaf_image(image):
    if not CLIP_GATE_ENABLED:
        return {"accepted":True,"message":"Leaf semantic gate disabled."}
    try:
        import torch
        processor,model=_load_clip()
        prompts=["a close-up photograph of a plant leaf","a photograph of a diseased plant leaf",
                 "a photograph of a dog","a photograph of a cat","a photograph of a person",
                 "a photograph of a car","a landscape photograph","a document or screenshot"]
        inputs=processor(text=prompts,images=image,return_tensors="pt",padding=True)
        with torch.no_grad(): logits=model(**inputs).logits_per_image.softmax(dim=1)[0]
        leaf_score=float(torch.max(logits[:2]))
        nonleaf_score=float(torch.max(logits[2:]))
        accepted=leaf_score >= 0.25 and leaf_score > nonleaf_score
        return {"accepted":accepted,"leaf_score":round(leaf_score,3),
                "message":"Leaf-like image verified." if accepted else "This does not look like a plant leaf. Please upload a clear leaf photo."}
    except Exception as exc:
        # Do not silently claim validation passed if the guard cannot load.
        return {"accepted":False,"message":f"Image validation service unavailable: {exc}"}
