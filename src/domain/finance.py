"""Deterministic financial ratios, trends, covenants, and risk states."""

from datetime import date
from decimal import Decimal
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from src.domain.models import CovenantOperator, CovenantRule, FinancialStatement


class Availability(StrEnum):
    """Availability state for a calculated value."""

    AVAILABLE = "available"
    UNAVAILABLE = "unavailable"


class RatioResult(BaseModel):
    """A ratio with explicit denominator and provenance state."""

    model_config = ConfigDict(frozen=True)

    name: str
    value: Decimal | None
    status: Availability
    reason: str | None = None


class TrendResult(BaseModel):
    """Period-over-period change with explicit unavailable handling."""

    model_config = ConfigDict(frozen=True)

    name: str
    value: Decimal | None
    status: Availability
    from_period: date | None = None
    to_period: date | None = None
    reason: str | None = None


class CovenantStatus(StrEnum):
    """Deterministic covenant outcome."""

    PASS = "pass"
    BREACH = "breach"
    UNKNOWN = "unknown"


class CovenantEvaluation(BaseModel):
    """Covenant result containing the applied rule and actual value."""

    model_config = ConfigDict(frozen=True)

    rule_id: str
    metric: str
    status: CovenantStatus
    actual: Decimal | None
    threshold: Decimal
    evidence_ref: str
    reason: str | None = None


class RiskBand(StrEnum):
    """Configurable non-probabilistic risk band."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    UNKNOWN = "unknown"


class RiskPolicy(BaseModel):
    """Explicit prototype mapping from deterministic alerts to risk bands."""

    model_config = ConfigDict(frozen=True)

    medium_alert_count: int = Field(default=1, ge=1)
    high_alert_count: int = Field(default=2, ge=2)


def _ratio(name: str, numerator: Decimal, denominator: Decimal) -> RatioResult:
    if denominator <= 0:
        return RatioResult(
            name=name,
            value=None,
            status=Availability.UNAVAILABLE,
            reason="denominator must be positive",
        )
    return RatioResult(
        name=name,
        value=(numerator / denominator).quantize(Decimal("0.0001")),
        status=Availability.AVAILABLE,
    )


def calculate_ratios(statement: FinancialStatement) -> tuple[RatioResult, ...]:
    """Calculate period ratios without imputing missing values or denominators."""

    ratios = [
        _ratio("debt_to_ebitda", statement.debt, statement.ebitda),
        _ratio("current_ratio", statement.current_assets, statement.current_liabilities),
    ]
    if statement.interest_expense is None:
        ratios.append(
            RatioResult(
                name="interest_coverage",
                value=None,
                status=Availability.UNAVAILABLE,
                reason="interest expense is missing",
            )
        )
    else:
        ratios.append(_ratio("interest_coverage", statement.ebitda, statement.interest_expense))
    return tuple(ratios)


def calculate_trends(
    previous: FinancialStatement, current: FinancialStatement
) -> tuple[TrendResult, ...]:
    """Calculate relative changes between two ordered reporting periods."""

    if previous.period >= current.period:
        raise ValueError("previous period must precede current period")

    trends: list[TrendResult] = []
    for name, old_value, new_value in (
        ("revenue_growth", previous.revenue, current.revenue),
        ("ebitda_growth", previous.ebitda, current.ebitda),
        ("operating_cash_flow_growth", previous.operating_cash_flow, current.operating_cash_flow),
        ("debt_growth", previous.debt, current.debt),
    ):
        if old_value == 0:
            trends.append(
                TrendResult(
                    name=name,
                    value=None,
                    status=Availability.UNAVAILABLE,
                    from_period=previous.period,
                    to_period=current.period,
                    reason="previous value is zero",
                )
            )
        else:
            trends.append(
                TrendResult(
                    name=name,
                    value=((new_value - old_value) / abs(old_value)).quantize(Decimal("0.0001")),
                    status=Availability.AVAILABLE,
                    from_period=previous.period,
                    to_period=current.period,
                )
            )
    return tuple(trends)


def _metric_value(statement: FinancialStatement, metric: str) -> Decimal | None:
    ratios = {ratio.name: ratio for ratio in calculate_ratios(statement)}
    if metric in ratios:
        return ratios[metric].value
    try:
        value = getattr(statement, metric)
    except AttributeError:
        return None
    return value if isinstance(value, Decimal) else None


def _matches(actual: Decimal, operator: CovenantOperator, threshold: Decimal) -> bool:
    return {
        CovenantOperator.GREATER_THAN_OR_EQUAL: actual >= threshold,
        CovenantOperator.LESS_THAN_OR_EQUAL: actual <= threshold,
        CovenantOperator.GREATER_THAN: actual > threshold,
        CovenantOperator.LESS_THAN: actual < threshold,
        CovenantOperator.EQUAL: actual == threshold,
    }[operator]


def evaluate_covenant(
    statement: FinancialStatement, rule: CovenantRule
) -> CovenantEvaluation:
    """Evaluate one effective covenant rule without LLM involvement."""

    actual = _metric_value(statement, rule.metric)
    evidence_ref = f"{statement.source_id}:period={statement.period.isoformat()}"
    if actual is None:
        return CovenantEvaluation(
            rule_id=rule.rule_id,
            metric=rule.metric,
            status=CovenantStatus.UNKNOWN,
            actual=None,
            threshold=rule.threshold,
            evidence_ref=evidence_ref,
            reason="metric unavailable or not defined",
        )
    status = (
        CovenantStatus.PASS
        if _matches(actual, rule.operator, rule.threshold)
        else CovenantStatus.BREACH
    )
    return CovenantEvaluation(
        rule_id=rule.rule_id,
        metric=rule.metric,
        status=status,
        actual=actual,
        threshold=rule.threshold,
        evidence_ref=evidence_ref,
    )


def classify_risk(
    covenant_results: tuple[CovenantEvaluation, ...],
    ratios: tuple[RatioResult, ...],
    policy: RiskPolicy,
) -> RiskBand:
    """Classify deterministic alerts, preserving UNKNOWN when evidence is insufficient."""

    if any(result.status is CovenantStatus.UNKNOWN for result in covenant_results) or any(
        ratio.status is Availability.UNAVAILABLE for ratio in ratios
    ):
        return RiskBand.UNKNOWN
    alert_count = sum(result.status is CovenantStatus.BREACH for result in covenant_results)
    if alert_count >= policy.high_alert_count:
        return RiskBand.HIGH
    if alert_count >= policy.medium_alert_count:
        return RiskBand.MEDIUM
    return RiskBand.LOW
