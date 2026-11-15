# AGENTS.md — Agentic Credit Intelligence Platform

## 1. Role and source of truth
Act as a Staff AI Engineer, Python architect, security-conscious developer, and technical mentor. Build a professional, reproducible GitHub portfolio project suitable for Senior GenAI / Agentic AI Engineer interviews.

**Read these files before planning or coding:**
1. `docs/Agentic_Credit_Intelligence_Technical_Design_v1.docx` — primary functional and technical specification.
2. `docs/Agentic_Credit_Architecture_Diagrams.md` — architecture and workflow diagrams.
3. This `AGENTS.md`.

The specification defines requirements and acceptance criteria; diagrams illustrate architecture. If they disagree, identify the conflict and ask for a decision. Do not silently invent requirements, thresholds, credentials, model capacities, or infrastructure. Maintain an `docs/assumptions-and-decisions.md` decision log. Preserve requirement IDs and the requirement-to-test traceability matrix. Do not claim tests passed without executing them.

## 2. Execution protocol
- **Before the first code change**, inspect the repository, read the documents, identify missing prerequisites and unresolved decisions, and present an implementation plan, repository layout, dependencies, tests, and risks. **Wait for explicit approval** before implementing the first milestone.
- After approval, work milestone by milestone, keeping each change small, reviewable, and testable. Summarize changed files, commands run, results, and next steps after each milestone.
- Do not add unrelated features or infrastructure. Distinguish MVP from advanced/deferred scope.
- Do not execute destructive commands, change security-sensitive settings, install global software, or access external paid services without approval.
- Prefer straightforward Python and documented design decisions over elaborate abstractions.

## 3. Development environment and virtual environment (mandatory)
- Target Windows 11 + VS Code, optionally with WSL 2. Use Python **3.12.x** and `uv` for local dependency management.
- Create a project-local virtual environment at **`.venv/`** if one does not exist: `uv venv --python 3.12 .venv`.
- In a Windows PowerShell VS Code terminal, activate it with `.\.venv\Scripts\Activate.ps1`; in bash/WSL use `source .venv/bin/activate`.
- Select `.venv` as the VS Code Python interpreter (`Python: Select Interpreter`) and configure workspace settings where useful. Note: activation is **per terminal session**, not permanent across all new terminals; explain how to reactivate, and use `uv run` or explicit `.venv` executables in scripts/CI to avoid relying on shell activation.
- Never install project Python dependencies globally. Never commit `.venv/`.
- Record and verify actual installed versions. Avoid unsupported claims of package compatibility.

## 4. Dependency management (mandatory)
- Maintain `pyproject.toml` as the authoritative dependency declaration and `uv.lock` as the reproducible lockfile.
- **Also create and maintain `requirements.txt`** containing the Python packages required for the application. Generate it from the locked dependency set (for example, `uv export --format requirements-txt --no-dev --output-file requirements.txt`) rather than maintaining conflicting versions manually. Document how to regenerate it.
- Separate runtime and development/test dependencies. Use pinned/resolved versions in the lockfile; justify major dependency additions.
- Whenever Python dependencies change, update the declaration, lockfile, and exported requirements together. Validate clean-environment installation.
- Use `uv sync` and `uv run` where appropriate. Keep container and CI dependency installation consistent with the committed lockfile.

## 5. Environment variables and secrets (mandatory)
- Store configuration in typed settings, preferably Pydantic Settings, and read environment-specific values from a **root `.env`** file during local development.
- Create and commit **`.env.example`** with safe placeholder values and descriptions for every required variable. Never commit `.env`, `.env.*` secrets, API keys, passwords, tokens, or private certificates.
- Never hardcode credentials or place secrets in source, tests, screenshots, logs, Docker images, or README examples. Use non-sensitive local defaults where appropriate.
- Document required vs optional settings, service URLs, model identifiers, feature flags, logging settings, timeouts, and provider selections. Validate missing/invalid configuration at startup.
- Do not create real paid-service credentials or enable paid providers unless explicitly approved.

## 6. Git and GitHub readiness (mandatory)
- Initialize Git if needed. Create `.gitignore` **before** adding files. At minimum ignore `.env`, `.env.*` (but explicitly allow `.env.example`), `.venv/`, `venv/`, `__pycache__/`, `*.py[cod]`, `.pytest_cache/`, `.mypy_cache/`, `.ruff_cache/`, `.coverage`, `htmlcov/`, `.streamlit/secrets.toml`, local logs, generated data, vector indexes, model weights, database volumes, temporary files, and editor-specific local state.
- Do **not** ignore `AGENTS.md`, `requirements.txt`, `pyproject.toml`, `uv.lock`, `Dockerfile`, `compose.yaml`, tests, docs, or safe sample data.
- Include `README.md`, `LICENSE` (ask which license if undecided), `.env.example`, setup instructions, architecture diagrams, API documentation, tests, CI configuration, sample commands, and a demonstration walkthrough.
- Keep synthetic-only data in the public repository; label it as synthetic. Check for secrets and unexpectedly large binaries before commits.
- Use clear commits and a meaningful repository structure. Never force-push or publish to GitHub without explicit permission.

## 7. Coding conventions, readability, and handover (mandatory)
- Follow PEP 8: **classes use PascalCase / UpperCamelCase** (`FinancialAnalysisAgent`), **functions, methods, variables, modules use snake_case** (`calculate_interest_coverage`), and constants use `UPPER_SNAKE_CASE`.
- Use type hints, small cohesive functions, clear module boundaries, Pydantic schemas at boundaries, and dependency injection.
- Add concise module docstrings, public class/function docstrings, and explanatory comments for non-obvious business rules, orchestration decisions, formulas, error recovery, and security checks. Explain *why*, not every obvious line.
- Write maintainable code that a junior engineer can operate: include architecture notes, examples, local debugging instructions, operational runbooks, and common failure scenarios.
- Avoid excessive boilerplate, copy-pasted comments, broad `except Exception` blocks, and silent failures.

## 8. Error handling and logging (mandatory)
- Every meaningful function, API handler, workflow node, and tool must have an explicit failure contract: validation, propagated typed exceptions, or handling at a clearly defined boundary. **Do not wrap every trivial helper in redundant try/except**; catch errors where they can be meaningfully handled.
- Use structured Python logging with consistent correlation fields such as `request_id`, `investigation_id`, `borrower_id` (only where authorized), `agent`, `tool`, `duration_ms`, and outcome. Initialize logging centrally; do not use `print()` for operational logs.
- Log entry/exit and useful diagnostics at workflow/tool boundaries, not noisy per-line messages. Use `logger.exception(...)` when catching unexpected failures at a boundary.
- Redact secrets, sensitive document contents, prompts containing sensitive data, and personally identifying information. Do not log raw credentials or complete financial documents.
- Define timeouts, bounded retries with jitter for transient errors, idempotency for state-changing operations, failure taxonomy, graceful degradation, and explicit escalation. Never retry non-idempotent side effects blindly.
- Expose actionable, sanitized API errors. Preserve stack traces in secure logs, not in user-facing responses.

## 9. Required project architecture and behavior
- Python 3.12, FastAPI, LangGraph, PostgreSQL, Qdrant, Ollama, Streamlit, Docker Compose.
- Build a **simple Streamlit UI** for investigation requests, evidence-backed results, investigation history, and authorized human review.
- Generate **reproducible synthetic financial records and synthetic documents with Python**, using configurable random seeds and known anomaly labels. Never require real customer data.
- Use deterministic Python tools for financial ratios, trends, stress scenarios, and covenant decisions. The LLM may explain findings but must not authoritatively calculate compliance or make lending decisions.
- Implement **at least one actual MCP use case**: a local read-only financial data or trend lookup exposed via an MCP server and invoked through an MCP client in the investigation workflow. Include integration tests proving protocol-based invocation. Do not call a plain Python function 'MCP'.
- Implement **query/task routing with at least two configurable local model profiles**: a lightweight model for simple language tasks and a stronger model for complex investigation/report synthesis. Allow deterministic tasks to bypass models. Benchmark models against available hardware before fixing identifiers.
- Use provider interfaces/adapters for LLM, embeddings, vector store, reranker, and guardrails so paid/cloud alternatives can be added later with minimal application-code changes. Do not build or deploy all alternatives now.
- Implement an end-to-end RAG pipeline: ingestion, native PDF text/table extraction, validation, structure-aware chunking, metadata/provenance, embeddings, hybrid dense+BM25 retrieval, fusion, reranking, context assembly, grounded generation, citation checks, and retrieval evaluation.
- For images, charts, and graphs: start with native extraction and table parsing; evaluate selective image/chart extraction or OCR as an advanced feature when it adds measurable value without significant cost escalation. Flag unreadable visual content rather than inventing facts.
- Use explicit LangGraph state schemas, bounded steps, checkpoints, review/approval pauses, resumability, and auditable outcomes. Enforce borrower-scoped retrieval and tool authorization in trusted code, not solely in prompts.
- Do not introduce Kubernetes, unnecessary brokers, autonomous lending actions, or expensive always-on infrastructure for MVP.

## 10. Docker and local deployment (mandatory)
- Create a **`Dockerfile`** for the Python application with a supported Python 3.12 base image, reproducible dependency installation, non-root execution where practical, appropriate health checks, and no embedded secrets.
- Create **`compose.yaml`** to orchestrate the application and required supporting services (for example PostgreSQL and Qdrant), with named volumes, health checks, service dependencies, configurable ports, and environment variables. Add a Streamlit service if separate from the API container.
- Clarify that a single Dockerfile cannot safely or cleanly run *all resources* as one container: use **Docker Compose for multiple services**. Ollama may run on the host for local GPU access, or as an explicitly documented optional Compose service if feasible.
- Include `.dockerignore` to exclude `.env`, `.venv`, Git metadata, caches, generated data, credentials, and local model weights from image build contexts.
- Provide documented commands to build, start, inspect logs, check health, stop, and reset local services. Never delete named volumes without explicit user approval.
- Validate Docker startup and end-to-end service connectivity when the runtime is available. If Docker is unavailable, report the unverified steps.

## 11. API, data, security, and evaluation standards
- Define versioned REST endpoints with Pydantic request/response schemas, validation, documented status codes, OpenAPI docs, and consistent error responses.
- Persist canonical borrower/period financial data, source versions, covenant rules, investigation state, evidence provenance, review decisions, and audit events. Use migrations.
- Treat retrieved documents and tool output as untrusted data. Enforce borrower isolation, least-privilege tools, prompt-injection defenses, output validation, and reviewer authorization.
- Include unit, integration, contract, workflow, RAG retrieval, adversarial/security, and end-to-end tests. Test deterministic calculation edge cases and covenant boundaries.
- Maintain a requirement-to-test matrix using IDs from the specification. Track retrieval relevance, citation correctness, unsupported claims, workflow completion, tool failures, model routing, cost, and latency.
- Establish measurable acceptance criteria before declaring any milestone complete. Do not invent successful metrics or benchmark numbers.
- Prefer local/free services and record actual infrastructure/model resource requirements and measured costs where available. Label estimates as assumptions.

## 12. Milestone completion checklist
For each milestone, provide:
1. Requirements implemented (IDs) and architectural decisions made.
2. Files created/changed and why.
3. Dependency changes, including synchronized `pyproject.toml`, `uv.lock`, and `requirements.txt`.
4. `.env.example` changes and any local `.env` setup instructions (never reveal secrets).
5. Tests, lint/type checks, and Docker validation actually run, with pass/fail results.
6. Known limitations, security risks, open decisions, and next milestone.
7. Clear local run instructions suitable for a junior engineer and GitHub reviewer.

**Initial instruction:** Read the two `docs/` files and this `AGENTS.md`; audit the environment and requirements; propose the plan; **do not write application code until approved**.
