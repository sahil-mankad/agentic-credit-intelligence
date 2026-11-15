"""Hybrid dense/BM25 retrieval, reciprocal-rank fusion, and lexical reranking."""

from collections.abc import Sequence

from src.rag.indexing import DenseIndex, SparseIndex, _tokens
from src.rag.models import RetrievalCandidate


def reciprocal_rank_fusion(
    ranked_lists: Sequence[Sequence[RetrievalCandidate]], *, k: int = 60
) -> list[RetrievalCandidate]:
    """Fuse ranked results while retaining the best available source scores."""

    if k <= 0:
        raise ValueError("k must be positive")
    merged: dict[str, RetrievalCandidate] = {}
    scores: dict[str, float] = {}
    for ranked in ranked_lists:
        for rank, candidate in enumerate(ranked, start=1):
            chunk_id = candidate.chunk.chunk_id
            merged[chunk_id] = candidate
            scores[chunk_id] = scores.get(chunk_id, 0.0) + 1.0 / (k + rank)
    return [
        merged[chunk_id].model_copy(update={"score": score, "fused_score": score})
        for chunk_id, score in sorted(scores.items(), key=lambda item: item[1], reverse=True)
    ]


def lexical_rerank(
    query: str, candidates: Sequence[RetrievalCandidate]
) -> list[RetrievalCandidate]:
    """Apply a transparent token-overlap rerank after hybrid retrieval."""

    query_terms = set(_tokens(query))
    ranked: list[RetrievalCandidate] = []
    for candidate in candidates:
        terms = set(_tokens(candidate.chunk.text))
        overlap = len(query_terms & terms) / max(len(query_terms), 1)
        ranked.append(candidate.model_copy(update={"score": overlap}))
    return sorted(ranked, key=lambda candidate: candidate.score, reverse=True)


class HybridRetriever:
    """Borrower-scoped hybrid retriever with explicit dense/sparse stages."""

    def __init__(self, dense: DenseIndex, sparse: SparseIndex) -> None:
        self.dense = dense
        self.sparse = sparse

    def search(
        self,
        query: str,
        *,
        borrower_id: str,
        query_vector: Sequence[float],
        limit: int = 5,
    ) -> list[RetrievalCandidate]:
        """Search both indexes, fuse results, and rerank the bounded candidate set."""

        if limit <= 0:
            raise ValueError("limit must be positive")
        candidate_limit = max(limit * 2, 10)
        dense_results = self.dense.search(
            query_vector, borrower_id=borrower_id, limit=candidate_limit
        )
        sparse_results = self.sparse.search(
            query, borrower_id=borrower_id, limit=candidate_limit
        )
        fused = reciprocal_rank_fusion((dense_results, sparse_results))
        return lexical_rerank(query, fused)[:limit]
