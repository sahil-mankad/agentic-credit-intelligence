"""Typed failure taxonomy used by workflow and API boundaries."""

from enum import StrEnum

from pydantic import BaseModel, ConfigDict


class FailureCode(StrEnum):
    """Actionable failure categories."""

    VALIDATION = "validation_failure"
    AUTHORIZATION = "authorization_failure"
    DEPENDENCY_UNAVAILABLE = "dependency_unavailable"
    TIMEOUT = "timeout"
    RETRY_EXHAUSTED = "retry_exhausted"
    EVIDENCE_INSUFFICIENT = "evidence_insufficient"
    INTERNAL = "internal_failure"


class FailureRecord(BaseModel):
    """Sanitized failure record suitable for audit and user-facing mapping."""

    model_config = ConfigDict(frozen=True)

    code: FailureCode
    message: str
    retryable: bool
    escalate: bool


def classify_failure(exc: BaseException) -> FailureRecord:
    """Map known boundary exceptions to deterministic retry/escalation behavior."""

    if isinstance(exc, (ConnectionError, OSError)):
        return FailureRecord(
            code=FailureCode.DEPENDENCY_UNAVAILABLE,
            message="dependency unavailable",
            retryable=True,
            escalate=True,
        )
    if isinstance(exc, TimeoutError):
        return FailureRecord(
            code=FailureCode.TIMEOUT,
            message="dependency timed out",
            retryable=True,
            escalate=True,
        )
    if isinstance(exc, PermissionError):
        return FailureRecord(
            code=FailureCode.AUTHORIZATION,
            message="authorization failed",
            retryable=False,
            escalate=True,
        )
    if isinstance(exc, ValueError):
        return FailureRecord(
            code=FailureCode.VALIDATION,
            message="input validation failed",
            retryable=False,
            escalate=True,
        )
    return FailureRecord(
        code=FailureCode.INTERNAL,
        message="unexpected internal failure",
        retryable=False,
        escalate=True,
    )
