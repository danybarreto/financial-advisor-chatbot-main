from sentence_transformers import SentenceTransformer
import json, pathlib, tqdm, torch, argparse

def main(model_name: str, chunk_path: str, out_path: str):
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    print(f"🧠 Using device: {device} | model: {model_name}")

    model = SentenceTransformer(model_name, device=device)
    pathlib.Path(out_path).parent.mkdir(parents=True, exist_ok=True)

    with open(chunk_path, "r", encoding="utf-8") as fin, open(out_path, "w", encoding="utf-8") as fout:
        for line in tqdm.tqdm(fin, desc="Generating embeddings"):
            obj = json.loads(line)
            vec = model.encode(obj["text"], normalize_embeddings=True).tolist()
            obj["vector"] = vec
            fout.write(json.dumps(obj, ensure_ascii=False) + "\n")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="BAAI/bge-large-en-v1.5",
                    help="Sentence-Transformer model (e.g. bge-large-en-v1.5 or bge-small-en-v1.5)")
    ap.add_argument("--inp", default="data/processed/chunks.jsonl")
    ap.add_argument("--out", default="data/processed/chunks_with_vecs.jsonl")
    args = ap.parse_args()
    main(args.model, args.inp, args.out)
