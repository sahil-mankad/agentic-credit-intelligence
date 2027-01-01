"""Typed evaluation cases, results, and aggregate metrics."""

from pydantic import BaseModel, ConfigDict, Field


class GoldenCase(BaseModel):
    """One deterministic synthetic evaluation case."""

    model_config = ConfigDict(frozen=True)

    case_id: str
    seed: int
    scenario: str
    borrower_count: int = Field(default=1, ge=1)
    periods: int = Field(default=4, ge=2)
    expected_labels: dict[str, tuple[str, ...]]


class CaseResult(BaseModel):
    """Outcome of one golden case."""

    model_config = ConfigDict(frozen=True)

    case_id: str
    passed: bool
    expected_labels: dict[str, tuple[str, ...]]
    actual_labels: dict[str, tuple[str, ...]]
    failure: str | None = None


class EvaluationSummary(BaseModel):
    """Aggregate evaluation report suitable for CI output."""

    model_config = ConfigDict(frozen=True)

    total_cases: int
    passed_cases: int
    failed_cases: int
    pass_rate: float
    results: tuple[CaseResult, ...]
