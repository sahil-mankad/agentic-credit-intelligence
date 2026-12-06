"""Bounded LangGraph investigation workflow."""

from collections.abc import Awaitable, Callable, Sequence
from datetime import date
from typing import Any, cast

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from src.agents.routing import ModelRouter, TaskKind
from src.agents.state import InvestigationState, InvestigationStatus
from src.domain.finance import RiskPolicy, calculate_ratios, classify_risk, evaluate_covenant
from src.domain.models import CovenantRule, FinancialStatement

McpLookup = Callable[[str, str, date, date], Awaitable[list[dict[str, object]]]]


class InvestigationGraph:
    """Compile and run a bounded investigation graph with resumable in-memory checkpoints."""

    def __init__(
        self,
        statements: Sequence[FinancialStatement],
        covenant_rules: Sequence[CovenantRule],
        mcp_lookup: McpLookup,
        router: ModelRouter,
    ) -> None:
        self._statements = tuple(statements)
        self._covenant_rules = tuple(covenant_rules)
        self._mcp_lookup = mcp_lookup
        self._router = router
        self._checkpointer = MemorySaver()
        self._compiled = self._build()

    def _bump(self, state: InvestigationState, status: str) -> dict[str, object]:
        steps = state.get("steps", 0) + 1
        if steps > state.get("max_steps", 20):
            return {
                "steps": steps,
                "status": InvestigationStatus.ESCALATED,
                "outcome": "step budget exhausted",
            }
        return {"steps": steps, "status": status}

    def _validate(self, state: InvestigationState) -> dict[str, object]:
        updates = self._bump(state, InvestigationStatus.VALIDATING)
        if not any(
            statement.borrower_id == state["borrower_id"] and statement.period == state["period"]
            for statement in self._statements
        ):
            updates.update(
                {"status": InvestigationStatus.ESCALATED, "outcome": "statement not found"}
            )
        return updates

    def _screen(self, state: InvestigationState) -> dict[str, object]:
        statement = self._statement(state)
        ratios = calculate_ratios(statement)
        decisions = [self._router.route(TaskKind.FINANCIAL_CALCULATION).model_dump()]
        return {
            **self._bump(state, InvestigationStatus.SCREENING),
            "ratios": list(ratios),
            "route_decisions": decisions,
        }

    def _analyze(self, state: InvestigationState) -> dict[str, object]:
        statement = self._statement(state)
        rules = [rule for rule in self._covenant_rules if rule.borrower_id == state["borrower_id"]]
        results = [evaluate_covenant(statement, rule) for rule in rules]
        risk = classify_risk(tuple(results), tuple(state.get("ratios", [])), self._risk_policy())
        return {
            **self._bump(state, InvestigationStatus.ANALYZING),
            "covenant_results": results,
            "risk_band": risk,
        }

    async def _mcp_history(self, state: InvestigationState) -> dict[str, object]:
        errors = list(state.get("errors", []))
        retry_count = state.get("retry_count", 0)
        start_period = date(
            state["period"].year - 1,
            state["period"].month,
            state["period"].day,
        )
        for attempt in range(retry_count, state.get("max_retries", 1) + 1):
            try:
                history = await self._mcp_lookup(
                    state["borrower_id"], "revenue", start_period, state["period"]
                )
                retry_count = attempt
                break
            except (ConnectionError, TimeoutError) as exc:
                errors.append(str(exc))
                retry_count = attempt + 1
                if retry_count > state.get("max_retries", 1):
                    return {
                        **self._bump(state, InvestigationStatus.RETRYABLE_ERROR),
                        "retry_count": retry_count,
                        "errors": errors,
                        "outcome": "MCP dependency unavailable",
                    }
        else:
            return {
                **self._bump(state, InvestigationStatus.RETRYABLE_ERROR),
                "retry_count": retry_count,
                "errors": errors,
                "outcome": "MCP retry budget exhausted",
            }
        return {
            **self._bump(state, InvestigationStatus.GATHERING_EVIDENCE),
            "mcp_history": history,
            "retry_count": retry_count,
            "errors": errors,
        }

    def _finalize(self, state: InvestigationState) -> dict[str, object]:
        if state.get("status") in {
            InvestigationStatus.RETRYABLE_ERROR,
            InvestigationStatus.ESCALATED,
        }:
            return {"status": InvestigationStatus.ESCALATED}
        return {
            **self._bump(state, InvestigationStatus.COMPLETED),
            "outcome": "investigation completed",
        }

    def _statement(self, state: InvestigationState) -> FinancialStatement:
        for statement in self._statements:
            if (
                statement.borrower_id == state["borrower_id"]
                and statement.period == state["period"]
            ):
                return statement
        raise ValueError("statement not found after validation")

    @staticmethod
    def _risk_policy() -> RiskPolicy:
        return RiskPolicy()

    def _build(self) -> Any:
        graph = StateGraph(InvestigationState)
        graph.add_node("validate", self._validate)
        graph.add_node("screen", self._screen)
        graph.add_node("mcp_history", self._mcp_history)
        graph.add_node("analyze", self._analyze)
        graph.add_node("finalize", self._finalize)
        graph.add_edge(START, "validate")
        graph.add_edge("validate", "screen")
        graph.add_edge("screen", "mcp_history")
        graph.add_edge("mcp_history", "analyze")
        graph.add_edge("analyze", "finalize")
        graph.add_edge("finalize", END)
        return graph.compile(checkpointer=self._checkpointer)

    async def run(
        self,
        *,
        run_id: str,
        borrower_id: str,
        period: date,
        max_steps: int = 20,
        max_retries: int = 1,
    ) -> InvestigationState:
        """Run one investigation using a stable thread ID for checkpointing."""

        if max_steps <= 0:
            raise ValueError("max_steps must be positive")
        if max_retries < 0:
            raise ValueError("max_retries must not be negative")
        initial: InvestigationState = {
            "run_id": run_id,
            "borrower_id": borrower_id,
            "period": period,
            "status": InvestigationStatus.CREATED,
            "steps": 0,
            "max_steps": max_steps,
            "retry_count": 0,
            "max_retries": max_retries,
            "errors": [],
            "route_decisions": [],
        }
        result = await self._compiled.ainvoke(
            initial, config={"configurable": {"thread_id": run_id}}
        )
        return cast(InvestigationState, result)
