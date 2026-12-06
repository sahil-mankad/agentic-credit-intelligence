"""Configurable Ollama chat adapter behind the provider protocol."""

import json
from collections.abc import Sequence
from typing import Any, TypeVar, cast

from langchain_ollama import ChatOllama

from src.agents.routing import TaskKind
from src.config.settings import Settings

SchemaT = TypeVar("SchemaT")


class OllamaChatProvider:
    """Use the selected light or strong Ollama profile without leaking model names."""

    def __init__(self, settings: Settings, task_kind: TaskKind) -> None:
        if task_kind is TaskKind.FINANCIAL_CALCULATION:
            raise ValueError("deterministic financial tasks must not use Ollama")
        self._settings = settings
        self._task_kind = task_kind

    async def generate(
        self,
        *,
        task: str,
        messages: Sequence[dict[str, str]],
        output_schema: type[SchemaT],
    ) -> SchemaT:
        """Generate and validate one JSON response from the configured local model."""

        model_name = (
            self._settings.light_model
            if self._task_kind is TaskKind.SIMPLE_LANGUAGE
            else self._settings.strong_model
        )
        model = ChatOllama(
            model=model_name,
            base_url=self._settings.ollama_base_url,
            temperature=0,
            num_predict=512,
            format="json",
        )
        prompt_messages = [{"role": "system", "content": task}, *messages]
        response = await model.ainvoke(prompt_messages)
        content: Any = response.content
        if not isinstance(content, str):
            raise ValueError("Ollama response content must be text")
        return cast(
            SchemaT,
            output_schema.model_validate(json.loads(content)),  # type: ignore[attr-defined]
        )
