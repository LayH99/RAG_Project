# build_faiss.py
import faiss
import numpy as np
import json, os

META_PATH = "indexed/metadata.jsonl"
emb_paths = []
metas = []
for line in open(META_PATH, encoding="utf-8"):
    m = json.loads(line)
    metas.append(m)
    emb_paths.append(m["embedding_path"])

embs = np.vstack([np.load(p) for p in emb_paths]).astype("float32")  # shape (N, 384)
dim = embs.shape[1]
index = faiss.IndexFlatIP(dim)  # use inner product on normalized vectors or IndexFlatL2
# if using cosine similarity, normalize first:
faiss.normalize_L2(embs)
index.add(embs)
faiss.write_index(index, "indexed/faiss_index.bin")

# save a companion file ordering for ids
with open("indexed/ids.json", "w", encoding="utf-8") as f:
    json.dump([m["id"] for m in metas], f, ensure_ascii=False, indent=2)
