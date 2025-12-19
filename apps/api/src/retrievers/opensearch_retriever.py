import logging
import os
import hashlib
from typing import List, Optional, Dict, Any

from dotenv import load_dotenv
from opensearchpy import OpenSearch
from sentence_transformers import SentenceTransformer

load_dotenv()

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


class OpenSearchRetriever:
    """
    Hybrid retriever for the `nasdaq_rag` index.

    - Performs KNN search on a knn_vector field.
    - Performs BM25 search on the `text` field.
    - Applies ticker/year filters (partly at query-time, partly in Python).
    - Combines both scores into a single hybrid score.
    """

    def __init__(
        self,
        index_name: Optional[str] = None,
        model_name: Optional[str] = None,
        knn_weight: float = 0.6,
    ):
        # --------------------- OpenSearch config ---------------------
        self.index_name = index_name or os.getenv("OS_INDEX", "nasdaq_rag")

        host = os.getenv("OS_HOST", os.getenv("OPENSEARCH_HOST", "opensearch"))
        port = int(os.getenv("OS_PORT", os.getenv("OPENSEARCH_PORT", "9200")))

        use_ssl = (
            os.getenv("OS_USE_SSL", os.getenv("OPENSEARCH_USE_SSL", "false"))
            .lower()
            == "true"
        )

        user = os.getenv("OS_USER", os.getenv("OPENSEARCH_USER", "admin"))
        password = os.getenv(
            "OS_PASSWORD", os.getenv("OPENSEARCH_PASSWORD", "OpenSearch2024!")
        )

        auth = (user, password) if use_ssl else None

        logger.info(
            f"[OSRetriever] Connecting to OpenSearch host={host} port={port} "
            f"use_ssl={use_ssl} auth={'yes' if auth else 'no'}"
        )

        try:
            self.client = OpenSearch(
                hosts=[{"host": host, "port": port}],
                http_auth=auth,
                use_ssl=use_ssl,
                verify_certs=use_ssl,
                ssl_assert_hostname=False,
                ssl_show_warn=False,
            )
            info = self.client.info()
            logger.info(
                f"[OSRetriever] Connected to cluster={info['cluster_name']} "
                f"version={info['version']['number']}"
            )
        except Exception as e:
            logger.error(f"[OSRetriever] Error connecting to OpenSearch: {e}")
            raise

        # --------------------- Embedding model ---------------------
        self.model_name = model_name or os.getenv(
            "EMBED_MODEL", "BAAI/bge-large-en-v1.5"
        )
        logger.info(f"[OSRetriever] Loading embedding model: {self.model_name}")
        self.model = SentenceTransformer(self.model_name)
        self.vector_dim = self.model.get_sentence_embedding_dimension()
        logger.info(
            f"[OSRetriever] Model loaded. Embedding dim = {self.vector_dim}D"
        )

        # Hybrid search hyperparameters
        self.knn_weight = float(os.getenv("HYBRID_KNN_WEIGHT", knn_weight))
        self.embedding_cache: Dict[str, List[float]] = {}

    # ------------------------------------------------------------------
    # Embeddings with a small in-memory cache
    # ------------------------------------------------------------------
    def embed_text(self, text: str) -> List[float]:
        key = hashlib.md5(text.strip().lower().encode("utf-8")).hexdigest()
        if key in self.embedding_cache:
            return self.embedding_cache[key]

        vec = self.model.encode(text, normalize_embeddings=True).tolist()
        if len(self.embedding_cache) < 200:
            self.embedding_cache[key] = vec
        return vec

    # ------------------------------------------------------------------
    # Ticker / year filters (post-filtering on hits)
    # ------------------------------------------------------------------
    @staticmethod
    def _apply_filters(
        hits: List[Dict[str, Any]],
        ticker: Optional[str],
        year: Optional[int],
    ) -> List[Dict[str, Any]]:
        if not ticker and not year:
            return hits

        filtered: List[Dict[str, Any]] = []
        ticker_norm = ticker.lower() if ticker else None
        year_int = int(year) if year is not None else None

        for h in hits:
            src = h.get("_source", {})
            t = (src.get("ticker") or "").lower()
            y = src.get("year")

            if ticker_norm and t != ticker_norm:
                continue
            if year_int is not None and y != year_int:
                continue

            filtered.append(h)
        return filtered

    # ------------------------------------------------------------------
    # Pure KNN search (filters applied in Python after search)
    # ------------------------------------------------------------------
    def _knn_search(
        self,
        query_vector: List[float],
        ticker: Optional[str],
        year: Optional[int],
        top_k: int,
        num_candidates: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        if num_candidates is None:
            num_candidates = max(top_k * 5, top_k)

        body = {
            "size": num_candidates,
            "query": {
                "knn": {
                    "vector": {
                        "vector": query_vector,
                        "k": num_candidates,
                        "num_candidates": num_candidates,
                    }
                }
            },
            "_source": ["text", "source", "ticker", "year", "page"],
        }

        res = self.client.search(index=self.index_name, body=body)
        hits = res.get("hits", {}).get("hits", [])
        hits = self._apply_filters(hits, ticker, year)
        return hits[:top_k]

    # ------------------------------------------------------------------
    # Pure BM25 search (with native filters)
    # ------------------------------------------------------------------
    def _bm25_search(
        self,
        query: str,
        ticker: Optional[str],
        year: Optional[int],
        top_k: int,
    ) -> List[Dict[str, Any]]:
        filters: List[Dict[str, Any]] = []

        if ticker:
            t = ticker.strip()
            filters.append(
                {
                    "bool": {
                        "should": [
                            {"term": {"ticker": t}},
                            {"term": {"ticker": t.upper()}},
                            {"term": {"ticker": t.lower()}},
                        ],
                        "minimum_should_match": 1,
                    }
                }
            )

        if year:
            try:
                filters.append({"term": {"year": int(year)}})
            except ValueError:
                logger.warning(f"[OSRetriever] Invalid year filter: {year}")

        body: Dict[str, Any] = {
            "size": top_k,
            "query": {
                "bool": {
                    "must": [{"match": {"text": {"query": query}}}],
                    "filter": filters,
                }
            },
            "_source": ["text", "source", "ticker", "year", "page"],
        }

        res = self.client.search(index=self.index_name, body=body)
        return res.get("hits", {}).get("hits", [])

    # ------------------------------------------------------------------
    # Hybrid KNN + BM25 with re-ranking
    # ------------------------------------------------------------------
    def hybrid_search(
        self,
        query: str,
        ticker: Optional[str] = None,
        year: Optional[int] = None,
        top_k: int = 5,
    ) -> List[Dict[str, Any]]:
        logger.info(
            f"[OSRetriever] hybrid_search query='{query}' ticker={ticker} year={year}"
        )

        # 1) Embedding
        try:
            query_vector = self.embed_text(query)
        except Exception as e:
            logger.error(f"[OSRetriever] Error generating embedding: {e}")
            query_vector = None

        knn_hits: List[Dict[str, Any]] = []
        bm25_hits: List[Dict[str, Any]] = []

        # 2) KNN search
        if query_vector is not None:
            try:
                knn_hits = self._knn_search(
                    query_vector=query_vector,
                    ticker=ticker,
                    year=year,
                    top_k=top_k,
                )
                logger.info(f"[OSRetriever] KNN hits: {len(knn_hits)}")
            except Exception as e:
                logger.error(f"[OSRetriever] KNN search failed: {e}")

        # 3) BM25 search
        try:
            bm25_hits = self._bm25_search(
                query=query,
                ticker=ticker,
                year=year,
                top_k=top_k,
            )
            logger.info(f"[OSRetriever] BM25 hits: {len(bm25_hits)}")
        except Exception as e:
            logger.error(f"[OSRetriever] BM25 search failed: {e}")

        # 4) If both fail → return empty
        if not knn_hits and not bm25_hits:
            logger.warning("[OSRetriever] No results from KNN nor BM25")
            return []

        # 5) Merge results by document ID
        combined: Dict[str, Dict[str, Any]] = {}

        for h in knn_hits:
            _id = h["_id"]
            combined[_id] = {
                "hit": h,
                "knn_score": float(h.get("_score", 0.0)),
                "bm25_score": 0.0,
            }

        for h in bm25_hits:
            _id = h["_id"]
            if _id not in combined:
                combined[_id] = {
                    "hit": h,
                    "knn_score": 0.0,
                    "bm25_score": float(h.get("_score", 0.0)),
                }
            else:
                combined[_id]["bm25_score"] = float(h.get("_score", 0.0))

        # 6) Normalize scores and compute hybrid score
        knn_scores = [c["knn_score"] for c in combined.values()]
        bm25_scores = [c["bm25_score"] for c in combined.values()]

        max_knn = max(knn_scores) if knn_scores else 1.0
        max_bm25 = max(bm25_scores) if bm25_scores else 1.0

        alpha = self.knn_weight
        beta = 1.0 - alpha

        results: List[Dict[str, Any]] = []
        for item in combined.values():
            h = item["hit"]
            src = h.get("_source", {}) or {}
            knn_norm = item["knn_score"] / max_knn if max_knn > 0 else 0.0
            bm25_norm = item["bm25_score"] / max_bm25 if max_bm25 > 0 else 0.0
            hybrid_score = alpha * knn_norm + beta * bm25_norm

            results.append(
                {
                    "text": src.get("text", ""),
                    "source": src.get("source") or "N/A",
                    "ticker": src.get("ticker"),
                    "year": src.get("year"),
                    "page": src.get("page"),
                    "score": hybrid_score,
                    "knn_score": item["knn_score"],
                    "bm25_score": item["bm25_score"],
                }
            )

        # 7) Sort and return top_k
        results.sort(key=lambda r: r["score"], reverse=True)
        return results[:top_k]

    # ------------------------------------------------------------------
    # Simple connection test
    # ------------------------------------------------------------------
    def test_connection(self) -> bool:
        try:
            info = self.client.info()
            logger.info(f"[OSRetriever] Connected to {info['cluster_name']}")
            return True
        except Exception as e:
            logger.error(f"[OSRetriever] Connection test failed: {e}")
            return False


if __name__ == "__main__":
    r = OpenSearchRetriever()
    if r.test_connection():
        docs = r.hybrid_search(
            "What were the net revenues in 2019?",
            ticker="FLWS",
            year=2019,
            top_k=3,
        )
        for d in docs:
            print(
                f"\n📄 {d['ticker']} {d['year']} (page={d.get('page')}) "
                f"| score={d['score']:.3f} "
                f"(knn={d['knn_score']:.2f}, bm25={d['bm25_score']:.2f})"
            )
            print(d["text"][:300], "...")
