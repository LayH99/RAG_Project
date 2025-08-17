# feedback_store.py
import json, os
from datetime import datetime, timezone
from filelock import FileLock

FEEDBACK_DIR = "feedback"
FEEDBACK_FILE = "feedback.jsonl"
LOCK_FILE = "feedback.jsonl.lock"

def append_feedback(query: str, candidate_ids: list, judgments: dict):
    """
    Append a feedback record as JSONL.
    - query: original search string
    - candidate_ids: list of all candidate slide IDs retrieved for this query
    - judgments: dict {slide_id: 0/1}
    """
    record = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "query": query,
        "shown_candidate_ids": list(candidate_ids),
        "judgments": {cid: int(v) for cid, v in judgments.items()}
    }
    os.makedirs(FEEDBACK_DIR, exist_ok=True)
    with FileLock(os.path.join(FEEDBACK_DIR, LOCK_FILE), timeout=10):
        with open(os.path.join(FEEDBACK_DIR, FEEDBACK_FILE), "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

def read_feedback(min_pos=1):
    """Read feedback records that have at least `min_pos` positives."""
    feedback_path = os.path.join(FEEDBACK_DIR, FEEDBACK_FILE)
    if not os.path.exists(feedback_path):
        return []
    rows = []
    with open(feedback_path, encoding="utf-8") as f:
        for line in f:
            try:
                r = json.loads(line)
                if sum(1 for v in r.get("judgments", {}).values() if v == 1) >= min_pos:
                    rows.append(r)
            except Exception:
                continue
    return rows
