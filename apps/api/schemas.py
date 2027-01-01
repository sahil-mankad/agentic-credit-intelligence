"""Versioned API request and response models."""

from datetime import date, datetime
from enum import StrEnum

from pydantic import BaseModel, Field


class InvestigationCreate(BaseModel):
    """Request to start an investigation for one borrower-period pair."""

    borrower_id: str = Field(pattern=r"^BRW-[0-9]{4}$")
    period: date
    trigger: str = Field(min_length=1, max_length=80)
    idempotency_key: str = Field(min_length=8, max_length=128)


class InvestigationAccepted(BaseModel):
    """Asynchronous investigation acknowledgement."""

    run_id: str
    status: str
    request_id: str


class InvestigationStatusResponse(BaseModel):
    """Investigation progress and result summary."""

    run_id: str
    borrower_id: str
    period: date
    status: str
    progress: int = Field(ge=0, le=100)
    risk_band: str | None = None
    report_id: str | None = None
    error: str | None = None


class FindingResponse(BaseModel):
    """Evidence-backed finding returned to an authorized analyst."""

    finding_id: str
    claim: str
    severity: str
    uncertainty: str
    evidence_refs: list[str]


class ReportResponse(BaseModel):
    """Reviewable report with optimistic-lock version."""

    report_id: str
    run_id: str
    borrower_id: str
    period: date
    status: str
    risk_band: str
    findings: list[FindingResponse]
    version: int
    review_status: str


class ReviewAction(StrEnum):
    """Allowed human review actions."""

    APPROVED = "approved"
    REJECTED = "rejected"
    REVISION_REQUESTED = "revision_requested"


class ReviewRequest(BaseModel):
    """Optimistic-lock and idempotency fields for a review decision."""

    action: ReviewAction
    reason: str = Field(min_length=1, max_length=2000)
    expected_version: int = Field(ge=1)
    idempotency_key: str = Field(min_length=8, max_length=128)


class ReviewResponse(BaseModel):
    """Review event acknowledgement."""

    report_id: str
    action: ReviewAction
    review_status: str
    version: int
    reviewed_at: datetime


class HistoryPoint(BaseModel):
    """Borrower history point exposed by the scoped API."""

    period: date
    revenue: float
    ebitda: float
    debt: float
    risk_band: str | None = None


class ErrorResponse(BaseModel):
    """Sanitized consistent API error."""

    code: str
    message: str
    request_id: str
