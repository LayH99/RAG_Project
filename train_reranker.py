# train_reranker.py
import os, json, shutil, time
from pathlib import Path
from sentence_transformers import CrossEncoder, InputExample, losses
from torch.utils.data import DataLoader

# ----------------
# CONFIG
# ----------------
FEEDBACK_DIR = "feedback"
FEEDBACK_FILE = os.path.join(FEEDBACK_DIR, "feedback.jsonl")
TRAINING_DIR = os.path.join(FEEDBACK_DIR, "training_files")
MODELS_DIR = "models"
METADATA_FILE = "indexed/metadata.jsonl"

os.makedirs(TRAINING_DIR, exist_ok=True)
os.makedirs(MODELS_DIR, exist_ok=True)

# ----------------
# Load metadata
# ----------------
def load_metadata():
    if not os.path.exists(METADATA_FILE):
        raise FileNotFoundError(f"Missing {METADATA_FILE}")
    with open(METADATA_FILE, encoding="utf-8") as f:
        return {m["id"]: m for m in map(json.loads, f)}

# ----------------
# Load feedback as InputExamples
# ----------------
def load_feedback(id2meta):
    if not os.path.exists(FEEDBACK_FILE):
        return []

    samples = []
    with open(FEEDBACK_FILE, encoding="utf-8") as f:
        for line in f:
            try:
                r = json.loads(line)
                query = r["query"]
                judgments = r.get("judgments", {})
                positives = [cid for cid, v in judgments.items() if v == 1]
                negatives = [cid for cid, v in judgments.items() if v == 0]

                if not positives or not negatives:
                    continue

                # Convert IDs → slide text
                for p in positives:
                    if p in id2meta:
                        slide_text = id2meta[p]["text"]
                        samples.append(InputExample(texts=[query, slide_text], label=1.0))

                for n in negatives:
                    if n in id2meta:
                        slide_text = id2meta[n]["text"]
                        samples.append(InputExample(texts=[query, slide_text], label=0.0))

            except Exception:
                continue

    return samples

# ----------------
# Train reranker
# ----------------
def train_model():
    id2meta = load_metadata()
    samples = load_feedback(id2meta)

    if not samples:
        print("No usable feedback data found.")
        return False

    print(f"Loaded {len(samples)} training pairs")

    # Create new model folder with timestamp
    ts = time.strftime("%Y%m%d_%H%M%S")
    model_out = os.path.join(MODELS_DIR, f"reranker_{ts}")

    # Initialize CrossEncoder
    model = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2", num_labels=1)

    train_dataloader = DataLoader(samples, shuffle=True, batch_size=8)

    model.fit(
        train_dataloader=train_dataloader,
        epochs=1,
        warmup_steps=10,
    )

    model.save(model_out)

    # Archive feedback file
    shutil.move(FEEDBACK_FILE, os.path.join(TRAINING_DIR, f"feedback_{ts}.jsonl"))

    print(f"Training complete. Model saved to {model_out}")
    return True

if __name__ == "__main__":
    train_model()
