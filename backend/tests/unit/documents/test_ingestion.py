from io import BytesIO
from uuid import UUID

import fitz
from docx import Document
import pytest
from pptx import Presentation
from pydantic import ValidationError

from app.config.settings import Settings
from app.documents.errors import DocumentEmptyError, DocumentValidationError
from app.ingestion.chunking import ChunkingConfig, DocumentChunker
from app.ingestion.cleaning import clean_blocks, clean_text
from app.ingestion.extraction import DocumentExtractor
from app.ingestion.service import DocumentProcessingService
from app.ingestion.validation import DocumentValidator
from app.schemas.documents import DocumentChunk, DocumentFormat


DOCUMENT_ID = UUID("11111111-1111-4111-8111-111111111111")
VERSION_ID = UUID("22222222-2222-4222-8222-222222222222")


def settings(**overrides: object) -> Settings:
    values: dict[str, object] = {"_env_file": None}
    values.update(overrides)
    return Settings(**values)


def make_pdf(*page_texts: str) -> bytes:
    document = fitz.open()
    for page_text in page_texts:
        page = document.new_page()
        page.insert_text((72, 72), page_text)
    try:
        return document.tobytes()
    finally:
        document.close()


def make_docx() -> bytes:
    document = Document()
    document.add_heading("Retrieval", level=1)
    document.add_paragraph("Semantic retrieval maps a question to relevant evidence.")
    table = document.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "Term"
    table.cell(0, 1).text = "Meaning"
    table.cell(1, 0).text = "Chunk"
    table.cell(1, 1).text = "A bounded evidence unit"
    stream = BytesIO()
    document.save(stream)
    return stream.getvalue()


def make_pptx(*slide_texts: str) -> bytes:
    presentation = Presentation()
    for slide_text in slide_texts:
        slide = presentation.slides.add_slide(presentation.slide_layouts[1])
        shape = slide.placeholders[1]
        shape.text = slide_text
    stream = BytesIO()
    presentation.save(stream)
    return stream.getvalue()


def test_pdf_processing_preserves_page_location_and_creates_chunks():
    result = DocumentProcessingService(settings()).process(make_pdf("Page one evidence"), "notes.pdf", DOCUMENT_ID, VERSION_ID, content_type="application/pdf")

    assert result.validation.format is DocumentFormat.PDF
    assert result.blocks[0].source_location.type == "pdf_page"
    assert result.blocks[0].source_location.page_start == 1
    assert result.validation.page_or_slide_count == 1
    assert result.chunks[0].document_id == DOCUMENT_ID
    assert result.chunks[0].source_location.display == "Page 1"


def test_docx_processing_preserves_sections_paragraphs_and_tables():
    result = DocumentProcessingService(settings()).process(make_docx(), "notes.docx", DOCUMENT_ID, VERSION_ID)

    assert result.validation.format is DocumentFormat.DOCX
    assert result.validation.page_or_slide_count is None
    assert any(block.source_location.section_path == ["Retrieval"] for block in result.blocks)
    table_block = next(block for block in result.blocks if block.kind == "table")
    assert table_block.source_location.table_index == 0
    assert "Term" in table_block.text
    assert "Chunk" in table_block.text


def test_pptx_processing_preserves_slide_location():
    result = DocumentProcessingService(settings()).process(make_pptx("Slide one", "Slide two"), "deck.pptx", DOCUMENT_ID, VERSION_ID)

    assert result.validation.format is DocumentFormat.PPTX
    assert result.validation.page_or_slide_count == 2
    assert [block.source_location.slide_start for block in result.blocks] == [1, 2]
    assert result.blocks[1].text == "Slide two"


def test_validation_rejects_unsupported_extensions_and_content_mismatch():
    validator = DocumentValidator(settings())

    with pytest.raises(DocumentValidationError) as unsupported:
        validator.validate(b"content", "notes.txt")
    assert unsupported.value.code == "UNSUPPORTED_DOCUMENT_FORMAT"

    with pytest.raises(DocumentValidationError) as mismatch:
        validator.validate(make_pdf("text"), "notes.docx")
    assert mismatch.value.code == "DOCUMENT_CONTENT_MISMATCH"


def test_validation_rejects_corrupt_files_and_page_limit():
    validator = DocumentValidator(settings(DOCUMENT_MAX_PAGES=1))

    with pytest.raises(DocumentValidationError) as corrupt:
        validator.validate(b"%PDF-not-a-real-pdf", "broken.pdf")
    assert corrupt.value.code == "DOCUMENT_CORRUPTED"

    with pytest.raises(DocumentValidationError) as too_many:
        validator.validate(make_pdf("one", "two"), "two-pages.pdf")
    assert too_many.value.code == "DOCUMENT_PAGE_LIMIT_EXCEEDED"


def test_empty_document_is_reported_after_successful_structural_validation():
    with pytest.raises(DocumentEmptyError) as empty:
        DocumentProcessingService(settings()).process(make_pptx(""), "empty.pptx", DOCUMENT_ID, VERSION_ID)
    assert empty.value.code == "DOCUMENT_NO_TEXT"


def test_cleaning_preserves_formulas_and_paragraph_boundaries():
    assert clean_text("  x  =  y  \r\n\r\n\r\n f(x) = x² ") == "x = y\n\nf(x) = x²"


def test_chunking_uses_overlap_without_losing_words_and_is_deterministic():
    document_id = DOCUMENT_ID
    source = "one two three four five six seven eight nine ten eleven twelve"
    validation = DocumentValidator(settings()).validate(make_pdf(source), "notes.pdf")
    blocks = clean_blocks(DocumentExtractor().extract(make_pdf(source), validation))
    chunks = DocumentChunker(ChunkingConfig(target_tokens=5, overlap_tokens=2, min_tokens=1, max_tokens=5)).chunk(blocks, document_id, VERSION_ID)
    repeated = " ".join(chunk.text.replace("\n\n", " ") for chunk in chunks)

    assert len(chunks) >= 3
    assert all(word in repeated.split() for word in source.split())
    assert chunks == DocumentChunker(ChunkingConfig(target_tokens=5, overlap_tokens=2, min_tokens=1, max_tokens=5)).chunk(blocks, document_id, VERSION_ID)
    assert chunks[0].text.split()[-2:] == chunks[1].text.split()[:2]


def test_document_chunks_require_a_persisted_document_version_id():
    validation = DocumentValidator(settings()).validate(make_pdf("versioned evidence"), "notes.pdf")
    blocks = clean_blocks(DocumentExtractor().extract(make_pdf("versioned evidence"), validation))

    with pytest.raises(TypeError):
        DocumentChunker().chunk(blocks, DOCUMENT_ID)  # type: ignore[call-arg]

    with pytest.raises(TypeError):
        DocumentProcessingService(settings()).process(make_pdf("versioned evidence"), "notes.pdf", DOCUMENT_ID)  # type: ignore[call-arg]

    with pytest.raises(ValidationError):
        DocumentChunk.model_validate(
            {
                "chunk_id": DOCUMENT_ID,
                "document_id": DOCUMENT_ID,
                "chunk_index": 0,
                "text": "versioned evidence",
                "token_count": 2,
                "content_sha256": "1" * 64,
                "source_location": {"type": "pdf_page", "page_start": 1, "page_end": 1, "display": "Page 1"},
            }
        )
