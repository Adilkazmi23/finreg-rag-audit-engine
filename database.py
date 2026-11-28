import sqlite3
from datetime import datetime, timezone
from schemas import AuditVerdict

DB_PATH = "audit_logs.db"

def init_db() -> None:
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                query TEXT NOT NULL,
                status TEXT NOT NULL,
                confidence_score REAL NOT NULL,
                reasoning TEXT NOT NULL,
                citations_json TEXT NOT NULL
            )
            """
        )

def log_audit(query: str, verdict: AuditVerdict, score: float) -> int:
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute(
            """
            INSERT INTO audit_logs (timestamp, query, status, confidence_score, reasoning, citations_json)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                datetime.now(timezone.utc).isoformat(),
                query,
                verdict.status,
                round(score, 4),
                verdict.reasoning,
                verdict.model_dump_json(),
            ),
        )
        return cursor.lastrowid

def fetch_recent_logs(limit: int = 20) -> list[dict]:
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT id, timestamp, query, status, confidence_score, reasoning FROM audit_logs ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]