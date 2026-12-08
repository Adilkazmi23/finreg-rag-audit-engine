import os
from dotenv import load_dotenv
from fastembed import TextEmbedding
from flashrank import Ranker, RerankRequest
from groq import Groq
from qdrant_client import QdrantClient
from schemas import AuditVerdict


load_dotenv() # Load environment variables from .env file, allowing overrides

MODEL_NAME = "BAAI/bge-small-en-v1.5"
COLLECTION = "finreg_circulars"
CONFIDENCE_THRESHOLD = 0.45

embedder = TextEmbedding(model_name=MODEL_NAME)
qdrant = QdrantClient(path="./qdrant_db")
reranker = Ranker(model_name="ms-marco-MiniLM-L-12-v2")
llm = Groq(api_key=os.getenv("GROQ_API_KEY"))

def run_audit(query: str) -> tuple[AuditVerdict, float]:
    query_vec = next(embedder.embed([query])).tolist()
    hits = qdrant.query_points(
        collection_name=COLLECTION,
        query=query_vec,
        limit=12,
    ).points

    if not hits:
        return AuditVerdict(status="INSUFFICIENT_EVIDENCE", reasoning="No matching clauses found.", citations=[]), 0.0

    top_score = float(hits[0].score)
    if top_score < CONFIDENCE_THRESHOLD:
        return AuditVerdict(
            status="INSUFFICIENT_EVIDENCE",
            reasoning=f"Top retrieval similarity ({top_score:.2f}) fell below threshold ({CONFIDENCE_THRESHOLD}). Refusing to speculate.",
            citations=[],
        ), top_score

    passages = [{"id": h.id, "text": h.payload["text"], "meta": h.payload} for h in hits]
    ranked = reranker.rerank(RerankRequest(query=query, passages=passages))
    top_chunks = ranked[:4]

    context = "\n\n".join(
        f"[{c['meta']['circular_id']} | Page {c['meta']['page_number']}]: {c['text']}"
        for c in top_chunks
    )

    completion = llm.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[
            {
                "role": "system",
                "content": (
                    "You are an RBI financial compliance auditor. Answer strictly using the provided regulatory context. "
                    "Return ONLY raw valid JSON (no markdown, no backticks) matching this exact schema: "
                    '{"status": "COMPLIANT" | "GAP_DETECTED" | "INSUFFICIENT_EVIDENCE", '
                    '"reasoning": "step-by-step explanation", '
                    '"citations": [{"circular_id": "str", "page_number": int, "verbatim_quote": "str"}]}'
                ),
            },
            {"role": "user", "content": f"Context:\n{context}\n\nAudit Query: {query}"},
        ],
        temperature=0.0,
        max_tokens=1024,
    )
    raw = completion.choices[0].message.content.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    verdict = AuditVerdict.model_validate_json(raw)
    return verdict, top_score

if __name__ == "__main__":
    print("--- TEST 1: REAL RBI QUERY ---")
    res1, s1 = run_audit("Can a Lending Service Provider (LSP) receive loan repayments directly into its own bank account?")
    print(f"Score: {s1:.2f}\n", res1.model_dump_json(indent=2))

    print("\n--- TEST 2: OUT-OF-SCOPE TRAP QUERY ---")
    res2, s2 = run_audit("What is RBI's capital adequacy requirement for cryptocurrency mining companies?")
    print(f"Score: {s2:.2f}\n", res2.model_dump_json(indent=2))