from enum import Enum
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


class DocumentFormat(str, Enum):
    PDF = "pdf"
    DOCX = "docx"
    PPTX = "pptx"


class SourceLocation(BaseModel):
    """Format-neutral location used by extraction, chunking, and citations."""

    model_config = ConfigDict(extra="forbid")

    type: Literal["pdf_page", "pptx_slide", "docx_section_paragraph"]
    page_start: int | None = Field(default=None, ge=1)
    page_end: int | None = Field(default=None, ge=1)
    slide_start: int | None = Field(default=None, ge=1)
    slide_end: int | None = Field(default=None, ge=1)
    section_path: list[str] = Field(default_factory=list)
    section_path_end: list[str] | None = None
    paragraph_start: int | None = Field(default=None, ge=1)
    paragraph_end: int | None = Field(default=None, ge=1)
    table_index: int | None = Field(default=None, ge=0)
    display: str = Field(min_length=1, max_length=240)

    @model_validator(mode="after")
    def validate_location(self) -> "SourceLocation":
        if self.type == "pdf_page":
            if self.page_start is None or self.page_end is None or self.page_end < self.page_start:
                raise ValueError("PDF locations require an ordered page range")
            if any(value is not None for value in (self.slide_start, self.slide_end)):
                raise ValueError("PDF locations cannot contain slide values")
        elif self.type == "pptx_slide":
            if self.slide_start is None or self.slide_end is None or self.slide_end < self.slide_start:
                raise ValueError("PPTX locations require an ordered slide range")
            if any(value is not None for value in (self.page_start, self.page_end)):
                raise ValueError("PPTX locations cannot contain page values")
        elif self.type == "docx_section_paragraph":
            if self.paragraph_start is None and self.table_index is None:
                raise ValueError("DOCX locations require paragraph or table coordinates")
            if self.paragraph_start is not None:
                if self.paragraph_end is None or self.paragraph_end < self.paragraph_start:
                    raise ValueError("DOCX locations require an ordered paragraph range")
        return self


class ExtractedBlock(BaseModel):
    model_config = ConfigDict(extra="forbid")

    block_index: int = Field(ge=0)
    kind: Literal["page", "paragraph", "table", "slide"]
    text: str = Field(min_length=1)
    source_location: SourceLocation


class DocumentValidationResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    format: DocumentFormat
    file_size_bytes: int = Field(gt=0)
    unit_count: int = Field(ge=0)
    page_or_slide_count: int | None = Field(default=None, ge=0)


class DocumentChunk(BaseModel):
    model_config = ConfigDict(extra="forbid")

    chunk_id: UUID
    document_id: UUID
    document_version_id: UUID
    chunk_index: int = Field(ge=0)
    text: str = Field(min_length=1)
    token_count: int = Field(gt=0)
    content_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    source_location: SourceLocation


class DocumentProcessingResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    validation: DocumentValidationResult
    blocks: list[ExtractedBlock]
    chunks: list[DocumentChunk]

