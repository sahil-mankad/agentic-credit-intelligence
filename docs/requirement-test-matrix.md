# Requirement-to-test traceability matrix

This matrix preserves the requirement IDs from the technical specification. Rows are extended as
milestones implement additional behavior.

| Requirement | Test coverage | Current status |
|---|---|---|
| FR-01 | `tests/unit/test_generator.py`, domain schema validation | M1 complete |
| FR-02 | `tests/unit/test_generator.py::test_same_seed_produces_same_fixture_manifest_and_values` | M1 complete |
| FR-03 | `tests/unit/test_finance.py` ratio and covenant boundary tests | M1 complete |
| FR-04 | `tests/unit/test_finance.py::test_missing_covenant_metric_is_unknown_and_risk_abstains` | M1 complete |
| FR-05 | `tests/integration/test_mcp_and_graph.py::test_graph_runs_deterministic_analysis_and_mcp` | M3 complete |
| FR-06 | LangGraph thread ID and `MemorySaver` workflow state | M3 baseline complete |
| FR-07 | `tests/unit/test_rag.py::test_extraction_preserves_pages_and_chunk_provenance` | M2 complete |
| FR-08 | `tests/unit/test_rag.py::test_hybrid_retrieval_is_borrower_scoped` and citation tests | M2 baseline complete |
| FR-09 | `tests/integration/test_mcp_and_graph.py::test_router_bypasses_models_for_finance` | M3 complete |
| FR-10 | Configurable `OllamaChatProvider` adapter and routing tests | M3 baseline complete |
| FR-11 | `tests/integration/test_mcp_and_graph.py::test_mcp_protocol_discovers_and_invokes_financial_history` | M3 complete |
| FR-12 | `tests/integration/test_api.py::test_investigation_to_human_review_journey` | M4 baseline complete |
| FR-13 | API findings/report DTOs plus citation tests | M4 baseline complete |
| FR-14 | `tests/unit/test_m5_security_and_evaluation.py::test_audit_redacts_sensitive_content_and_preserves_chain_integrity` | M5 baseline complete |
| FR-15 | `apps/ui/streamlit_app.py` polling journey | M4 baseline complete |
| FR-16 | `tests/integration/test_api.py` versioned endpoint tests | M4 baseline complete |
| FR-17 | `tests/unit/test_m5_security_and_evaluation.py` and `src/evaluation/runner.py` | M5 baseline complete |
| FR-18 | Docker bootstrap tests | Pending M6 |
| AF-01 | Visual extraction benchmark | Deferred |
