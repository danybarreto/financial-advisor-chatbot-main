# data-pipeline/ingest/chunk_text.py
import os, argparse, json, pathlib, math
from tqdm import tqdm

def tokenize_len(s: str) -> int:
    
    return len(s.split())

def main(inp_root: str, out_path: str, chunk_size: int, overlap: int):
    # Iterate through all pages.jsonl files
    doc_dirs = [p for p in pathlib.Path(inp_root).glob("*") if p.is_dir()]
    chunks = []
    for d in tqdm(doc_dirs, desc="Docs"):
        pages = []
        pages_path = d / "pages.jsonl"
        if not pages_path.exists(): 
            continue
        with open(pages_path, "r", encoding="utf-8") as f:
            for line in f:
                pages.append(json.loads(line))

        # Slide window on pages
        buf, tok_count = [], 0
        page_start = None
        for rec in pages:
            txt = rec["text"]
            if not txt:
                continue
            t = tokenize_len(txt)
            if not buf:
                page_start = rec["page"]
            buf.append(rec)
            tok_count += t

            if tok_count >= chunk_size:
                text = "\n".join(b["text"] for b in buf)
                chunk = {
                    "chunk_id": f"{rec['doc_id']}-{page_start}-{rec['page']}",
                    "text": text,
                    "meta": {
                        "ticker": rec["meta"]["ticker"],
                        "year": rec["meta"]["year"],
                        "page_start": page_start,
                        "page_end": rec["page"],
                        "source_path": rec["meta"]["source_path"],
                        "doc_id": rec["doc_id"]
                    }
                }
                chunks.append(chunk)

                # overlap: preserves the approximate overlap token tail.
                # simplification: preserves ~N pages until the overlap is approximated.
                tail = []
                tail_tokens = 0
                for b in reversed(buf):
                    tail.append(b)
                    tail_tokens += tokenize_len(b["text"])
                    if tail_tokens >= overlap:
                        break
                buf = list(reversed(tail))
                tok_count = sum(tokenize_len(b["text"]) for b in buf)
                page_start = buf[0]["page"] if buf else None

        # flush final 
        if buf:
            text = "\n".join(b["text"] for b in buf)
            end_page = buf[-1]["page"]
            chunk = {
                "chunk_id": f"{pages[0]['doc_id']}-{page_start}-{end_page}" if page_start else f"{pages[0]['doc_id']}-end",
                "text": text,
                "meta": {
                    "ticker": buf[0]["meta"]["ticker"],
                    "year": buf[0]["meta"]["year"],
                    "page_start": page_start or buf[0]["page"],
                    "page_end": end_page,
                    "source_path": buf[0]["meta"]["source_path"],
                    "doc_id": buf[0]["doc_id"]
                }
            }
            chunks.append(chunk)

    pathlib.Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        for c in chunks:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")

    # Quick metrics
    n_docs = len(doc_dirs)
    n_chunks = len(chunks)
    avg_len = sum(len(c["text"]) for c in chunks)/max(1, n_chunks)
    print(f"[chunk_text] docs={n_docs} chunks={n_chunks} avg_chars={int(avg_len)}")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="data/interim")
    ap.add_argument("--out", default="data/processed/chunks.jsonl")
    ap.add_argument("--chunk_size", type=int, default=1000)
    ap.add_argument("--overlap", type=int, default=150)
    args = ap.parse_args()
    main(args.input, args.out, args.chunk_size, args.overlap)
