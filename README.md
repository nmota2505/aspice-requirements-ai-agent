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
