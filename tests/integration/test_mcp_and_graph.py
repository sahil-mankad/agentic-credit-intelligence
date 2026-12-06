"""M3 protocol and workflow integration tests."""

import json
from datetime import date
from pathlib import Path

import pytest

from src.agents.graph import InvestigationGraph
from src.agents.mcp_client import FinancialMcpClient
from src.agents.routing import ModelRouter, TaskKind
from src.config.settings import Settings
from src.data_gen.generator import generate_dataset


def _write_financial_data(path: Path) -> None:
    dataset = generate_dataset(seed=31, borrower_count=1, periods=2)
    path.write_text(
        json.dumps([statement.model_dump(mode="json") for statement in dataset.statements]),
        encoding="utf-8",
    )


@pytest.mark.asyncio
async def test_mcp_protocol_discovers_and_invokes_financial_history(tmp_path: Path) -> None:
    data_path = tmp_path / "financials.json"
    _write_financial_data(data_path)
    client = FinancialMcpClient(data_path)

    result = await client.get_financial_history(
        "BRW-0001", "revenue", date(2025, 1, 1), date(2025, 12, 31)
    )

    assert len(result) == 2
    assert all(item["company_id"] == "BRW-0001" for item in result)
    assert all(item["metric"] == "revenue" for item in result)


def test_router_bypasses_models_for_finance() -> None:
    router = ModelRouter(Settings())

    deterministic = router.route(TaskKind.FINANCIAL_CALCULATION)
    language = router.route(TaskKind.SIMPLE_LANGUAGE)
    synthesis = router.route(TaskKind.COMPLEX_SYNTHESIS)

    assert deterministic.model is None
    assert deterministic.executor == "deterministic-python"
    assert language.model == "llama3.2:1b"
    assert synthesis.model == "qwen2.5:1.5b-instruct"


@pytest.mark.asyncio
async def test_graph_runs_deterministic_analysis_and_mcp(tmp_path: Path) -> None:
    dataset = generate_dataset(seed=31, borrower_count=1, periods=2)
    data_path = tmp_path / "financials.json"
    _write_financial_data(data_path)
    client = FinancialMcpClient(data_path)
    graph = InvestigationGraph(
        dataset.statements,
        dataset.covenants,
        client.get_financial_history,
        ModelRouter(Settings()),
    )

    result = await graph.run(
        run_id="run-m3-001",
        borrower_id="BRW-0001",
        period=dataset.statements[-1].period,
    )

    assert result["status"] == "COMPLETED"
    assert result["mcp_history"]
    assert result["route_decisions"][0]["executor"] == "deterministic-python"


@pytest.mark.asyncio
async def test_graph_retries_transient_mcp_failure_within_budget() -> None:
    dataset = generate_dataset(seed=31, borrower_count=1, periods=2)
    calls = 0

    async def flaky_lookup(
        company_id: str, metric: str, start_period: date, end_period: date
    ) -> list[dict[str, object]]:
        nonlocal calls
        calls += 1
        if calls == 1:
            raise ConnectionError("temporary MCP outage")
        return [{"company_id": company_id, "metric": metric, "period": end_period.isoformat()}]

    graph = InvestigationGraph(
        dataset.statements,
        dataset.covenants,
        flaky_lookup,
        ModelRouter(Settings()),
    )

    result = await graph.run(
        run_id="run-m3-retry",
        borrower_id="BRW-0001",
        period=dataset.statements[-1].period,
        max_retries=1,
    )

    assert calls == 2
    assert result["status"] == "COMPLETED"
    assert result["retry_count"] == 1
