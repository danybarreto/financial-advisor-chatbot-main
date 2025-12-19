from opensearchpy import OpenSearch, helpers
import json, os, tqdm

INDEX = os.getenv("OS_INDEX", "nasdaq_rag")
OS_HOST = os.getenv("OPENSEARCH_HOST", "localhost")
OS_PORT = int(os.getenv("OPENSEARCH_PORT", "9200"))
OS_USER = os.getenv("OPENSEARCH_USER", "admin")
OS_PASSWORD = os.getenv("OPENSEARCH_PASSWORD", "OpenSearch2024!")
INP = "data/processed/chunks_with_vecs.jsonl"

# BGE-large-en-v1.5 → 1024 dims
DIM = 1024

def create_index(client):
    if client.indices.exists(index=INDEX):
        client.indices.delete(index=INDEX)
    mapping = {
        "settings": {"index": {"knn": True}},
        "mappings": {
            "properties": {
                "text": {"type": "text"},
                "vector": {
                    "type": "knn_vector",
                    "dimension": DIM,
                    "method": {
                        "name": "hnsw",
                        "engine": "nmslib",
                        "space_type": "cosinesimil",
                    },
                },
                "ticker": {"type": "keyword"},
                "year": {"type": "integer"},
                "page_start": {"type": "integer"},
                "page_end": {"type": "integer"},
                "doc_id": {"type": "keyword"},
                "source": {"type": "keyword"},
            }
        },
    }
    client.indices.create(index=INDEX, body=mapping)

def bulk_insert(client):
    actions = []
    with open(INP, "r", encoding="utf-8") as f:
        for line in tqdm.tqdm(f, desc="Indexing documents"):
            j = json.loads(line)
            m = j.get("meta", {})
            actions.append({
                "_index": INDEX,
                "_source": {
                    "text": j["text"],
                    "vector": j["vector"],
                    "ticker": m.get("ticker"),
                    "year": m.get("year"),
                    "page_start": m.get("page_start"),
                    "page_end": m.get("page_end"),
                    "doc_id": m.get("doc_id"),
                    "source": m.get("source_path"),
                },
            })
    helpers.bulk(client, actions)
    print(f"Indexed {len(actions)} docs → {INDEX}")

if __name__ == "__main__":
    client = OpenSearch(
        [{"host": OS_HOST, "port": OS_PORT}],
        http_auth=(OS_USER, OS_PASSWORD),
        use_ssl=False,          
        verify_certs=False,     
        ssl_assert_hostname=False,
        ssl_show_warn=False,
    )

    create_index(client)
    bulk_insert(client)
