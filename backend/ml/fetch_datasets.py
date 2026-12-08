
import hashlib
import json
import os
import re
import random
from pathlib import Path
from collections import Counter
from io import BytesIO

from dotenv import load_dotenv
from datasets import load_dataset
from huggingface_hub import get_token
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
CFG = Path(__file__).with_name("dataset_sources.json")
RAW = ROOT / "data" / "collected"
OUT = ROOT / "data" / "imagefolder"

load_dotenv(ROOT / ".env")

# HF token is optional for public datasets
token = os.getenv("HF_TOKEN") or get_token()


def safe_name(value):
    value = str(value).strip().lower()
    value = value.replace("/", "_").replace("\\", "_")
    value = re.sub(r"[^a-z0-9._ -]+", "", value)
    return re.sub(r"\s+", "_", value).strip("_")[:100] or "unknown"


def get_image(value):
    if isinstance(value, Image.Image):
        return value.convert("RGB")

    if isinstance(value, dict):
        if value.get("bytes"):
            return Image.open(BytesIO(value["bytes"])).convert("RGB")
        if value.get("path"):
            return Image.open(value["path"]).convert("RGB")

    if isinstance(value, str):
        return Image.open(value).convert("RGB")

    raise ValueError("Unsupported image feature")


def label_for(row, source):
    if source.get("plant_column") and source.get("disease_column"):
        plant = safe_name(row[source["plant_column"]])
        disease = safe_name(row[source["disease_column"]])
        return f"{plant}___{disease}"

    label = row[source["label_column"]]
    return safe_name(label)


def split_collected(seed=42):
    if OUT.exists():
        import shutil
        shutil.rmtree(OUT)

    rng = random.Random(seed)

    for class_dir in sorted(RAW.iterdir()):
        if not class_dir.is_dir():
            continue

        images = list(class_dir.glob("*.jpg"))
        rng.shuffle(images)

        n = len(images)

        if n < 3:
            print(f"[WARN] {class_dir.name}: only {n} images; skipped")
            continue

        n_test = max(1, round(n * 0.15))
        n_val = max(1, round(n * 0.15))

        groups = {
            "test": images[:n_test],
            "validation": images[n_test:n_test + n_val],
            "train": images[n_test + n_val:]
        }

        for split, paths in groups.items():
            dest = OUT / split / class_dir.name
            dest.mkdir(parents=True, exist_ok=True)

            for path in paths:
                (dest / path.name).write_bytes(path.read_bytes())

    summary = {}
    plants = set()

    for split in ("train", "validation", "test"):
        split_dir = OUT / split

        classes = (
            sorted(p.name for p in split_dir.iterdir() if p.is_dir())
            if split_dir.exists() else []
        )

        summary[split] = {
            c: len(list((split_dir / c).glob("*.jpg")))
            for c in classes
        }

        for c in classes:
            if "___" in c:
                plants.add(c.split("___", 1)[0])

    (ROOT / "data" / "dataset_summary.json").write_text(
        json.dumps({
            "plants": sorted(plants),
            "plant_count": len(plants),
            "splits": summary
        }, indent=2),
        encoding="utf-8"
    )

    print(
        f"\nPrepared {len(plants)} unique plants. "
       
    )


def main():
    cfg = json.loads(CFG.read_text(encoding="utf-8"))

    RAW.mkdir(parents=True, exist_ok=True)

    counts = Counter()
    total_saved = 0
    seen_hashes = set()

    for source in cfg["sources"]:
        if not source.get("enabled", False):
            continue

        repo = source["repo_id"]

        print(f"\n[HF] Loading dataset: {repo}")

        kwargs = {
            "path": repo,
            "token": token,
            "streaming": bool(source.get("streaming", False))
        }

        if source.get("config"):
            kwargs["name"] = source["config"]

        try:
            ds_dict = load_dataset(**kwargs)
        except Exception as e:
            print(f"[ERROR] Could not load {repo}: {e}")
            continue

        max_total = int(source.get("max_total_images", 10000))
        max_per_class = int(source.get("max_per_class", 60))

        for split in source.get("splits", list(ds_dict.keys())):

            if split not in ds_dict:
                print(
                    f"[WARN] Split {split} not found. "
                    f"Available: {list(ds_dict.keys())}"
                )
                continue

            ds = ds_dict[split]
            saved_this_source = 0

            for row_idx, row in enumerate(ds):

                if total_saved >= max_total:
                    break

                try:
                    label = label_for(row, source)

                    if counts[(repo, label)] >= max_per_class:
                        continue

                    img = get_image(
                        row[source.get("image_column", "image")]
                    )

                    if img.width < 80 or img.height < 80:
                        continue

                    buff = BytesIO()
                    img.save(buff, format="JPEG", quality=92)

                    raw = buff.getvalue()
                    digest = hashlib.sha256(raw).hexdigest()

                    if digest in seen_hashes:
                        continue

                    seen_hashes.add(digest)

                    target = RAW / label
                    target.mkdir(parents=True, exist_ok=True)

                    filename = (
                        f"{safe_name(repo)}_{row_idx}_{digest[:12]}.jpg"
                    )

                    (target / filename).write_bytes(raw)

                    counts[(repo, label)] += 1
                    total_saved += 1
                    saved_this_source += 1

                    if total_saved % 500 == 0:
                        print(
                            f"Saved {total_saved}/{max_total} images..."
                        )

                except Exception as e:
                    continue

            print(
                f"[DONE] {repo}/{split}: "
                f"saved {saved_this_source} images"
            )

            if total_saved >= max_total:
                break

    if not any(RAW.iterdir()):
        raise SystemExit(
            "No images prepared. Check dataset schema, "
            "HF access and dataset_sources.json."
        )

    split_collected()

    print(f"\nTotal unique images saved: {total_saved}")


if __name__ == "__main__":
    main()
