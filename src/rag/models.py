"""Typed RAG records with borrower and source-version provenance."""

from datetime import date
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class QualityFlag(StrEnum):
    """Quality state produced by native PDF extraction."""

    OK = "ok"
    LOW_TEXT = "low_text"
    EMPTY = "empty"


class DocumentSource(BaseModel):
    """Stable document identity used across extraction and retrieval."""

    model_config = ConfigDict(frozen=True)

    document_id: str
    borrower_id: str
    document_type: str
    report_period: date
    version: int = Field(ge=1)


class ExtractedPage(BaseModel):
    """Text and quality metadata for one PDF page."""

    model_config = ConfigDict(frozen=True)

    page_number: int = Field(ge=1)
    text: str
    quality: QualityFlag


class ExtractedDocument(BaseModel):
    """Native PDF extraction result."""

    model_config = ConfigDict(frozen=True)

    source: DocumentSource
    pages: tuple[ExtractedPage, ...]
    page_count: int = Field(ge=0)


class DocumentChunk(BaseModel):
    """Structure-aware chunk with resolvable page and version provenance."""

    model_config = ConfigDict(frozen=True)

    chunk_id: str
    document_id: str
    borrower_id: str
    document_type: str
    report_period: date
    document_version: int = Field(ge=1)
    page_start: int = Field(ge=1)
    page_end: int = Field(ge=1)
    section: str
    text: str = Field(min_length=1)
    text_hash: str = Field(min_length=64, max_length=64)


class RetrievalCandidate(BaseModel):
    """Candidate returned by dense/sparse retrieval and later reranking."""

    model_config = ConfigDict(frozen=True)

    chunk: DocumentChunk
    score: float
    dense_score: float | None = None
    sparse_score: float | None = None
    fused_score: float | None = None


class Citation(BaseModel):
    """Citation supplied by a report or evidence package."""

    model_config = ConfigDict(frozen=True)

    chunk_id: str
    document_id: str
    borrower_id: str
    page_start: int = Field(ge=1)
    page_end: int = Field(ge=1)
    document_version: int = Field(ge=1)


class CitationCheck(BaseModel):
    """Result of resolving one citation against the indexed source."""

    model_config = ConfigDict(frozen=True)

    citation: Citation
    valid: bool
    reason: str | None = None
