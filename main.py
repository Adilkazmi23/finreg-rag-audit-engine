from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from database import fetch_recent_logs, init_db, log_audit
from rag_engine import run_audit
from schemas import AuditVerdict

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield

app = FastAPI(
    title="FinReg RAG Compliance & Audit Engine",
    version="1.0.0",
    lifespan=lifespan,
)

class AuditRequest(BaseModel):
    query: str = Field(..., min_length=5, description="Compliance policy or regulatory question")

class AuditResponse(BaseModel):
    audit_id: int
    confidence_score: float
    verdict: AuditVerdict

@app.get("/health")
def health_check():
    return {"status": "ok"}

@app.post("/audit", response_model=AuditResponse)
def audit_endpoint(req: AuditRequest):
    try:
        verdict, score = run_audit(req.query)
        audit_id = log_audit(req.query, verdict, score)
        return AuditResponse(audit_id=audit_id, confidence_score=round(score, 4), verdict=verdict)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))

@app.get("/logs")
def get_logs(limit: int = 20):
    return {"logs": fetch_recent_logs(limit)}