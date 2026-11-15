"""M2 RAG tests using deterministic embeddings and in-memory indexes."""

from collections.abc import Sequence

from src.data_gen.generator import generate_dataset
from src.rag.chunking import chunk_document
from src.rag.citations import verify_citation
from src.rag.extraction import extract_pdf
from src.rag.indexing import DenseIndex, SparseIndex
from src.rag.models import Citation
from src.rag.retrieval import HybridRetriever


class KeywordEmbedding:
    """Tiny deterministic embedding provider for tests; no model download required."""

    dimension = 4

    def _embed(self, text: str) -> list[float]:
        lowered = text.lower()
        return [
            float("debt" in lowered or "agreement" in lowered),
            float("ebitda" in lowered),
            float("cash" in lowered),
            float("revenue" in lowered),
        ]

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        return [self._embed(text) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._embed(text)


def _indexed_dataset() -> tuple[HybridRetriever, dict[str, object]]:
    dataset = generate_dataset(seed=21, borrower_count=2, periods=2)
    chunks = tuple(
        chunk
        for document in dataset.documents
        for chunk in chunk_document(extract_pdf(document), max_chars=500, overlap_chars=50)
    )
    embedder = KeywordEmbedding()
    dense = DenseIndex(embedder.dimension)
    dense.upsert(chunks, embedder.embed_documents([chunk.text for chunk in chunks]))
    sparse = SparseIndex()
    sparse.upsert(chunks)
    return HybridRetriever(dense, sparse), {chunk.chunk_id: chunk for chunk in chunks}


def test_extraction_preserves_pages_and_chunk_provenance() -> None:
    document = generate_dataset(seed=3, borrower_count=1, periods=2).documents[0]
    extracted = extract_pdf(document)
    chunks = chunk_document(extracted, max_chars=80, overlap_chars=10)

    assert extracted.page_count == 1
    assert chunks
    assert all(chunk.borrower_id == document.borrower_id for chunk in chunks)
    assert all(len(chunk.text_hash) == 64 for chunk in chunks)


def test_hybrid_retrieval_is_borrower_scoped() -> None:
    retriever, chunks = _indexed_dataset()

    results = retriever.search(
        "loan agreement debt EBITDA",
        borrower_id="BRW-0001",
        query_vector=KeywordEmbedding().embed_query("loan agreement debt EBITDA"),
        limit=10,
    )

    assert results
    assert all(result.chunk.borrower_id == "BRW-0001" for result in results)
    assert all(result.chunk.chunk_id in chunks for result in results)


def test_citation_verification_rejects_cross_borrower_evidence() -> None:
    _, chunks = _indexed_dataset()
    chunk = next(chunk for chunk in chunks.values() if chunk.borrower_id == "BRW-0001")
    citation = Citation(
        chunk_id=chunk.chunk_id,
        document_id=chunk.document_id,
        borrower_id="BRW-0002",
        page_start=chunk.page_start,
        page_end=chunk.page_end,
        document_version=chunk.document_version,
    )

    result = verify_citation(citation, chunks, expected_borrower_id="BRW-0001")

    assert result.valid is False
    assert result.reason == "borrower scope mismatch"
