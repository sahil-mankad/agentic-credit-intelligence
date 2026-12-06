"""Explicit LangGraph investigation state and status values."""

from datetime import date
from typing import TypedDict

from src.domain.finance import CovenantEvaluation, RatioResult, RiskBand


class InvestigationStatus:
    """String states used by the bounded investigation graph."""

    CREATED = "CREATED"
    VALIDATING = "VALIDATING"
    SCREENING = "SCREENING"
    SCREENED_CLEAR = "SCREENED_CLEAR"
    GATHERING_EVIDENCE = "GATHERING_EVIDENCE"
    ANALYZING = "ANALYZING"
    ESCALATED = "ESCALATED"
    COMPLETED = "COMPLETED"
    RETRYABLE_ERROR = "RETRYABLE_ERROR"


class InvestigationState(TypedDict, total=False):
    """Serializable graph state persisted at material transitions."""

    run_id: str
    borrower_id: str
    period: date
    status: str
    steps: int
    max_steps: int
    retry_count: int
    max_retries: int
    errors: list[str]
    ratios: list[RatioResult]
    covenant_results: list[CovenantEvaluation]
    mcp_history: list[dict[str, object]]
    risk_band: RiskBand
    route_decisions: list[dict[str, object]]
    outcome: str
