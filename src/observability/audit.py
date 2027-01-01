"""Redacted, hash-chained audit events for workflow and review boundaries."""

import hashlib
import json
import re
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field

SECRET_KEY_PATTERN = re.compile(r"(password|passwd|secret|token|api[_-]?key|authorization)", re.I)
SENSITIVE_KEY_PATTERN = re.compile(
    r"(prompt|document|excerpt|content|text|credential|reason)", re.I
)


def redact_value(value: Any, *, key: str = "") -> Any:
    """Redact credentials and sensitive content before it reaches audit storage."""

    if SECRET_KEY_PATTERN.search(key):
        return "[REDACTED]"
    if SENSITIVE_KEY_PATTERN.search(key):
        if isinstance(value, str):
            digest = hashlib.sha256(value.encode("utf-8")).hexdigest()
            return f"[HASHED:{digest}]"
        return "[REDACTED]"
    if isinstance(value, dict):
        return {
            str(item_key): redact_value(item_value, key=str(item_key))
            for item_key, item_value in value.items()
        }
    if isinstance(value, list):
        return [redact_value(item, key=key) for item in value]
    return value


class AuditEvent(BaseModel):
    """One append-only event with a tamper-evident chain hash."""

    model_config = ConfigDict(frozen=True)

    event_id: str = Field(default_factory=lambda: f"evt-{uuid4().hex[:12]}")
    occurred_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    event_type: str
    request_id: str | None = None
    run_id: str | None = None
    borrower_id: str | None = None
    payload: dict[str, Any]
    previous_hash: str
    event_hash: str


class AuditLog:
    """In-memory append-only audit sink for the M5 baseline."""

    def __init__(self) -> None:
        self._events: list[AuditEvent] = []

    @property
    def events(self) -> tuple[AuditEvent, ...]:
        """Return an immutable snapshot of stored events."""

        return tuple(self._events)

    def append(
        self,
        event_type: str,
        payload: dict[str, Any],
        *,
        request_id: str | None = None,
        run_id: str | None = None,
        borrower_id: str | None = None,
    ) -> AuditEvent:
        """Redact, hash, and append one event."""

        redacted_payload = redact_value(payload)
        previous_hash = self._events[-1].event_hash if self._events else "GENESIS"
        canonical = json.dumps(
            {
                "event_type": event_type,
                "request_id": request_id,
                "run_id": run_id,
                "borrower_id": borrower_id,
                "payload": redacted_payload,
                "previous_hash": previous_hash,
            },
            sort_keys=True,
            default=str,
        )
        event_hash = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        event = AuditEvent(
            event_type=event_type,
            request_id=request_id,
            run_id=run_id,
            borrower_id=borrower_id,
            payload=redacted_payload,
            previous_hash=previous_hash,
            event_hash=event_hash,
        )
        self._events.append(event)
        return event

    def verify_integrity(self) -> bool:
        """Verify ordering and hash links without mutating the log."""

        previous_hash = "GENESIS"
        for event in self._events:
            if event.previous_hash != previous_hash:
                return False
            canonical = json.dumps(
                {
                    "event_type": event.event_type,
                    "request_id": event.request_id,
                    "run_id": event.run_id,
                    "borrower_id": event.borrower_id,
                    "payload": event.payload,
                    "previous_hash": event.previous_hash,
                },
                sort_keys=True,
                default=str,
            )
            if hashlib.sha256(canonical.encode("utf-8")).hexdigest() != event.event_hash:
                return False
            previous_hash = event.event_hash
        return True
