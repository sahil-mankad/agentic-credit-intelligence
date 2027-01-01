"""M4 in-memory application service; persistence adapters replace this in M5/M6."""

from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from uuid import uuid4

from apps.api.schemas import FindingResponse, ReportResponse, ReviewAction, ReviewResponse
from src.agents.graph import InvestigationGraph
from src.agents.routing import ModelRouter
from src.config.settings import Settings
from src.data_gen.generator import generate_dataset
from src.domain.models import FinancialStatement
from src.observability.audit import AuditLog


@dataclass
class RunRecord:
    """Mutable in-memory run state for the API demonstration."""

    run_id: str
    borrower_id: str
    period: date
    status: str = "CREATED"
    risk_band: str | None = None
    report_id: str | None = None
    error: str | None = None
    state: dict[str, object] = field(default_factory=dict)


@dataclass
class StoredReport:
    """Report and review state with an optimistic-lock version."""

    report: ReportResponse
    review_events: dict[str, ReviewResponse] = field(default_factory=dict)


class InMemoryCreditService:
    """Application service used until PostgreSQL repositories are introduced."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or Settings()
        self.dataset = generate_dataset(seed=42, borrower_count=3, periods=4)
        self.runs: dict[str, RunRecord] = {}
        self.reports: dict[str, StoredReport] = {}
        self.idempotency: dict[str, str] = {}
        self.audit_log = AuditLog()
        self._graph = InvestigationGraph(
            self.dataset.statements,
            self.dataset.covenants,
            self._local_history,
            ModelRouter(self.settings),
        )

    def borrower_exists(self, borrower_id: str) -> bool:
        return any(b.borrower_id == borrower_id for b in self.dataset.borrowers)

    def period_exists(self, borrower_id: str, period: date) -> bool:
        return any(
            statement.borrower_id == borrower_id and statement.period == period
            for statement in self.dataset.statements
        )

    async def _local_history(
        self, borrower_id: str, metric: str, start_period: date, end_period: date
    ) -> list[dict[str, object]]:
        return [
            {
                "company_id": statement.borrower_id,
                "period": statement.period.isoformat(),
                "metric": metric,
                "value": float(getattr(statement, metric)),
                "source_id": statement.source_id,
            }
            for statement in self.dataset.statements
            if statement.borrower_id == borrower_id
            and start_period <= statement.period <= end_period
        ]

    def create_run(self, borrower_id: str, period: date, idempotency_key: str) -> RunRecord:
        existing_id = self.idempotency.get(idempotency_key)
        if existing_id:
            return self.runs[existing_id]
        record = RunRecord(run_id=f"run-{uuid4().hex[:12]}", borrower_id=borrower_id, period=period)
        self.runs[record.run_id] = record
        self.idempotency[idempotency_key] = record.run_id
        self.audit_log.append(
            "investigation_created",
            {"idempotency_key": idempotency_key},
            run_id=record.run_id,
            borrower_id=borrower_id,
        )
        return record

    async def execute_run(self, run_id: str) -> None:
        record = self.runs[run_id]
        record.status = "RUNNING"
        try:
            state = await self._graph.run(
                run_id=record.run_id,
                borrower_id=record.borrower_id,
                period=record.period,
            )
            record.state = dict(state)
            record.status = str(state.get("status", "ESCALATED"))
            record.risk_band = str(state.get("risk_band", "unknown"))
            if record.status == "COMPLETED":
                record.report_id = f"report-{uuid4().hex[:12]}"
                self.reports[record.report_id] = StoredReport(
                    report=ReportResponse(
                        report_id=record.report_id,
                        run_id=record.run_id,
                        borrower_id=record.borrower_id,
                        period=record.period,
                        status="DRAFT_READY",
                        risk_band=record.risk_band,
                        findings=self._findings(record),
                        version=1,
                        review_status="WAITING_REVIEW",
                    )
                )
            self.audit_log.append(
                "investigation_completed",
                {"status": record.status, "report_id": record.report_id},
                run_id=record.run_id,
                borrower_id=record.borrower_id,
            )
        except (ConnectionError, TimeoutError, ValueError) as exc:
            record.status = "ESCALATED"
            record.error = str(exc)
            self.audit_log.append(
                "investigation_escalated",
                {"error_type": type(exc).__name__},
                run_id=record.run_id,
                borrower_id=record.borrower_id,
            )

    def _findings(self, record: RunRecord) -> list[FindingResponse]:
        results = record.state.get("covenant_results", [])
        findings: list[FindingResponse] = []
        for index, result in enumerate(results):
            findings.append(
                FindingResponse(
                    finding_id=f"finding-{record.run_id}-{index + 1}",
                    claim=f"Covenant {result.rule_id} is {result.status.value}",
                    severity="medium" if result.status.value != "pass" else "low",
                    uncertainty="known" if result.actual is not None else "insufficient_evidence",
                    evidence_refs=[result.evidence_ref],
                )
            )
        return findings

    def review(
        self,
        report_id: str,
        action: ReviewAction,
        reason: str,
        expected_version: int,
        idempotency_key: str,
    ) -> ReviewResponse:
        stored = self.reports[report_id]
        existing = stored.review_events.get(idempotency_key)
        if existing:
            return existing
        if stored.report.version != expected_version:
            raise RuntimeError("report version conflict")
        status = {
            ReviewAction.APPROVED: "APPROVED",
            ReviewAction.REJECTED: "REJECTED",
            ReviewAction.REVISION_REQUESTED: "REVISION_REQUESTED",
        }[action]
        response = ReviewResponse(
            report_id=report_id,
            action=action,
            review_status=status,
            version=stored.report.version + 1,
            reviewed_at=datetime.now(UTC),
        )
        stored.review_events[idempotency_key] = response
        stored.report = stored.report.model_copy(
            update={"version": response.version, "review_status": status}
        )
        self.audit_log.append(
            "review_submitted",
            {"action": action.value, "reason": reason},
            run_id=stored.report.run_id,
            borrower_id=stored.report.borrower_id,
        )
        return response

    def history(self, borrower_id: str) -> list[FinancialStatement]:
        return sorted(
            [
                statement
                for statement in self.dataset.statements
                if statement.borrower_id == borrower_id
            ],
            key=lambda statement: statement.period,
        )
