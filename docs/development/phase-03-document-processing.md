# Phase 03 – Document Processing Module

## Scope

This module is the RAG foundation for private PDF, DOCX, and PPTX content. It is intentionally independent of authentication, Supabase Storage, PostgreSQL persistence, embeddings, ChromaDB, Ollama, and HTTP upload routes. Those integrations consume the typed result produced here in later phases.

## Processing workflow

```text
bytes + filename + document_id
    -> extension and MIME validation
    -> file signature and parser validation
    -> format-specific extraction
    -> whitespace-safe text cleaning
    -> deterministic overlapping chunks
    -> DocumentProcessingResult
```

The service entry point is:

```python
from uuid import UUID

from app.ingestion.service import DocumentProcessingService

result = DocumentProcessingService().process(
    content=file_bytes,
    filename="lecture-notes.pdf",
    document_id=UUID("11111111-1111-4111-8111-111111111111"),
    document_version_id=document_version_id,
    content_type="application/pdf",
)
```

`DocumentProcessingResult` contains the validated format, cleaned extracted blocks, and canonical chunks. Each chunk contains the logical document ID, required version ID, SHA-256 content hash, deterministic UUID, token count, text, and a generic `SourceLocation`.

## Supported formats and validation

| Format | Actual-content check | Extracted unit | Location |
|---|---|---|---|
| PDF | `%PDF-` signature plus PyMuPDF open | One text block per physical page | `pdf_page` |
| DOCX | ZIP/OOXML package plus `word/document.xml` and python-docx open | Paragraphs and tables in document order | `docx_section_paragraph` |
| PPTX | ZIP/OOXML package plus `ppt/presentation.xml` and python-pptx open | One block per slide, including table text | `pptx_slide` |

Initial application limits are centrally configured in `app.config.settings.Settings`:

| Environment variable | Default | Meaning |
|---|---:|---|
| `DOCUMENT_MAX_BYTES` | `26214400` | 25 MiB maximum input bytes |
| `DOCUMENT_MAX_PAGES` | `200` | PDF pages and PPTX slides |
| `RAG_CHUNK_TARGET_TOKENS` | `450` | Approximate whitespace-token target |
| `RAG_CHUNK_OVERLAP_TOKENS` | `75` | Approximate overlap between adjacent chunks |
| `RAG_CHUNK_MIN_TOKENS` | `80` | Configured minimum guidance for later tuning |
| `RAG_CHUNK_MAX_TOKENS` | `900` | Hard chunking ceiling |

`python-docx` does not provide a reliable rendered page count. DOCX validation therefore records logical paragraph/table units and does not invent physical page numbers. DOCX citations use heading/section paths, paragraph ordinals, and table indexes. A future rendering/OCR stage may add a true page-count policy without changing the generic source-location contract.

Declared MIME types are checked when present. Generic browser types such as `application/octet-stream` are accepted only after the extension, signature, OOXML package, and parser checks succeed.

Safe error codes include:

- `UNSUPPORTED_DOCUMENT_FORMAT`
- `DOCUMENT_EMPTY`
- `DOCUMENT_FILE_TOO_LARGE`
- `DOCUMENT_CONTENT_TYPE_MISMATCH`
- `DOCUMENT_CONTENT_MISMATCH`
- `DOCUMENT_CORRUPTED`
- `DOCUMENT_PAGE_LIMIT_EXCEEDED`
- `DOCUMENT_NO_TEXT`
- `DOCUMENT_EXTRACTION_FAILED`

Error messages do not include file contents, secrets, or parser internals.

## Source locations

PDF and PPTX preserve physical page/slide numbers. DOCX does not claim physical pagination:

```json
{
  "type": "pdf_page",
  "page_start": 4,
  "page_end": 5,
  "display": "Pages 4–5"
}
```

```json
{
  "type": "docx_section_paragraph",
  "section_path": ["Chapter 2", "Retrieval"],
  "paragraph_start": 18,
  "paragraph_end": 20,
  "table_index": null,
  "display": "Chapter 2 > Retrieval > paragraphs 18–20"
}
```

Tables use the same generic DOCX location type with a `table_index` and a nullable paragraph range. A chunk spanning multiple logical sections retains the first section path and records the ending path when it differs.

## Cleaning and chunking

Cleaning normalizes Unicode to NFC, line endings, non-breaking spaces, zero-width characters, and horizontal whitespace. It preserves paragraph breaks and does not remove mathematical symbols, punctuation, formulas, or technical tokens.

Chunking uses deterministic whitespace-token windows. Adjacent windows overlap by the configured amount, so no source words are omitted between chunks. Paragraph/page/slide boundaries are rendered as blank-line boundaries inside chunk text. Chunk IDs are UUIDv5 values derived from:

```text
document_id + document_version_id + chunk_index + content_sha256
```

This makes reruns idempotent for the same document version and content. PostgreSQL will later persist the canonical chunk text and source location; embeddings and derived retrieval metadata are explicitly out of scope for this phase.

## API/service contract boundary

No HTTP upload endpoint is added in this phase because Storage ownership, upload intents, authenticated document repositories, and processing jobs belong to the document lifecycle implementation. The service contract is ready for a later worker or route adapter:

```text
DocumentProcessingService.process(
    content: bytes,
    filename: str,
    document_id: UUID,
    document_version_id: UUID,
    content_type: str | None,
) -> DocumentProcessingResult
```

The adapter must create the immutable `document_versions` row first and pass its non-null ID into processing. It persists validation status and canonical blocks/chunks transactionally, then continues to embedding/indexing only in Phase 04. DOCX `page_or_slide_count` remains `None`; it is not converted into a physical page count.

## Tests

`backend/tests/unit/documents/test_ingestion.py` creates small in-memory PDF, DOCX, and PPTX fixtures and covers:

- format-specific extraction and source locations;
- DOCX headings, paragraphs, and tables;
- corrupted and mismatched files;
- page limits and empty documents;
- technical-content-safe cleaning;
- overlapping, lossless, deterministic chunking.

