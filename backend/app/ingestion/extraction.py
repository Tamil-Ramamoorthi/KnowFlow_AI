from __future__ import annotations

from io import BytesIO
import logging
import re
from typing import Iterator

import fitz
from docx import Document as load_docx
from docx.document import Document as DocumentObject
from docx.oxml.table import CT_Tbl
from docx.oxml.text.paragraph import CT_P
from docx.table import Table
from docx.text.paragraph import Paragraph
from pptx import Presentation

from app.documents.errors import DocumentExtractionError
from app.schemas.documents import DocumentFormat, DocumentValidationResult, ExtractedBlock, SourceLocation


logger = logging.getLogger(__name__)


class DocumentExtractor:
    def extract(self, content: bytes, validation: DocumentValidationResult) -> list[ExtractedBlock]:
        try:
            if validation.format is DocumentFormat.PDF:
                return self._extract_pdf(content)
            if validation.format is DocumentFormat.DOCX:
                return self._extract_docx(content)
            return self._extract_pptx(content)
        except DocumentExtractionError:
            raise
        except Exception as exc:
            logger.exception("document_extraction_failed", extra={"format": validation.format.value})
            raise DocumentExtractionError("DOCUMENT_EXTRACTION_FAILED", "The document text could not be extracted") from exc

    @staticmethod
    def _extract_pdf(content: bytes) -> list[ExtractedBlock]:
        blocks: list[ExtractedBlock] = []
        with fitz.open(stream=content, filetype="pdf") as document:
            for page_number, page in enumerate(document, start=1):
                text = page.get_text("text")
                if not text.strip():
                    continue
                blocks.append(
                    ExtractedBlock(
                        block_index=len(blocks),
                        kind="page",
                        text=text,
                        source_location=SourceLocation(
                            type="pdf_page",
                            page_start=page_number,
                            page_end=page_number,
                            display=f"Page {page_number}",
                        ),
                    )
                )
        return blocks

    @classmethod
    def _extract_docx(cls, content: bytes) -> list[ExtractedBlock]:
        document = load_docx(BytesIO(content))
        blocks: list[ExtractedBlock] = []
        section_path: list[str] = []
        paragraph_ordinal = 0
        table_index = 0

        for item in cls._iter_block_items(document):
            if isinstance(item, Paragraph):
                paragraph_ordinal += 1
                text = item.text
                heading_level = cls._heading_level(item)
                if heading_level is not None and text.strip():
                    section_path = section_path[: heading_level - 1] + [text.strip()]
                if not text.strip():
                    continue
                display_path = " > ".join(section_path)
                display = f"{display_path} > paragraph {paragraph_ordinal}" if display_path else f"Paragraph {paragraph_ordinal}"
                blocks.append(
                    ExtractedBlock(
                        block_index=len(blocks),
                        kind="paragraph",
                        text=text,
                        source_location=SourceLocation(
                            type="docx_section_paragraph",
                            section_path=list(section_path),
                            paragraph_start=paragraph_ordinal,
                            paragraph_end=paragraph_ordinal,
                            display=display,
                        ),
                    )
                )
            elif isinstance(item, Table):
                rows = []
                for row in item.rows:
                    cells = [cell.text.strip() for cell in row.cells]
                    rows.append("\t".join(cells))
                text = "\n".join(rows)
                if not text.strip():
                    table_index += 1
                    continue
                display_path = " > ".join(section_path)
                display = f"{display_path} > table {table_index}" if display_path else f"Table {table_index}"
                blocks.append(
                    ExtractedBlock(
                        block_index=len(blocks),
                        kind="table",
                        text=text,
                        source_location=SourceLocation(
                            type="docx_section_paragraph",
                            section_path=list(section_path),
                            table_index=table_index,
                            display=display,
                        ),
                    )
                )
                table_index += 1
        return blocks

    @staticmethod
    def _extract_pptx(content: bytes) -> list[ExtractedBlock]:
        presentation = Presentation(BytesIO(content))
        blocks: list[ExtractedBlock] = []
        for slide_number, slide in enumerate(presentation.slides, start=1):
            shape_text: list[str] = []
            for shape in slide.shapes:
                if getattr(shape, "has_table", False):
                    rows = []
                    for row in shape.table.rows:
                        rows.append("\t".join(cell.text.strip() for cell in row.cells))
                    shape_text.append("\n".join(rows))
                elif getattr(shape, "has_text_frame", False):
                    shape_text.append(shape.text)
            text = "\n".join(value for value in shape_text if value.strip())
            if not text.strip():
                continue
            blocks.append(
                ExtractedBlock(
                    block_index=len(blocks),
                    kind="slide",
                    text=text,
                    source_location=SourceLocation(
                        type="pptx_slide",
                        slide_start=slide_number,
                        slide_end=slide_number,
                        display=f"Slide {slide_number}",
                    ),
                )
            )
        return blocks

    @staticmethod
    def _iter_block_items(document: DocumentObject) -> Iterator[Paragraph | Table]:
        body = document.element.body
        for child in body.iterchildren():
            if isinstance(child, CT_P):
                yield Paragraph(child, document)
            elif isinstance(child, CT_Tbl):
                yield Table(child, document)

    @staticmethod
    def _heading_level(paragraph: Paragraph) -> int | None:
        style_name = str(getattr(paragraph.style, "name", ""))
        match = re.fullmatch(r"Heading\s+(\d+)", style_name, flags=re.IGNORECASE)
        return int(match.group(1)) if match else None

