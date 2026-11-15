"""Native PDF text extraction and quality gates."""

from typing import cast

import pymupdf

from src.domain.models import SyntheticDocument
from src.rag.models import (
    DocumentSource,
    ExtractedDocument,
    ExtractedPage,
    QualityFlag,
)


def extract_pdf(document: SyntheticDocument, *, low_text_threshold: int = 20) -> ExtractedDocument:
    """Extract page text from a PDF and flag pages that need later visual review."""

    if low_text_threshold < 0:
        raise ValueError("low_text_threshold must be non-negative")

    source = DocumentSource(
        document_id=document.document_id,
        borrower_id=document.borrower_id,
        document_type=document.document_type,
        report_period=document.report_period,
        version=document.version,
    )
    pdf = pymupdf.open(stream=document.pdf_bytes, filetype="pdf")  # type: ignore[no-untyped-call]
    try:
        pages_list: list[ExtractedPage] = []
        for page_number in range(pdf.page_count):
            page = pdf.load_page(page_number)  # type: ignore[no-untyped-call]
            text = cast(str, page.get_text("text")).strip()
            quality = (
                QualityFlag.EMPTY
                if not text
                else QualityFlag.LOW_TEXT
                if len(text) < low_text_threshold
                else QualityFlag.OK
            )
            pages_list.append(
                ExtractedPage(page_number=page_number + 1, text=text, quality=quality)
            )
        pages = tuple(pages_list)
    finally:
        pdf.close()  # type: ignore[no-untyped-call]

    return ExtractedDocument(source=source, pages=pages, page_count=len(pages))
