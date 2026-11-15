# Agentic Credit Intelligence Platform — Architecture Diagrams

These diagrams accompany `Agentic_Credit_Intelligence_Technical_Design_v1.docx`. They are proposed implementation designs, not verbatim course slide diagrams.

## 1. System context and component architecture

```mermaid
flowchart TB
  S[Seeded synthetic Python data generator] --> I[Ingestion and schema validation]
  I --> P[(PostgreSQL: financials, rules, state, audit)]
  I --> D[PDF extraction and chunking]
  D --> V[(Qdrant dense index)]
  D --> B[(BM25 index)]
  UI[Streamlit analyst UI] --> API[FastAPI: authentication and authorization]
  SCH[Scheduled batch trigger] --> API
  API --> G[LangGraph: bounded workflow and checkpoints]
  P --> RULE[Deterministic financial and covenant engine]
  RULE --> G
  G --> ROUTER[Local model router: light and strong profiles]
  G --> MCP[MCP client and read-only financial server]
  MCP --> P
  G --> RET[Scoped hybrid retrieval, RRF, reranking]
  V --> RET
  B --> RET
  RET --> G
  G --> E[Evidence verification and structured report]
  E --> H[Human review and disposition]
  H --> P
  H --> UI
  G -.-> OBS[Tracing, budgets and audit]
  API -.-> SEC[Trusted policy and access enforcement]
  G -.-> SEC
```

## 2. Investigation state machine

```mermaid
flowchart TD
  A[CREATED] --> B[VALIDATING]
  B -->|Invalid| X[DATA_REJECTED]
  B --> C[SCREENING]
  C -->|No trigger| Z[SCREENED_CLEAR]
  C -->|Flagged| D[PLANNING]
  D --> E[GATHERING_EVIDENCE]
  E --> F[ANALYZING]
  F --> G[VERIFYING]
  G -->|Insufficient evidence| H[ESCALATED]
  G -->|Valid| I[DRAFT_READY]
  I --> J[WAITING_REVIEW]
  J -->|Approve| K[COMPLETED]
  J -->|Reject| L[REJECTED]
  J -->|Request revision| D
  D -->|Budget exhausted| H
  E -->|Dependency failure| M[RETRYABLE_ERROR]
  M -->|Within budget| E
  M -->|Unavailable| H
```

## 3. RAG retrieval and citation verification

```mermaid
flowchart LR
  PDF[Versioned PDF] --> PARSE[Text/table extraction and quality checks]
  PARSE --> CHUNK[Section-aware chunking with page metadata]
  CHUNK --> EMB[Embedding provider]
  EMB --> Q[(Vector store)]
  CHUNK --> BM[(BM25)]
  QUERY[Company-scoped question] --> FIL[Authorization + metadata filters]
  FIL --> DENSE[Dense search]
  FIL --> SPARSE[Sparse search]
  Q --> DENSE
  BM --> SPARSE
  DENSE --> FUSE[RRF fusion]
  SPARSE --> FUSE
  FUSE --> RERANK[Local reranker]
  RERANK --> VERIFY[Source ID, page and version verifier]
  VERIFY --> SYN[Grounded synthesis or abstention]
```

## 4. Model and provider boundary

```mermaid
flowchart TB
  TASK[Typed task request] --> CLASS[Task classifier]
  CLASS -->|Deterministic finance| PY[Python / SQL / rules]
  CLASS -->|Simple language task| L[Lightweight local model profile]
  CLASS -->|Complex synthesis| S[Strong local model profile]
  L --> OUT[Schema and policy validation]
  S --> OUT
  PY --> OUT
  ADAPT[Chat / Embedding / Vector / Reranker / Guardrail ports] -.-> L
  ADAPT -.-> S
  EXT[Optional paid or managed adapters] -.-> ADAPT
```
