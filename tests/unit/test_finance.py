"""Boundary tests for deterministic financial calculations."""

from datetime import date
from decimal import Decimal

import pytest

from src.domain.finance import (
    Availability,
    CovenantStatus,
    RiskBand,
    RiskPolicy,
    calculate_ratios,
    calculate_trends,
    classify_risk,
    evaluate_covenant,
)
from src.domain.models import CovenantOperator, CovenantRule, FinancialStatement


def statement(**overrides: object) -> FinancialStatement:
    values: dict[str, object] = {
        "borrower_id": "BRW-0001",
        "period": date(2025, 3, 31),
        "revenue": Decimal("100"),
        "ebitda": Decimal("20"),
        "debt": Decimal("60"),
        "cash": Decimal("10"),
        "operating_cash_flow": Decimal("15"),
        "interest_expense": Decimal("5"),
        "current_assets": Decimal("20"),
        "current_liabilities": Decimal("10"),
        "source_id": "FS-1",
    }
    values.update(overrides)
    return FinancialStatement(**values)


def test_ratios_are_deterministic() -> None:
    results = {result.name: result for result in calculate_ratios(statement())}

    assert results["debt_to_ebitda"].value == Decimal("3.0000")
    assert results["interest_coverage"].value == Decimal("4.0000")
    assert results["current_ratio"].value == Decimal("2.0000")


def test_missing_or_zero_denominator_is_unavailable() -> None:
    results = {
        result.name: result
        for result in calculate_ratios(statement(interest_expense=None, ebitda=0))
    }

    assert results["debt_to_ebitda"].status is Availability.UNAVAILABLE
    assert results["interest_coverage"].status is Availability.UNAVAILABLE


def test_trend_requires_ordered_periods() -> None:
    with pytest.raises(ValueError, match="previous period"):
        calculate_trends(statement(), statement(period=date(2025, 3, 31)))


def test_covenant_boundary_and_breach() -> None:
    rule = CovenantRule(
        rule_id="COV-1",
        borrower_id="BRW-0001",
        metric="debt_to_ebitda",
        operator=CovenantOperator.LESS_THAN_OR_EQUAL,
        threshold=Decimal("3.00"),
        effective_from=date(2025, 1, 1),
    )
    boundary = evaluate_covenant(statement(), rule)
    breach = evaluate_covenant(statement(debt=Decimal("60.02")), rule)

    assert boundary.status is CovenantStatus.PASS
    assert breach.status is CovenantStatus.BREACH


def test_missing_covenant_metric_is_unknown_and_risk_abstains() -> None:
    rule = CovenantRule(
        rule_id="COV-1",
        borrower_id="BRW-0001",
        metric="interest_coverage",
        operator=CovenantOperator.GREATER_THAN_OR_EQUAL,
        threshold=Decimal("3.00"),
        effective_from=date(2025, 1, 1),
    )
    result = evaluate_covenant(statement(interest_expense=None), rule)

    assert result.status is CovenantStatus.UNKNOWN
    assert (
        classify_risk((result,), calculate_ratios(statement(interest_expense=None)), RiskPolicy())
        is RiskBand.UNKNOWN
    )
