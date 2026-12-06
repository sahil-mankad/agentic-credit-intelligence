"""MCP server exposing a scoped, read-only financial history tool."""

import json
import os
from datetime import date
from pathlib import Path

from mcp.server.fastmcp import FastMCP

ALLOWED_METRICS = {"revenue", "ebitda", "debt", "cash", "operating_cash_flow"}
mcp = FastMCP("credit-financial-history")


def _load_records() -> list[dict[str, object]]:
    path = os.environ.get("MCP_FINANCIAL_DATA_PATH")
    if not path:
        return []
    return json.loads(Path(path).read_text(encoding="utf-8"))


@mcp.tool()
def get_financial_history(
    company_id: str, metric: str, start_period: str, end_period: str
) -> list[dict[str, object]]:
    """Return only an allowlisted metric for one borrower and inclusive date range."""

    if metric not in ALLOWED_METRICS:
        raise ValueError("metric is not allowlisted")
    start = date.fromisoformat(start_period)
    end = date.fromisoformat(end_period)
    if start > end:
        raise ValueError("start_period must not be after end_period")
    return [
        {
            "company_id": record["borrower_id"],
            "period": record["period"],
            "metric": metric,
            "value": record[metric],
            "source_id": record["source_id"],
        }
        for record in _load_records()
        if record["borrower_id"] == company_id
        and start_period <= str(record["period"]) <= end_period
    ]


if __name__ == "__main__":
    mcp.run("stdio")
