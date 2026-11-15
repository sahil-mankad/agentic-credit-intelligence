"""Page- and section-aware chunking with stable provenance hashes."""

import hashlib

from src.rag.models import DocumentChunk, ExtractedDocument


def _section_for(text: str) -> str:
    first_line = next((line.strip() for line in text.splitlines() if line.strip()), "")
    return first_line[:120] if first_line and len(first_line) <= 120 else "body"


def chunk_document(
    document: ExtractedDocument, *, max_chars: int = 1200, overlap_chars: int = 120
) -> tuple[DocumentChunk, ...]:
    """Create bounded chunks without crossing PDF page boundaries."""

    if max_chars <= 0 or overlap_chars < 0 or overlap_chars >= max_chars:
        raise ValueError("require max_chars > overlap_chars >= 0")

    chunks: list[DocumentChunk] = []
    for page in document.pages:
        if not page.text:
            continue
        start = 0
        part = 0
        while start < len(page.text):
            end = min(start + max_chars, len(page.text))
            if end < len(page.text):
                boundary = page.text.rfind("\n", start, end)
                if boundary > start + max_chars // 2:
                    end = boundary
            text = page.text[start:end].strip()
            if text:
                digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
                chunks.append(
                    DocumentChunk(
                        chunk_id=f"{document.source.document_id}-p{page.page_number}-c{part}",
                        document_id=document.source.document_id,
                        borrower_id=document.source.borrower_id,
                        document_type=document.source.document_type,
                        report_period=document.source.report_period,
                        document_version=document.source.version,
                        page_start=page.page_number,
                        page_end=page.page_number,
                        section=_section_for(text),
                        text=text,
                        text_hash=digest,
                    )
                )
                part += 1
            if end == len(page.text):
                break
            start = max(end - overlap_chars, start + 1)
    return tuple(chunks)
