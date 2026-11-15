"""Typed domain contracts for synthetic corporate-credit fixtures."""

from datetime import date
from decimal import Decimal
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class ScenarioName(StrEnum):
    """Supported deterministic fixture scenarios."""

    STABLE = "stable"
    DECLINING_CASHFLOW = "declining_cashflow"
    COVENANT_BREACH = "covenant_breach"
    MISSING_INTEREST = "missing_interest"


class Borrower(BaseModel):
    """Synthetic borrower identity; real customer data is out of scope."""

    model_config = ConfigDict(frozen=True)

    borrower_id: str = Field(pattern=r"^BRW-[0-9]{4}$")
    name: str
    sector: str
    synthetic: bool = True


class FinancialStatement(BaseModel):
    """One synthetic reporting-period financial statement."""

    model_config = ConfigDict(frozen=True)

    borrower_id: str
    period: date
    currency: str = "INR"
    unit: str = "crore"
    revenue: Decimal = Field(ge=0)
    ebitda: Decimal
    debt: Decimal = Field(ge=0)
    cash: Decimal = Field(ge=0)
    operating_cash_flow: Decimal
    interest_expense: Decimal | None = Field(default=None, ge=0)
    current_assets: Decimal = Field(ge=0)
    current_liabilities: Decimal = Field(ge=0)
    source_id: str
    version: int = Field(default=1, ge=1)


class CovenantOperator(StrEnum):
    """Operators supported by the deterministic covenant evaluator."""

    GREATER_THAN_OR_EQUAL = ">="
    LESS_THAN_OR_EQUAL = "<="
    GREATER_THAN = ">"
    LESS_THAN = "<"
    EQUAL = "=="


class CovenantRule(BaseModel):
    """Versioned covenant rule with an explicit metric definition."""

    model_config = ConfigDict(frozen=True)

    rule_id: str
    borrower_id: str
    metric: str
    operator: CovenantOperator
    threshold: Decimal
    agreement_version: int = Field(default=1, ge=1)
    effective_from: date
    effective_to: date | None = None


class SyntheticDocument(BaseModel):
    """Synthetic agreement or financial-report document and its provenance."""

    model_config = ConfigDict(frozen=True)

    document_id: str
    borrower_id: str
    document_type: str
    report_period: date
    version: int = Field(default=1, ge=1)
    text: str = Field(min_length=1)
    pdf_bytes: bytes = Field(min_length=1)


class ScenarioManifest(BaseModel):
    """Ground-truth labels used by deterministic evaluation fixtures."""

    model_config = ConfigDict(frozen=True)

    seed: int
    scenario: ScenarioName
    borrower_ids: tuple[str, ...]
    expected_labels: dict[str, tuple[str, ...]]


class SyntheticDataset(BaseModel):
    """Complete reproducible fixture set returned by the generator."""

    borrowers: tuple[Borrower, ...]
    statements: tuple[FinancialStatement, ...]
    covenants: tuple[CovenantRule, ...]
    documents: tuple[SyntheticDocument, ...]
    manifest: ScenarioManifest
