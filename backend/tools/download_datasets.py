"""
Download datasets directly on the local machine.
Kaggle: configure ~/.kaggle/kaggle.json or KAGGLE_USERNAME/KAGGLE_KEY in .env.
Hugging Face: HF_TOKEN only needed for gated/private datasets.
After download, manually arrange/verify folders as described in DATASET_SETUP.md.
"""
import os, argparse
from pathlib import Path
from dotenv import load_dotenv
ROOT=Path(__file__).resolve().parents[2]
load_dotenv(ROOT/".env")
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--kaggle",help="Kaggle dataset slug, e.g. owner/dataset-name")
    p.add_argument("--hf",help="Hugging Face dataset repo ID, e.g. org/dataset")
    args=p.parse_args()
    out=ROOT/"data"/"downloads";out.mkdir(parents=True,exist_ok=True)
    if args.kaggle:
        import kagglehub
        path=kagglehub.dataset_download(args.kaggle)
        print("Kaggle dataset downloaded to:",path)
    if args.hf:
        from huggingface_hub import snapshot_download
        path=snapshot_download(repo_id=args.hf,repo_type="dataset",token=os.getenv("HF_TOKEN") or None,local_dir=str(out/args.hf.replace("/","__")))
        print("Hugging Face dataset downloaded to:",path)
    if not args.kaggle and not args.hf: p.error("Pass --kaggle owner/slug and/or --hf org/repo")
if __name__=="__main__":main()
