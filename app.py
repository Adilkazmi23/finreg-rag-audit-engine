import requests
import streamlit as st

API_BASE = "http://127.0.0.1:8000"

st.set_page_config(page_title="FinReg RAG Compliance & Audit Engine", layout="wide")
st.title("FinReg RAG Compliance & Audit Engine")
st.caption("Deterministic Regulatory Audit Engine | Qdrant + FlashRank + Pydantic v2 + SQLite Audit Trail")

with st.sidebar:
    st.subheader("System Status")
    try:
        health = requests.get(f"{API_BASE}/health", timeout=3).json()
        st.success(f"FastAPI Backend: {health.get('status', 'ok').upper()}")
    except Exception:
        st.error("FastAPI Backend: OFFLINE (Start uvicorn on port 8000)")

    st.divider()
    st.subheader("Quick Test Queries")
    st.markdown(
        "- *What are the RBI rules on transparency in loan aggregation across multiple lenders?*\n"
        "- *What reporting obligations apply to Regulated Entities on the CIMS portal?*\n"
        "- *What is RBI's capital adequacy requirement for cryptocurrency mining companies?* *(Trap)*"
    )

tab_audit, tab_logs = st.tabs(["Compliance Auditor", "Immutable Audit Trail"])

with tab_audit:
    query = st.text_area(
        "Enter Policy Statement or Regulatory Audit Question",
        placeholder="e.g., What disclosure rules apply when a Digital Lending App aggregates loan products from multiple lenders?",
        height=110,
    )

    if st.button("Run Regulatory Audit", type="primary"):
        if len(query.strip()) < 5:
            st.warning("Please enter a valid regulatory question (minimum 5 characters).")
        else:
            with st.spinner("Retrieving RBI clauses, reranking evidence, and validating citations..."):
                try:
                    resp = requests.post(f"{API_BASE}/audit", json={"query": query.strip()}, timeout=60)
                    resp.raise_for_status()
                    data = resp.json()

                    verdict = data["verdict"]
                    score = data["confidence_score"]
                    audit_id = data["audit_id"]

                    c1, c2, c3 = st.columns(3)
                    c1.metric("Audit Log ID", f"#{audit_id}")
                    c2.metric("Retrieval Confidence", f"{score:.2f}")
                    c3.metric("Compliance Verdict", verdict["status"])

                    if verdict["status"] == "COMPLIANT":
                        st.success(f"**Reasoning:** {verdict['reasoning']}")
                    elif verdict["status"] == "GAP_DETECTED":
                        st.error(f"**Compliance Gap:** {verdict['reasoning']}")
                    else:
                        st.warning(f"**Refusal Guardrail Triggered:** {verdict['reasoning']}")

                    st.subheader("Verified Regulatory Citations")
                    if verdict["citations"]:
                        for idx, cite in enumerate(verdict["citations"], start=1):
                            with st.expander(
                                f"Citation {idx}: {cite['circular_id']} — Page {cite['page_number']}",
                                expanded=True,
                            ):
                                st.markdown(f"> {cite['verbatim_quote']}")
                    else:
                        st.info("No citations attached (insufficient evidence above confidence threshold).")

                except Exception as exc:
                    st.error(f"Audit request failed: {exc}")

with tab_logs:
    if st.button("Refresh Audit Logs"):
        st.rerun()
    try:
        logs_resp = requests.get(f"{API_BASE}/logs", timeout=5).json()
        logs = logs_resp.get("logs", [])
        if logs:
            st.dataframe(logs, use_container_width=True)
        else:
            st.info("No audit logs recorded yet. Run an audit in the first tab.")
    except Exception as exc:
        st.error(f"Could not fetch audit logs: {exc}")