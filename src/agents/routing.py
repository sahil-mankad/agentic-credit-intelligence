"""Deterministic task routing for local model profiles."""

from enum import StrEnum

from pydantic import BaseModel, ConfigDict

from src.config.settings import Settings


class TaskKind(StrEnum):
    """Workflow task categories that may or may not require an LLM."""

    FINANCIAL_CALCULATION = "financial_calculation"
    SIMPLE_LANGUAGE = "simple_language"
    COMPLEX_SYNTHESIS = "complex_synthesis"


class RouteDecision(BaseModel):
    """Auditable routing decision."""

    model_config = ConfigDict(frozen=True)

    task: TaskKind
    executor: str
    model: str | None
    reason: str


class ModelRouter:
    """Route deterministic work away from models and language work to configured profiles."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def route(self, task: TaskKind) -> RouteDecision:
        """Return a decision without invoking a model."""

        if task is TaskKind.FINANCIAL_CALCULATION:
            return RouteDecision(
                task=task,
                executor="deterministic-python",
                model=None,
                reason="financial calculations are not delegated to an LLM",
            )
        if task is TaskKind.SIMPLE_LANGUAGE:
            return RouteDecision(
                task=task,
                executor="ollama",
                model=self.settings.light_model,
                reason="short language task uses the lightweight local profile",
            )
        return RouteDecision(
            task=task,
            executor="ollama",
            model=self.settings.strong_model,
            reason="investigation synthesis uses the stronger configured local profile",
        )
