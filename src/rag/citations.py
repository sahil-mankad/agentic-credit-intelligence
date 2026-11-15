"""Citation resolution and borrower/version safety checks."""

from collections.abc import Mapping, Sequence

from src.rag.models import Citation, CitationCheck, DocumentChunk


def verify_citation(
    citation: Citation,
    chunks: Mapping[str, DocumentChunk],
    *,
    expected_borrower_id: str,
) -> CitationCheck:
    """Resolve a citation against indexed chunks before accepting a material claim."""

    chunk = chunks.get(citation.chunk_id)
    if chunk is None:
        return CitationCheck(citation=citation, valid=False, reason="chunk not found")
    if citation.borrower_id != expected_borrower_id or chunk.borrower_id != expected_borrower_id:
        return CitationCheck(citation=citation, valid=False, reason="borrower scope mismatch")
    expected = (
        chunk.document_id,
        chunk.page_start,
        chunk.page_end,
        chunk.document_version,
    )
    actual = (
        citation.document_id,
        citation.page_start,
        citation.page_end,
        citation.document_version,
    )
    if actual != expected:
        return CitationCheck(citation=citation, valid=False, reason="source provenance mismatch")
    return CitationCheck(citation=citation, valid=True)


def verify_all_citations(
    citations: Sequence[Citation],
    chunks: Mapping[str, DocumentChunk],
    *,
    expected_borrower_id: str,
) -> tuple[CitationCheck, ...]:
    """Verify all citations and preserve one result per supplied citation."""

    return tuple(
        verify_citation(citation, chunks, expected_borrower_id=expected_borrower_id)
        for citation in citations
    )
