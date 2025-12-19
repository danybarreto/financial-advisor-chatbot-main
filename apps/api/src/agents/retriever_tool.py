from typing import Optional, List, Dict

from langchain.tools import tool
from src.retrievers.opensearch_retriever import OpenSearchRetriever


# ---------------------------------------------------
# Lazy initialization: only one retriever per process
# ---------------------------------------------------
_retriever: Optional[OpenSearchRetriever] = None


def get_retriever() -> OpenSearchRetriever:
    """
    Returns a singleton instance of OpenSearchRetriever.
    """
    global _retriever
    if _retriever is None:
        print("⚡ Initializing OpenSearchRetriever (lazy)...")
        _retriever = OpenSearchRetriever()
    return _retriever


# ---------------------------------------------------
# TOOL: search_company_reports (UPDATED)
# ---------------------------------------------------
@tool("search_company_reports", return_direct=False)
def search_company_reports(ticker: str, year: Optional[int] = None) -> List[Dict]:
    """
    Retrieves financial-report fragments that contain REAL financial metrics
    such as revenue, net income, EPS, operating income, cash flows, etc.

    This version is optimized to retrieve accounting tables and metric-heavy
    sections of the 10-K / 10-Q.

    Returns:
    - A list of dicts containing:
        - text: trimmed financial fragment
        - source: document path
        - ticker: ticker symbol
        - year: document year
        - score: hybrid score
    """

    retr = get_retriever()

    # ==============================================================
    # HIGH-PRECISION QUERY FOR FINANCIAL METRICS
    # ==============================================================
    base_terms = (
        "consolidated statements of operations "
        "income statement "
        "net income revenue operating income "
        "consolidated statements of cash flows "
        "financial highlights financial results "
        "results of operations "
        "gross margin earnings per share eps "
        "operating expenses total assets liabilities equity "
    )

    if year:
        query = (
            f"{ticker} {year} Form 10-K "
            f"{base_terms}"
        )
    else:
        query = (
            f"{ticker} Form 10-K "
            f"{base_terms}"
        )

    # ==============================================================
    # EXECUTE HYBRID RAG SEARCH (top_k increased)
    # ==============================================================
    results = retr.hybrid_search(
        query=query,
        ticker=ticker,
        year=year,
        top_k=8,   # Increased for better recall of financial tables
    )

    if not results:
        return [{"message": f"No results found for {ticker} {year or ''}".strip()}]

    # ==============================================================
    # TRIM RESULTS (KEEP NUMERIC CONTENT)
    # ==============================================================
    max_chars = 1800  # ensure we keep full financial paragraphs
    trimmed: List[Dict] = []

    for r in results:
        text = r.get("text", "") or ""

        # Don't cut mid-number; preserve numeric content
        if len(text) > max_chars:
            text = text[:max_chars].rsplit(" ", 1)[0] + "..."

        trimmed.append(
            {
                "text": text,
                "source": r.get("source", "N/A"),
                "ticker": r.get("ticker"),
                "year": r.get("year"),
                "score": float(r.get("score", 0.0)),
            }
        )

    return trimmed
