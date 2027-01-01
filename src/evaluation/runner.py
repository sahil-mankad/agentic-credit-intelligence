"""Deterministic golden-case evaluation runner."""

from collections.abc import Iterable

from src.data_gen.generator import generate_dataset
from src.domain.models import ScenarioName
from src.evaluation.models import CaseResult, EvaluationSummary, GoldenCase


def default_cases() -> tuple[GoldenCase, ...]:
    """Return a small deterministic smoke suite for local/CI execution."""

    return (
        GoldenCase(
            case_id="stable-smoke",
            seed=42,
            scenario="stable",
            expected_labels={"BRW-0001": ()},
        ),
        GoldenCase(
            case_id="cashflow-smoke",
            seed=43,
            scenario="declining_cashflow",
            expected_labels={"BRW-0001": ("declining_cashflow",)},
        ),
        GoldenCase(
            case_id="covenant-smoke",
            seed=44,
            scenario="covenant_breach",
            expected_labels={"BRW-0001": ("covenant_breach",)},
        ),
    )


def run_golden_cases(cases: Iterable[GoldenCase]) -> EvaluationSummary:
    """Run seeded fixture checks without invoking an LLM or external service."""

    results: list[CaseResult] = []
    for case in cases:
        try:
            dataset = generate_dataset(
                seed=case.seed,
                borrower_count=case.borrower_count,
                periods=case.periods,
                scenario=ScenarioName(case.scenario),
            )
            actual = dataset.manifest.expected_labels
            passed = actual == case.expected_labels
            results.append(
                CaseResult(
                    case_id=case.case_id,
                    passed=passed,
                    expected_labels=case.expected_labels,
                    actual_labels=actual,
                    failure=None if passed else "scenario labels differ",
                )
            )
        except (ValueError, TypeError) as exc:
            results.append(
                CaseResult(
                    case_id=case.case_id,
                    passed=False,
                    expected_labels=case.expected_labels,
                    actual_labels={},
                    failure=str(exc),
                )
            )
    passed_cases = sum(result.passed for result in results)
    total_cases = len(results)
    return EvaluationSummary(
        total_cases=total_cases,
        passed_cases=passed_cases,
        failed_cases=total_cases - passed_cases,
        pass_rate=passed_cases / total_cases if total_cases else 1.0,
        results=tuple(results),
    )


if __name__ == "__main__":
    print(run_golden_cases(default_cases()).model_dump_json(indent=2))
