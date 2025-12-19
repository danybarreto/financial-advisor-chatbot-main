# data-pipeline/ingest/pdf_parse.py
import os, argparse, json, pathlib, re
from pypdf import PdfReader
from pdfminer.high_level import extract_text as pdfminer_extract

TICKER_RE = re.compile(r"([A-Z]{1,5})[_\- ](20\d{2})", re.IGNORECASE)

def extract_text_pypdf(path: str) -> list[str]:
    reader = PdfReader(path)
    pages = []
    for p in reader.pages:
        pages.append(p.extract_text() or "")
    return pages

def extract_text_fallback(path: str) -> list[str]:
    txt = pdfminer_extract(path) or ""
    # split naive by formfeed if present (pdfminer returns single string)
    return [s for s in txt.split("\f")] if "\f" in txt else [txt]

def guess_meta_from_name(path: str):
    name = os.path.basename(path)
    m = TICKER_RE.search(name)
    ticker, year = None, None
    if m:
        ticker = m.group(1).upper()
        try: year = int(m.group(2))
        except: pass
    return ticker, year

def process_file(path: str, out_root: str):
    pages = []
    try:
        pages = extract_text_pypdf(path)
    except Exception:
        pages = extract_text_fallback(path)

    ticker, year = guess_meta_from_name(path)
    slug = os.path.splitext(os.path.basename(path))[0]
    out_dir = pathlib.Path(out_root) / slug
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "pages.jsonl"

    with open(out_path, "w", encoding="utf-8") as f:
        for i, text in enumerate(pages, start=1):
            rec = {
                "doc_id": slug,
                "page": i,
                "text": text.strip(),
                "meta": {
                    "ticker": ticker,
                    "year": year,
                    "source_path": path
                }
            }
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

def main(inp: str, out_root: str, max_docs: int):
    files = [str(p) for p in pathlib.Path(inp).glob("*.pdf")][:max_docs]
    print(f"[pdf_parse] Processing {len(files)} PDFs…")
    for fp in files:
        process_file(fp, out_root)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="data/raw")
    ap.add_argument("--out", default="data/interim")
    ap.add_argument("--max_docs", type=int, default=None)
    args = ap.parse_args()
    main(args.input, args.out, args.max_docs)
