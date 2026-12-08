"""Split audited class folders from data/raw/<class_name> into train/val/test."""
import random, shutil
from pathlib import Path
from backend.config import DATA_DIR

EXTS={'.jpg','.jpeg','.png','.webp','.bmp'}
SEED=42
TRAIN=.70; VAL=.15

def main():
    raw=DATA_DIR/'raw'; out=DATA_DIR/'processed'
    if not raw.exists(): raise SystemExit('Create data/raw/<class_name>/image files first. See DATASET_SETUP.md.')
    classes=[p for p in raw.iterdir() if p.is_dir()]
    if len(classes)<2: raise SystemExit('Need at least two class folders in data/raw/.')
    random.seed(SEED)
    for split in ('train','val','test'):
        dest=out/split
        if dest.exists(): shutil.rmtree(dest)
        dest.mkdir(parents=True)
    total=0
    for folder in sorted(classes):
        imgs=[p for p in folder.rglob('*') if p.is_file() and p.suffix.lower() in EXTS]
        random.shuffle(imgs)
        if len(imgs)<10:
            print(f'WARNING: {folder.name} has only {len(imgs)} images; class may generalize poorly.')
        n=len(imgs); ntr=max(1,int(n*TRAIN)); nv=max(1,int(n*VAL)) if n>=3 else 0
        if ntr+nv>=n and n>=3: ntr=max(1,n-2); nv=1
        buckets={'train':imgs[:ntr],'val':imgs[ntr:ntr+nv],'test':imgs[ntr+nv:]}
        for split,items in buckets.items():
            target=out/split/folder.name; target.mkdir(parents=True,exist_ok=True)
            for i,src in enumerate(items):
                # Prefix to avoid filename collisions from different source folders.
                shutil.copy2(src,target/f'{src.parent.name}_{i}_{src.name}')
        print(f'{folder.name}: train={len(buckets["train"])} val={len(buckets["val"])} test={len(buckets["test"])}')
        total+=n
    print(f'Prepared {total} images across {len(classes)} classes in {out}')
    print('Review split quality and duplicate leakage before training.')

if __name__=='__main__': main()
