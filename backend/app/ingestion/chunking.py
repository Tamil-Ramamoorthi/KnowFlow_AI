from __future__ import annotations

from dataclasses import dataclass
import hashlib
import re
from uuid import NAMESPACE_URL, UUID, uuid5

from app.documents.errors import DocumentProcessingError
from app.schemas.documents import DocumentChunk, ExtractedBlock, SourceLocation


@dataclass(frozen=True)
class ChunkingConfig:
    target_tokens: int = 450
    overlap_tokens: int = 75
    min_tokens: int = 80
    max_tokens: int = 900

    def __post_init__(self) -> None:
        if self.target_tokens <= 0 or self.max_tokens <= 0 or self.min_tokens <= 0:
            raise ValueError("Chunk token limits must be positive")
        if self.target_tokens > self.max_tokens:
            raise ValueError("target_tokens cannot exceed max_tokens")
        if self.overlap_tokens < 0 or self.overlap_tokens >= self.target_tokens:
            raise ValueError("overlap_tokens must be non-negative and smaller than target_tokens")


@dataclass(frozen=True)
class _Word:
    value: str
    block_index: int


class DocumentChunker:
    def __init__(self, config: ChunkingConfig | None = None) -> None:
        self.config = config or ChunkingConfig()

    def chunk(
        self,
        blocks: list[ExtractedBlock],
        document_id: UUID,
        document_version_id: UUID,
    ) -> list[DocumentChunk]:
        if not blocks:
            return []
        words = [_Word(value=word, block_index=block.block_index) for block in blocks for word in re.findall(r"\S+", block.text)]
        if not words:
            return []

        chunks: list[DocumentChunk] = []
        start = 0
        while start < len(words):
            end = min(start + self.config.target_tokens, len(words))
            window = words[start:end]
            text = self._render(window)
            source_location = self._merge_locations(blocks, window[0].block_index, window[-1].block_index)
            content_sha256 = hashlib.sha256(text.encode("utf-8")).hexdigest()
            chunk_id = uuid5(
                NAMESPACE_URL,
                f"knowflow:chunk:{document_id}:{document_version_id}:{len(chunks)}:{content_sha256}",
            )
            chunks.append(
                DocumentChunk(
                    chunk_id=chunk_id,
                    document_id=document_id,
                    document_version_id=document_version_id,
                    chunk_index=len(chunks),
                    text=text,
                    token_count=len(window),
                    content_sha256=content_sha256,
                    source_location=source_location,
                )
            )
            if end == len(words):
                break
            start = end - self.config.overlap_tokens
        return chunks

    @staticmethod
    def _render(words: list[_Word]) -> str:
        rendered: list[str] = []
        previous_block: int | None = None
        for word in words:
            if previous_block is None:
                rendered.append(word.value)
            elif word.block_index == previous_block:
                rendered.append(f" {word.value}")
            else:
                rendered.append(f"\n\n{word.value}")
            previous_block = word.block_index
        return "".join(rendered).strip()

    @staticmethod
    def _merge_locations(blocks: list[ExtractedBlock], first_index: int, last_index: int) -> SourceLocation:
        first = next(block.source_location for block in blocks if block.block_index == first_index)
        last = next(block.source_location for block in blocks if block.block_index == last_index)
        if first.type == "pdf_page":
            return SourceLocation(type="pdf_page", page_start=first.page_start, page_end=last.page_end, display=DocumentChunker._page_display(first.page_start, last.page_end))
        if first.type == "pptx_slide":
            return SourceLocation(type="pptx_slide", slide_start=first.slide_start, slide_end=last.slide_end, display=DocumentChunker._slide_display(first.slide_start, last.slide_end))

        paragraph_values = [location.paragraph_start for block in blocks if first_index <= block.block_index <= last_index for location in [block.source_location] if location.paragraph_start is not None]
        paragraph_ends = [location.paragraph_end for block in blocks if first_index <= block.block_index <= last_index for location in [block.source_location] if location.paragraph_end is not None]
        table_indexes = [location.table_index for block in blocks if first_index <= block.block_index <= last_index for location in [block.source_location] if location.table_index is not None]
        paragraph_start = min(paragraph_values) if paragraph_values else None
        paragraph_end = max(paragraph_ends) if paragraph_ends else None
        table_index = min(table_indexes) if table_indexes else None
        section_path_end = last.section_path if last.section_path != first.section_path else None
        if paragraph_start is not None and paragraph_end is not None:
            coordinate = f"paragraphs {paragraph_start}–{paragraph_end}"
        else:
            coordinate = f"table {table_index}"
        display_path = " > ".join(first.section_path)
        display = f"{display_path} > {coordinate}" if display_path else coordinate.capitalize()
        return SourceLocation(
            type="docx_section_paragraph",
            section_path=list(first.section_path),
            section_path_end=list(section_path_end) if section_path_end else None,
            paragraph_start=paragraph_start,
            paragraph_end=paragraph_end,
            table_index=table_index,
            display=display,
        )

    @staticmethod
    def _page_display(start: int | None, end: int | None) -> str:
        if start == end:
            return f"Page {start}"
        return f"Pages {start}–{end}"

    @staticmethod
    def _slide_display(start: int | None, end: int | None) -> str:
        if start == end:
            return f"Slide {start}"
        return f"Slides {start}–{end}"

