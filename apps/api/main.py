"""Versioned FastAPI application for analyst investigations and human review."""
# FastAPI's dependency declaration is intentionally expressed with Depends in route signatures.
# ruff: noqa: B008

from uuid import uuid4

from fastapi import BackgroundTasks, Depends, FastAPI, Header, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from apps.api.schemas import (
    ErrorResponse,
    FindingResponse,
    HistoryPoint,
    InvestigationAccepted,
    InvestigationCreate,
    InvestigationStatusResponse,
    ReportResponse,
    ReviewRequest,
    ReviewResponse,
)
from apps.api.store import InMemoryCreditService


def require_reviewer(x_role: str) -> str:
    """Require reviewer or admin privileges for report disposition."""

    if x_role not in {"reviewer", "admin"}:
        raise HTTPException(status_code=403, detail="reviewer role is required")
    return x_role


def create_app(service: InMemoryCreditService | None = None) -> FastAPI:
    """Create an application with injectable service state for tests and deployment."""

    app = FastAPI(title="Agentic Credit Intelligence API", version="1.0.0")
    app.state.service = service or InMemoryCreditService()

    @app.middleware("http")
    async def request_id_middleware(request: Request, call_next):
        request.state.request_id = request.headers.get("X-Request-ID", f"req-{uuid4().hex[:12]}")
        response = await call_next(request)
        response.headers["X-Request-ID"] = request.state.request_id
        return response

    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=ErrorResponse(
                code=f"HTTP_{exc.status_code}",
                message=str(exc.detail),
                request_id=request.state.request_id,
            ).model_dump(),
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        del exc
        return JSONResponse(
            status_code=422,
            content=ErrorResponse(
                code="SEMANTIC_VALIDATION_ERROR",
                message="request validation failed",
                request_id=request.state.request_id,
            ).model_dump(),
        )

    def get_service() -> InMemoryCreditService:
        return app.state.service

    def require_role(x_role: str = Header(default="analyst", alias="X-Role")) -> str:
        if x_role not in {"analyst", "reviewer", "admin"}:
            raise HTTPException(status_code=403, detail="role is not authorized")
        return x_role

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok", "service": "api"}

    @app.post(
        "/v1/investigations",
        response_model=InvestigationAccepted,
        status_code=status.HTTP_202_ACCEPTED,
    )
    async def create_investigation(
        request: Request,
        payload: InvestigationCreate,
        background_tasks: BackgroundTasks,
        _: str = Depends(require_role),
        credit_service: InMemoryCreditService = Depends(get_service),
    ) -> InvestigationAccepted:
        if not credit_service.borrower_exists(payload.borrower_id):
            raise HTTPException(status_code=404, detail="borrower not found")
        if not credit_service.period_exists(payload.borrower_id, payload.period):
            raise HTTPException(status_code=422, detail="reporting period is unavailable")
        record = credit_service.create_run(
            payload.borrower_id, payload.period, payload.idempotency_key
        )
        background_tasks.add_task(credit_service.execute_run, record.run_id)
        return InvestigationAccepted(
            run_id=record.run_id,
            status=record.status,
            request_id=request.state.request_id,
        )

    @app.get("/v1/investigations/{run_id}", response_model=InvestigationStatusResponse)
    async def get_investigation(
        run_id: str,
        _: str = Depends(require_role),
        credit_service: InMemoryCreditService = Depends(get_service),
    ) -> InvestigationStatusResponse:
        record = credit_service.runs.get(run_id)
        if record is None:
            raise HTTPException(status_code=404, detail="investigation not found")
        progress = 100 if record.status in {"COMPLETED", "ESCALATED"} else 25
        return InvestigationStatusResponse(
            run_id=record.run_id,
            borrower_id=record.borrower_id,
            period=record.period,
            status=record.status,
            progress=progress,
            risk_band=record.risk_band,
            report_id=record.report_id,
            error=record.error,
        )

    @app.get("/v1/investigations/{run_id}/findings", response_model=list[FindingResponse])
    async def get_findings(
        run_id: str,
        _: str = Depends(require_role),
        credit_service: InMemoryCreditService = Depends(get_service),
    ) -> list[FindingResponse]:
        record = credit_service.runs.get(run_id)
        if record is None or record.report_id is None:
            raise HTTPException(status_code=404, detail="findings not available")
        return credit_service.reports[record.report_id].report.findings

    @app.get("/v1/reports/{report_id}", response_model=ReportResponse)
    async def get_report(
        report_id: str,
        _: str = Depends(require_role),
        credit_service: InMemoryCreditService = Depends(get_service),
    ) -> ReportResponse:
        stored = credit_service.reports.get(report_id)
        if stored is None:
            raise HTTPException(status_code=404, detail="report not found")
        return stored.report

    @app.post("/v1/reports/{report_id}/reviews", response_model=ReviewResponse)
    async def submit_review(
        report_id: str,
        payload: ReviewRequest,
        x_role: str = Header(default="analyst", alias="X-Role"),
        credit_service: InMemoryCreditService = Depends(get_service),
    ) -> ReviewResponse:
        require_reviewer(x_role)
        if report_id not in credit_service.reports:
            raise HTTPException(status_code=404, detail="report not found")
        try:
            return credit_service.review(
                report_id,
                payload.action,
                payload.reason,
                payload.expected_version,
                payload.idempotency_key,
            )
        except RuntimeError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @app.get("/v1/companies/{borrower_id}/history", response_model=list[HistoryPoint])
    async def get_history(
        borrower_id: str,
        _: str = Depends(require_role),
        credit_service: InMemoryCreditService = Depends(get_service),
    ) -> list[HistoryPoint]:
        if not credit_service.borrower_exists(borrower_id):
            raise HTTPException(status_code=404, detail="borrower not found")
        return [
            HistoryPoint(
                period=statement.period,
                revenue=float(statement.revenue),
                ebitda=float(statement.ebitda),
                debt=float(statement.debt),
            )
            for statement in credit_service.history(borrower_id)
        ]

    return app


app = create_app()
