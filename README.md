# RAG Project: Proposal Slide Retriever

First project as a developer! (Sort off...)

This project implements a Retrieval-Augmented Generation (RAG) pipeline to **search and retrieve slides from past commercial proposals**.  
It uses **SentenceTransformers** to embed slide text, **FAISS** for retrieval, and a **CrossEncoder reranker** fine-tuned with user feedback.

---

## 🚀 Features
- **Ingestion pipeline** (`extractor.py`):  
  - Extracts text + slide images from `.pptx` files.  
  - Stores embeddings, metadata, and PNG previews.

- **Interactive UI** (`interface.py` with Streamlit):  
  - Search proposals using natural language queries.  
  - Displays slide previews.  
  - Lets users provide feedback on relevance.

- **Feedback loop** (`feedback_store.py`):  
  - Stores user judgments (relevant / not relevant).  
  - Data is logged in JSONL format for fine-tuning.

- **Model training** (`train_reranker.py`):  
  - Fine-tunes a CrossEncoder reranker using feedback.  
  - Saves trained models in `/models`.

---

## 🛠️ Setup

### 1. Clone repository
```bash
git clone https://github.com/LayH99/rag-proposals.git
cd rag-proposals
