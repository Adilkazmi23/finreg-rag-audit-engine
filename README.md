@"
.env
__pycache__/
*.pyc
qdrant_db/
audit_logs.db
.venv/
"@ | Out-File -Encoding utf8 .gitignore

@"
# FinReg RAG Compliance & Audit Engine

Deterministic Retrieval-Augmented Generation (RAG) compliance auditor built for Indian BFSI regulatory circulars (RBI Master Directions). Designed to eliminate LLM hallucinations via a deterministic cosine similarity confidence gate, cross-encoder reranking, strict Pydantic v2 structured citations, and an immutable SQLite audit trail.

## Architecture
- **Ingestion (`ingest.py`):** Page-aware PDF parsing via PyMuPDF + local dense embeddings (`BAAI/bge-small-en-v1.5` via FastEmbed) indexed into Qdrant.
- **Retrieval & Guardrails (`rag_engine.py`):** Top-12 Qdrant cosine search $\rightarrow$ deterministic confidence gate (`threshold = 0.45`) $\rightarrow$ FlashRank (`ms-marco-MiniLM-L-12-v2`) cross-encoder reranking $\rightarrow$ Pydantic v2 (`AuditVerdict`) structured JSON synthesis.
- **API & Audit Trail (`main.py`, `database.py`):** FastAPI REST service (`/audit`, `/logs`, `/health`) logging every query, confidence score, and verbatim citation into SQLite (`audit_logs.db`).
- **Auditor UI (`app.py`):** Streamlit compliance dashboard with expandable page-level citations and live audit log inspection.

## Quickstart
1. Install dependencies: `pip install fastapi uvicorn streamlit qdrant-client fastembed flashrank groq pymupdf pydantic python-dotenv requests`
2. Add `GROQ_API_KEY=your_key` to `.env`
3. Index PDFs in `data/`: `python ingest.py`
4. Start API: `uvicorn main:app --port 8000`
5. Start UI: `streamlit run app.py`
"@ | Out-File -Encoding utf8 README.md