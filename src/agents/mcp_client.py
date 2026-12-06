"""Protocol-based MCP client for the local financial history service."""

import json
import sys
from collections.abc import Mapping
from datetime import date
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


class FinancialMcpClient:
    """Discover and invoke the allowlisted financial-history MCP tool."""

    def __init__(self, data_path: Path, *, cwd: Path | None = None) -> None:
        self._server = StdioServerParameters(
            command=sys.executable,
            args=["-m", "services.mcp_financial.server"],
            env={"MCP_FINANCIAL_DATA_PATH": str(data_path)},
            cwd=str(cwd or Path.cwd()),
        )

    async def get_financial_history(
        self, company_id: str, metric: str, start_period: date, end_period: date
    ) -> list[dict[str, object]]:
        """Invoke the MCP tool through stdio protocol negotiation."""

        async with stdio_client(self._server) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                tools = await session.list_tools()
                if not any(tool.name == "get_financial_history" for tool in tools.tools):
                    raise RuntimeError("required MCP tool was not advertised")
                result = await session.call_tool(
                    "get_financial_history",
                    arguments={
                        "company_id": company_id,
                        "metric": metric,
                        "start_period": start_period.isoformat(),
                        "end_period": end_period.isoformat(),
                    },
                )
                if result.isError:
                    raise ConnectionError("MCP financial history tool returned an error")
                structured = getattr(result, "structuredContent", None)
                if isinstance(structured, dict) and "result" in structured:
                    structured = structured["result"]
                if isinstance(structured, list):
                    return [dict(item) for item in structured if isinstance(item, Mapping)]
                for content in result.content:
                    text = getattr(content, "text", None)
                    if text is not None:
                        value = json.loads(text)
                        if isinstance(value, dict) and "result" in value:
                            value = value["result"]
                        if not isinstance(value, list):
                            raise ValueError("MCP response must be a list")
                        return [dict(item) for item in value if isinstance(item, Mapping)]
                raise ValueError("MCP response did not contain structured text")
