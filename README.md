# ASPICE Requirements AI Agent (Human-in-the-Loop)

AI agent to automate decomposing **customer requirements (`CUST_REQ`)** into **system requirements (`SYS_REQ`)**, detecting ambiguities, and maintaining **ASPICE SYS.2**-aligned traceability with human-in-the-loop review.

> **Note:** This is a personal portfolio project built with **synthetic data** (no confidential information or NDA-restricted material).

## Workflow Architecture
```mermaid
flowchart LR
    A[Customer Requirements<br/>CSV] --> B[LLM Agent<br/>Evaluation + Decomposition]
    B --> C{Ambiguous?}
    C -- Yes --> D[Generate clarification<br/>questions]
    C -- No --> E[Generate SYS_REQ +<br/>Acceptance criteria]
    D --> F[Human Review<br/>Approve / Edit / Reject]
    E --> F
    F --> G[Traceability Matrix<br/>Final CSV]

## Evaluation & Metrics (Baseline: 2026-12-20)

Snapshot generated from `data/traceability_approved.csv` via `src/metrics.py` (`data/metrics_summary.json`).

| Metric | Target / Expected | Actual (Post-HITL) | Notes |
| :--- | :--- | :--- | :--- |
| Customer requirements processed (`CUST_REQ`) | 15 | 15 | 100% synthetic HVAC dataset coverage |
| Generated system rows (`SYS_REQ`) | 1–3 per `CUST_REQ` | 30 | Avg. 2.0 `SYS_REQ` per `CUST_REQ` |
| Traceability coverage (`sys_id` assigned) | 100% | 100.0% | 30/30 rows linked to `customer_id` |
| Verification method coverage | 100% of `SYS_REQ` | 100.0% | Test: 22, Inspection: 4, Demonstration: 4 |
| Ambiguity detection recall | 4/4 (100.0%) | 4/4 (100.0%) | `CUST_REQ_004`, `008`, `011`, `014` |
| Ambiguity detection precision | 100.0% | 100.0% | 0 false positives, 0 false negatives |
| Clean approval rate (`APPROVED`) | Non-ambiguous baseline | 73.3% | 22/30 rows approved |
| Held / blocked for clarification (`PENDING`) | Ambiguous exceptions | 26.7% | 8/30 rows awaiting OEM/customer input |
