# Assumptions and decisions

## AD-001 — Python runtime

The project targets Python 3.12.x (`>=3.12,<3.13`) because this is the explicit runtime
requirement in `AGENTS.md`. The Python 3.14 mention in `setup.md` is treated as a documentation
conflict and is not used for implementation.

## AD-002 — Lightweight local models

The default light Ollama profile is `llama3.2:1b`, and the default stronger profile is
`qwen2.5:1.5b-instruct`. These are starting defaults for personal-computer use, not quality
claims or benchmark results. Model identifiers are exposed through typed settings and
`configs/model_profiles.yaml`.

The default embedding provider is FastEmbed with `BAAI/bge-small-en-v1.5` at 384 dimensions.
FastEmbed uses quantized ONNX inference on CPU and avoids pulling the full PyTorch/CUDA stack.
The initial reranker is a lexical baseline to avoid adding another model download. These choices
must be benchmarked on the target machine before release claims are made.

## AD-003 — Provider substitution

Workflow and domain modules depend on provider protocols. Changing an Ollama model, embedding
model, reranker, or future hosted adapter must not require changes to LangGraph nodes or financial
rules. Embedding dimension is validated as configuration because changing it requires rebuilding
the Qdrant collection.

## AD-004 — M2 local RAG baseline

M2 uses native PyMuPDF text extraction, page-bounded chunking, local BM25, and an in-memory
dense-index implementation behind a replaceable vector-store boundary. Tests use deterministic
keyword embeddings so CI does not download model weights or require a running Qdrant service.
Production wiring can replace the dense index with Qdrant without changing chunk provenance,
retrieval fusion, reranking, or citation verification contracts.

Low-text and empty pages are flagged for later visual/OCR review; they are not interpreted by an
LLM in the MVP baseline.

## AD-005 — M3 workflow and MCP baseline

The M3 workflow uses a LangGraph `MemorySaver` checkpoint store for local resumability. The MCP
financial service runs as a separate stdio process, advertises `get_financial_history`, validates
allowlisted metrics and date ranges, and returns borrower-scoped records. MCP transient failures
have a bounded retry budget; validation and authorization failures are not retried.

## AD-006 — M4 API/UI persistence boundary

M4 uses an injectable in-memory application service so the FastAPI contracts and Streamlit review
journey can be tested without Docker or PostgreSQL. The service preserves the repository-facing
operations needed by later persistence adapters: run lookup, report lookup, borrower history,
idempotency, optimistic version checks, and append-like review events. This storage is not suitable
for production or multi-process deployment and must be replaced before release.

## AD-007 — M5 evaluation and audit baseline

M5 uses a deterministic golden-case runner and does not claim LLM quality, retrieval recall, cost,
or latency metrics until those measurements are executed against a labeled corpus and selected
hardware. Audit events are redacted and hash-chained in memory for the prototype; durable append-
only storage and tamper monitoring remain deployment work.

## Open decisions

- Final model and embedding choices after local latency/quality measurements.
- Exact MCP SDK transport and tested version.
- Repository license.
- Risk-band thresholds and contractual covenant formulas.
- Checkpoint persistence implementation.
