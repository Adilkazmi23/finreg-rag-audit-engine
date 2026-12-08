from typing import List, Literal
from pydantic import BaseModel, Field

class Citation(BaseModel):
    circular_id: str = Field(description="Exact RBI/SEBI circular ID, e.g., RBI/2025-26/114")
    page_number: int = Field(description="Page number where the rule appears")
    verbatim_quote: str = Field(description="Exact 1-2 sentence quote from the document")

class AuditVerdict(BaseModel):
    status: Literal["COMPLIANT", "GAP_DETECTED", "INSUFFICIENT_EVIDENCE"] = Field(
        description="Must be INSUFFICIENT_EVIDENCE if retrieved text does not directly answer the query"
    )
    reasoning: str = Field(description="Step-by-step audit explanation grounded strictly in citations")
    citations: List[Citation] = Field(default_factory=list)

# Quick self-test to see how Pydantic validates data
if __name__ == "__main__":
    sample = AuditVerdict(
        status="INSUFFICIENT_EVIDENCE",
        reasoning="No circular in the database mentions crypto lending rules.",
        citations=[]
    )
    print(sample.model_dump_json(indent=2)) 