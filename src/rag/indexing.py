"""Dense and sparse local indexes with borrower-scoped filtering."""

import math
import re
from collections.abc import Sequence

from rank_bm25 import BM25Okapi  # type: ignore[import-untyped]

from src.rag.models import DocumentChunk, RetrievalCandidate


def _tokens(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+(?:\.[0-9]+)?", text.lower())


class DenseIndex:
    """Small in-memory dense index used behind a replaceable vector-store port."""

    def __init__(self, dimension: int) -> None:
        if dimension <= 0:
            raise ValueError("dimension must be positive")
        self.dimension = dimension
        self._records: dict[str, tuple[DocumentChunk, list[float]]] = {}

    def upsert(self, chunks: Sequence[DocumentChunk], vectors: Sequence[Sequence[float]]) -> None:
        """Insert or replace chunks and validate vector dimensions."""

        if len(chunks) != len(vectors):
            raise ValueError("chunks and vectors must have equal lengths")
        for chunk, vector in zip(chunks, vectors, strict=True):
            if len(vector) != self.dimension:
                raise ValueError("embedding dimension does not match index")
            self._records[chunk.chunk_id] = (chunk, list(vector))

    def search(
        self, query_vector: Sequence[float], *, borrower_id: str, limit: int
    ) -> list[RetrievalCandidate]:
        """Return top cosine matches after applying borrower isolation."""

        if len(query_vector) != self.dimension:
            raise ValueError("query dimension does not match index")
        scored: list[RetrievalCandidate] = []
        for chunk, vector in self._records.values():
            if chunk.borrower_id != borrower_id:
                continue
            denominator = math.sqrt(sum(value * value for value in query_vector)) * math.sqrt(
                sum(value * value for value in vector)
            )
            score = (
                0.0
                if denominator == 0
                else sum(a * b for a, b in zip(query_vector, vector, strict=True)) / denominator
            )
            scored.append(RetrievalCandidate(chunk=chunk, score=score, dense_score=score))
        return sorted(scored, key=lambda candidate: candidate.score, reverse=True)[:limit]


class SparseIndex:
    """Local BM25 index retaining chunk metadata outside the tokenizer."""

    def __init__(self) -> None:
        self._chunks: list[DocumentChunk] = []
        self._bm25: BM25Okapi | None = None

    def upsert(self, chunks: Sequence[DocumentChunk]) -> None:
        """Build a deterministic BM25 index from chunks."""

        self._chunks = list(chunks)
        self._bm25 = (
            BM25Okapi([_tokens(chunk.text) for chunk in self._chunks])
            if self._chunks
            else None
        )

    def search(self, query: str, *, borrower_id: str, limit: int) -> list[RetrievalCandidate]:
        """Return BM25 candidates after applying borrower isolation."""

        if self._bm25 is None:
            return []
        scores = self._bm25.get_scores(_tokens(query))
        candidates = [
            RetrievalCandidate(chunk=chunk, score=float(score), sparse_score=float(score))
            for chunk, score in zip(self._chunks, scores, strict=True)
            if chunk.borrower_id == borrower_id
        ]
        return sorted(candidates, key=lambda candidate: candidate.score, reverse=True)[:limit]
