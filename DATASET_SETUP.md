pip install -r backend/requirements.txt# Dataset setup: target 40+ plant species AND many disease classes

## Important reality check
The old ZIP's supported_classes.py lists 63 labels across 19 plant species, not 40 plant species. This project does not invent 40 plant species: the trained model can only predict classes that exist in the training folders and have sufficient clean images.

## 1. Download datasets locally from VS Code terminal
Kaggle dataset slug is the part after kaggle.com/datasets/.
```powershell
python -m backend.tools.download_datasets --kaggle OWNER/DATASET-SLUG
```
Hugging Face dataset repo:
```powershell
python -m backend.tools.download_datasets --hf ORGANIZATION/DATASET-REPO
```
Both:
```powershell
python -m backend.tools.download_datasets --kaggle OWNER/DATASET-SLUG --hf ORGANIZATION/DATASET-REPO
```
Dataset layouts vary. The downloader does not automatically merge unknown dataset schemas.

## 2. Arrange and inspect data
First combine your verified images into `data/raw/<class_name>/` folders (one folder per disease/healthy class). Then run `python -m backend.ml.prepare_dataset` to create the split automatically. The script uses a random 70/15/15 split; inspect it for duplicates/source leakage. You can also create the exact torchvision ImageFolder layout manually. Folder name is the exact class label:
```text
data/processed/
  train/
    Apple___Apple_scab/
      image001.jpg
    Apple___healthy/
      image002.jpg
    Mango___Anthracnose/
      image003.jpg
  val/
    Apple___Apple_scab/
    Apple___healthy/
    Mango___Anthracnose/
  test/
    Apple___Apple_scab/
    Apple___healthy/
    Mango___Anthracnose/
```
Create identical class-folder names in train, val, and test. Recommended split: 70% train, 15% validation, 15% test. Split by original source/plant where possible to avoid near-duplicate leakage. Keep test images out of training and tuning.

## 3. Data quality rules
- Confirm labels with reliable source documentation.
- Remove corrupt files and exact/near duplicates.
- Check that each class has enough independent images; aim for hundreds per class where feasible.
- Avoid mixing leaf, whole-plant, fruit, soil, and background images under one leaf class.
- Keep field images and different lighting/backgrounds in validation/test, not only clean studio images.
- Do not merge classes just because their names look similar.
- For 40+ plant species, ensure each species has at least one valid disease/healthy class and adequate training data.
- Keep a spreadsheet of source dataset, license, class mapping and image counts.

## 4. Split, train and evaluate
```powershell
python -m backend.ml.prepare_dataset
python -m backend.ml.train
python -m backend.ml.evaluate
```
Training runs locally on CPU and can take a long time. For an 8 GB RAM machine, start with a small dataset subset and batch size 4 or 8. Do not promise a target accuracy before evaluating a separate test set.
