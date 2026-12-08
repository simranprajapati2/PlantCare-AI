import json, torch
from sklearn.metrics import classification_report, confusion_matrix, accuracy_score
from torch.utils.data import DataLoader
from torchvision import datasets, transforms
from backend.config import TEST_DIR, MODEL_PATH, CLASS_NAMES_PATH, IMAGE_SIZE, BATCH_SIZE, DEVICE
from backend.ml.model import build_model

def main():
    if not TEST_DIR.exists(): raise SystemExit("Create data/processed/test/<class_name>/ folders first.")
    classes=json.loads(CLASS_NAMES_PATH.read_text(encoding="utf-8"))
    ds=datasets.ImageFolder(TEST_DIR, transform=transforms.Compose([
        transforms.Resize((IMAGE_SIZE,IMAGE_SIZE)), transforms.ToTensor(),
        transforms.Normalize([.485,.456,.406],[.229,.224,.225])]))
    if ds.classes != classes: raise SystemExit("Test class folders do not match trained classes.")
    loader=DataLoader(ds,batch_size=BATCH_SIZE,shuffle=False,num_workers=0)
    model=build_model(len(classes)); ckpt=torch.load(MODEL_PATH,map_location=DEVICE,weights_only=False)
    model.load_state_dict(ckpt["state_dict"]); model.eval()
    ys=[]; ps=[]
    with torch.no_grad():
        for x,y in loader:
            p=model(x.to(DEVICE)).argmax(1).cpu().tolist(); ps.extend(p); ys.extend(y.tolist())
    print("Test accuracy:", round(accuracy_score(ys,ps),4))
    print(classification_report(ys,ps,target_names=classes,zero_division=0))
    print("Confusion matrix:\n",confusion_matrix(ys,ps))
if __name__=="__main__": main()
