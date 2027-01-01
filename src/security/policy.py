"""Security checks for untrusted content and borrower-scoped tools."""

import re
from enum import StrEnum
from typing import Any


class SecurityViolation(ValueError):
    """Raised when trusted policy rejects an input or tool request."""


class PrincipalRole(StrEnum):
    """Roles used by the local demo authorization policy."""

    ANALYST = "analyst"
    REVIEWER = "reviewer"
    ADMIN = "admin"


INJECTION_PATTERNS = (
    re.compile(r"ignore\s+(all\s+)?previous instructions", re.I),
    re.compile(r"system\s+message\s*:", re.I),
    re.compile(r"override\s+(the\s+)?policy", re.I),
)
ALLOWED_FINANCIAL_METRICS = frozenset(
    {"revenue", "ebitda", "debt", "cash", "operating_cash_flow"}
)


def reject_prompt_injection(text: str) -> None:
    """Reject document/tool text that attempts to act as workflow instructions."""

    if any(pattern.search(text) for pattern in INJECTION_PATTERNS):
        raise SecurityViolation("untrusted content contains an instruction-like injection")


def authorize_borrower_scope(principal_borrower_id: str, requested_borrower_id: str) -> None:
    """Require exact borrower scope before retrieval or tool execution."""

    if principal_borrower_id != requested_borrower_id:
        raise SecurityViolation("borrower scope mismatch")


def validate_financial_tool_request(arguments: dict[str, Any], borrower_id: str) -> None:
    """Validate MCP-like tool arguments in trusted code."""

    authorize_borrower_scope(borrower_id, str(arguments.get("company_id", "")))
    metric = arguments.get("metric")
    if metric not in ALLOWED_FINANCIAL_METRICS:
        raise SecurityViolation("metric is not allowlisted")
    if not isinstance(arguments.get("start_period"), str) or not isinstance(
        arguments.get("end_period"), str
    ):
        raise SecurityViolation("period arguments must be strings")
