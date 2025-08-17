# extract_slides.py
import os, json
from pptx import Presentation
from pathlib import Path
from sentence_transformers import SentenceTransformer
import numpy as np
import win32com.client
import re
import unicodedata
import pythoncom

# -----------------------------
# CONFIG
# -----------------------------
PROPOSALS_DIR = "proposals"          # folder with PPTX files
OUTPUT_SLIDES_DIR = "indexed/slides" # where slide PNGs will be stored
METADATA_FILE = "indexed/metadata.jsonl"
MODEL_NAME = "all-MiniLM-L6-v2"
OUT_DIR = "indexed"

embedder = SentenceTransformer(MODEL_NAME)

os.makedirs(os.path.join(OUT_DIR,"slides"), exist_ok=True)
metadata = []

pptx_files = list(Path(PROPOSALS_DIR).rglob("*.pptx"))
print(f"Found {len(pptx_files)} PPTX files.")

# PowerPoint COM instance
ppt_app = win32com.client.Dispatch("PowerPoint.Application")
ppt_app.Visible = True

def safe_folder_name(name):
    # Normalize unicode (remove accents)
    name = unicodedata.normalize('NFKD', name).encode('ascii', 'ignore').decode()
    # Replace spaces and special chars with underscores
    name = re.sub(r'[^A-Za-z0-9._-]', '_', name)
    return name.strip("_")  # remove leading/trailing underscores

def export_slides_png_via_com(pptx_abs: str, out_dir_abs: str, width: int = 1920, height: int = 1080):
    """
    Exports each slide as PNG using PowerPoint COM Slide.Export.
    Returns a list of absolute PNG paths in slide order (1..N).
    """
    pythoncom.CoInitialize()
    app = None
    exported = []
    try:
        app = win32com.client.DispatchEx("PowerPoint.Application")
        app.Visible = True  # hidden
        # Open read-only, no window
        pres = app.Presentations.Open(pptx_abs, ReadOnly=1, WithWindow=0)
        os.makedirs(out_dir_abs, exist_ok=True)

        # Slides collection is 1-based; iterate deterministically
        for i in range(1, pres.Slides.Count + 1):
            slide = pres.Slides.Item(i)
            out_png = os.path.join(out_dir_abs, f"slide_{i:03d}.png")
            slide.Export(out_png, "PNG", width, height)
            exported.append(out_png)

        pres.Close()
    finally:
        if app is not None:
            app.Quit()
        pythoncom.CoUninitialize()
    return exported

def process_pptx(path):
    prs = Presentation(path)
    slides_meta = []

    # Prepare safe folder name & output folder path
    safe_name = safe_folder_name(Path(path).stem)
    out_folder_abs = os.path.abspath(os.path.join(OUTPUT_SLIDES_DIR, safe_name))

    # 1) Export images via COM (once per file)
    png_paths = export_slides_png_via_com(os.path.abspath(path), out_folder_abs, width=1920, height=1080)

    # 2) Loop over slides & build metadata
    for i, slide in enumerate(prs.slides, start=1):
        print(f"Processing slide {i}")
        texts = []
        for shape in slide.shapes:
            if hasattr(shape, "text") and shape.text:
                texts.append(shape.text)
        text = "\n".join(texts).strip()

        # Ensure image indexing matches (COM export is 1-based)
        image_path = png_paths[i-1] if i-1 < len(png_paths) else None

        slide_id = f"{Path(path).stem}_slide_{i:03d}"
        slides_meta.append({
            "id": slide_id,
            "file": os.path.basename(path),
            "slide_no": i,
            "text": text,
            "image_path": image_path
        })
    return slides_meta

def embed(metadata):
    # embed slide texts in batches
    texts = [m["text"] if m["text"] else "" for m in metadata]
    embeddings = embedder.encode(texts, show_progress_bar=True, convert_to_numpy=True)
    # Save metadata and embeddings
    for m, emb in zip(metadata, embeddings):
        m["embedding_path"] = f"indexed/embeddings/{m['id']}.npy"
        os.makedirs(os.path.dirname(m["embedding_path"]), exist_ok=True)
        np.save(m["embedding_path"], emb)

def main():
    all_meta = []
    proposals_dir = "proposals"
    for fname in os.listdir(proposals_dir):
        path = os.path.join(proposals_dir, fname)
        if fname.lower().endswith(".pptx"):
            meta = process_pptx(path)
        all_meta.extend(meta)
    
    embed(all_meta)

    with open(os.path.join(OUT_DIR, "metadata.jsonl"), "w", encoding="utf-8") as f:
        for m in all_meta:
            f.write(json.dumps(m, ensure_ascii=False)+"\n")

if __name__ == "__main__":
    main()