"""Seeded synthetic corporate-credit dataset generator."""

import calendar
from datetime import date
from decimal import Decimal
from random import Random
from typing import cast

import pymupdf

from src.domain.models import (
    Borrower,
    CovenantOperator,
    CovenantRule,
    FinancialStatement,
    ScenarioManifest,
    ScenarioName,
    SyntheticDataset,
    SyntheticDocument,
)


def _pdf_bytes(text: str) -> bytes:
    document = pymupdf.open()  # type: ignore[no-untyped-call]
    page = document.new_page()
    page.insert_text((50, 70), text, fontsize=10)
    data = cast(bytes, document.tobytes())  # type: ignore[no-untyped-call]
    document.close()  # type: ignore[no-untyped-call]
    return data


def generate_dataset(
    *, seed: int = 42, borrower_count: int = 3, periods: int = 4,
    scenario: ScenarioName = ScenarioName.STABLE,
) -> SyntheticDataset:
    """Generate coherent synthetic borrowers, statements, covenants, and PDF documents."""

    if borrower_count < 1 or periods < 2:
        raise ValueError("borrower_count must be positive and periods must be at least 2")

    rng = Random(seed)
    borrowers: list[Borrower] = []
    statements: list[FinancialStatement] = []
    covenants: list[CovenantRule] = []
    documents: list[SyntheticDocument] = []
    expected_labels: dict[str, tuple[str, ...]] = {}

    for borrower_number in range(1, borrower_count + 1):
        borrower_id = f"BRW-{borrower_number:04d}"
        borrower = Borrower(
            borrower_id=borrower_id,
            name=f"Synthetic Holdings {borrower_number}",
            sector=("Manufacturing", "Services", "Logistics")[borrower_number % 3],
        )
        borrowers.append(borrower)
        labels: list[str] = []
        base_revenue = Decimal(rng.randint(900, 1400))
        base_ebitda = (base_revenue * Decimal("0.18")).quantize(Decimal("0.01"))
        base_debt = Decimal(rng.randint(500, 850))
        base_cash = Decimal(rng.randint(100, 250))

        for period_number in range(periods):
            quarter = period_number % 4
            year = 2025 + period_number // 4
            month = 3 * (quarter + 1)
            period = date(year, month, calendar.monthrange(year, month)[1])
            revenue = base_revenue * (Decimal("1.02") ** period_number)
            ebitda = base_ebitda * (Decimal("1.01") ** period_number)
            debt = base_debt * (Decimal("0.99") ** period_number)
            cash = base_cash * (Decimal("1.01") ** period_number)
            operating_cash_flow = ebitda * Decimal("0.80")
            interest_expense: Decimal | None = Decimal("35")

            if scenario is ScenarioName.DECLINING_CASHFLOW and period_number >= periods - 2:
                operating_cash_flow *= Decimal("0.45")
                labels.append("declining_cashflow")
            if scenario is ScenarioName.COVENANT_BREACH and period_number == periods - 1:
                debt = base_ebitda * Decimal("5.00")
                labels.append("covenant_breach")
            if scenario is ScenarioName.MISSING_INTEREST and period_number == periods - 1:
                interest_expense = None
                labels.append("missing_interest")

            source_id = f"FS-{borrower_id}-{period.isoformat()}"
            statements.append(
                FinancialStatement(
                    borrower_id=borrower_id,
                    period=period,
                    revenue=revenue.quantize(Decimal("0.01")),
                    ebitda=ebitda.quantize(Decimal("0.01")),
                    debt=debt.quantize(Decimal("0.01")),
                    cash=cash.quantize(Decimal("0.01")),
                    operating_cash_flow=operating_cash_flow.quantize(Decimal("0.01")),
                    interest_expense=interest_expense,
                    current_assets=(cash * Decimal("1.8")).quantize(Decimal("0.01")),
                    current_liabilities=(cash * Decimal("1.2")).quantize(Decimal("0.01")),
                    source_id=source_id,
                )
            )
            report_text = (
                f"Synthetic financial report for {borrower.name}. Period: {period}. "
                f"Revenue: {revenue:.2f} INR crore. EBITDA: {ebitda:.2f} INR crore. "
                f"Debt: {debt:.2f} INR crore. "
                f"Operating cash flow: {operating_cash_flow:.2f} INR crore."
            )
            documents.append(
                SyntheticDocument(
                    document_id=f"DOC-{source_id}",
                    borrower_id=borrower_id,
                    document_type="financial_report",
                    report_period=period,
                    text=report_text,
                    pdf_bytes=_pdf_bytes(report_text),
                )
            )

        covenants.append(
            CovenantRule(
                rule_id=f"COV-{borrower_id}-01",
                borrower_id=borrower_id,
                metric="debt_to_ebitda",
                operator=CovenantOperator.LESS_THAN_OR_EQUAL,
                threshold=Decimal("4.00"),
                effective_from=date(2025, 3, 31),
            )
        )
        agreement_text = (
            f"Synthetic loan agreement for {borrower.name}. Debt to EBITDA must be <= 4.00."
        )
        documents.append(
            SyntheticDocument(
                document_id=f"AGR-{borrower_id}-01",
                borrower_id=borrower_id,
                document_type="loan_agreement",
                report_period=date(2025, 3, 31),
                text=agreement_text,
                pdf_bytes=_pdf_bytes(agreement_text),
            )
        )
        expected_labels[borrower_id] = tuple(sorted(set(labels)))

    return SyntheticDataset(
        borrowers=tuple(borrowers),
        statements=tuple(statements),
        covenants=tuple(covenants),
        documents=tuple(documents),
        manifest=ScenarioManifest(
            seed=seed,
            scenario=scenario,
            borrower_ids=tuple(b.borrower_id for b in borrowers),
            expected_labels=expected_labels,
        ),
    )
