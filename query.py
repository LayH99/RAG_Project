# query_faiss.py
import faiss
import numpy as np
import json
from sentence_transformers import SentenceTransformer, CrossEncoder
import os

# ---- Load FAISS index & metadata ----
INDEX_PATH = "indexed/faiss_index.bin"
IDS_PATH = "indexed/ids.json"
META_PATH = "indexed/metadata.jsonl"
EMBED_MODEL = "all-MiniLM-L12-v2"
RERANKER_BASE = "cross-encoder/ms-marco-MiniLM-L-6-v2"
MODELS_DIR = "models"


index = faiss.read_index(INDEX_PATH)
with open(IDS_PATH, "r", encoding="utf-8") as f:
    ids = json.load(f)

# Pre-load metadata into a dictionary for quick lookup
metadata = {}
with open(META_PATH, "r", encoding="utf-8") as f:
    for line in f:
        m = json.loads(line)
        metadata[m["id"]] = m

def get_latest_reranker():
    """Return path to the most recent reranker model folder."""
    if not os.path.exists(MODELS_DIR):
        return None
    candidates = [d for d in os.listdir(MODELS_DIR) if d.startswith("reranker_")]
    if not candidates:
        return None
    # Sort by timestamp in name
    latest = sorted(candidates)[-1]
    return os.path.join(MODELS_DIR, latest)


# ---- Load models (local) ----
embedder = SentenceTransformer(EMBED_MODEL)

latest_model = get_latest_reranker()
if latest_model:
    print(f"Loading fine-tuned reranker: {latest_model}")
    reranker = CrossEncoder(latest_model)
else:
    print(f"Loading base reranker: {RERANKER_BASE}")
    reranker = CrossEncoder(RERANKER_BASE)

def search(query, k=30, final_k=5):
    """
    query: user query string
    k: number of initial candidates from FAISS
    final_k: number of reranked results to return
    """
    # Embed and normalize the query
    q_emb = embedder.encode([query], convert_to_numpy=True).astype("float32")
    faiss.normalize_L2(q_emb)

    # FAISS search
    D, I = index.search(q_emb, k)
    candidates = []
    for idx, score in zip(I[0], D[0]):
        if idx == -1:
            continue
        slide_id = ids[idx]
        m = metadata[slide_id]
        candidates.append({
            "id": slide_id,
            "score_faiss": float(score),
            "text": m.get("text", ""),
            "file": m.get("file"),
            "slide_no": m.get("slide_no"),
            "image_path": m.get("image_path")
        })

    # Prepare pairs for reranking
    pairs = [(query, c["text"]) for c in candidates]

    # Get reranker scores
    rerank_scores = reranker.predict(pairs)
    for c, r_score in zip(candidates, rerank_scores):
        c["score_rerank"] = float(r_score)

    # Sort by reranker score (descending)
    candidates.sort(key=lambda x: x["score_rerank"], reverse=True)

    # Return top final_k
    return candidates[:final_k]

def main():
    query = "PwC tiene amplia experiencia aplicando la metodología SmartClose para acelerar el cierre contable de las compañías."
    results = search(query)
    for r in results:
        print(f"{r['file']} — slide {r['slide_no']} | rerank: {r['score_rerank']:.4f}")

if __name__ == "__main__":
    main()