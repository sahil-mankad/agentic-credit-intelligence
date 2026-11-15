"""Stable provider boundaries used by orchestration and domain services."""

from collections.abc import Sequence
from typing import Protocol, TypeVar

SchemaT = TypeVar("SchemaT")


class ChatProvider(Protocol):
    """Generate a typed proposal from a configured chat model."""

    async def generate(
        self,
        *,
        task: str,
        messages: Sequence[dict[str, str]],
        output_schema: type[SchemaT],
    ) -> SchemaT:
        """Generate output; implementations must enforce configured budgets."""


class EmbeddingProvider(Protocol):
    """Convert text into vectors without exposing a concrete model to callers."""

    @property
    def dimension(self) -> int:
        """Return the vector dimension used by the configured model."""

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        """Embed documents in stable input order."""

    def embed_query(self, text: str) -> list[float]:
        """Embed one retrieval query."""


class Reranker(Protocol):
    """Rank already-authorized retrieval candidates."""

    def rank(self, query: str, candidates: Sequence[str]) -> list[int]:
        """Return candidate indexes in descending relevance order."""
