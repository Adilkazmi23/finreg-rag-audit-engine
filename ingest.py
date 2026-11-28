import glob
import os
import pymupdf
from fastembed import TextEmbedding
from qdrant_client import QdrantClient, models

MODEL_NAME = "BAAI/bge-small-en-v1.5"
COLLECTION = "finreg_circulars"

embedder = TextEmbedding(model_name=MODEL_NAME)
docs, metadata = [], []

pdf_files = glob.glob("data/*.pdf") + glob.glob("data/*.PDF")
if not pdf_files:
    raise FileNotFoundError("No PDFs found in ./data/ — check that your RBI PDF is inside the data folder.")

for pdf_path in pdf_files:
    pdf = pymupdf.open(pdf_path)
    print(f"Reading {pdf_path} ({len(pdf)} pages)...")
    for page_number, page in enumerate(pdf, start=1):
        text = page.get_text("text", sort=True).strip()
        if len(text) < 50:
            continue
        for i in range(0, len(text), 850):
            chunk = text[i : i + 1000]
            docs.append(chunk)
            metadata.append({
                "circular_id": os.path.basename(pdf_path).replace(".pdf", "").replace(".PDF", ""),
                "page_number": page_number,
                "text": chunk,
            })

vectors = [v.tolist() for v in embedder.embed(docs)]

client = QdrantClient(path="./qdrant_db")
if client.collection_exists(COLLECTION):
    client.delete_collection(COLLECTION)

client.create_collection(
    collection_name=COLLECTION,
    vectors_config=models.VectorParams(size=len(vectors[0]), distance=models.Distance.COSINE),
)

client.upsert(
    collection_name=COLLECTION,
    points=[
        models.PointStruct(id=i + 1, vector=vectors[i], payload=metadata[i])
        for i in range(len(docs))
    ],
)
print(f"Indexed {len(docs)} chunks into Qdrant successfully.")