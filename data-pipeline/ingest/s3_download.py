# data-pipeline/ingest/s3_download.py
import os, argparse, pathlib
import boto3
from botocore.config import Config
from tqdm import tqdm

from dotenv import load_dotenv
load_dotenv()

def main(limit:int):
    bucket = os.getenv("AWS_S3_BUCKET", "anyoneai-datasets")
    prefix = os.getenv("AWS_S3_PREFIX", "nasdaq_annual_reports/")
    out_dir = pathlib.Path("data/raw"); out_dir.mkdir(parents=True, exist_ok=True)

    s3 = boto3.client("s3", config=Config(signature_version="s3v4"))
    paginator = s3.get_paginator("list_objects_v2")
    keys = []
    for page in paginator.paginate(Bucket=bucket, Prefix=prefix):
        for obj in page.get("Contents", []):
            k = obj["Key"]
            if k.lower().endswith(".pdf"):
                keys.append(k)
            if len(keys) >= limit:
                break
        if len(keys) >= limit:
            break

    print(f"[s3_download] Will download {len(keys)} files…")
    for k in tqdm(keys):
        fn = k.split("/")[-1]
        dest = out_dir / fn
        if dest.exists(): 
            continue
        s3.download_file(bucket, k, str(dest))

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=10)
    args = ap.parse_args()
    main(args.limit)
