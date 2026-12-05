from dataclasses import dataclass
from typing import Any, Optional

import tiktoken

from app.services.document_parser_service import ParsedSection

_ENCODER = tiktoken.get_encoding("cl100k_base")


@dataclass
class TextChunk:
    content: str
    token_count: int
    start_line: Optional[int] = None
    end_line: Optional[int] = None
    page_number: Optional[int] = None
    metadata: Optional[dict[str, Any]] = None


def count_tokens(text: str) -> int:
    return len(_ENCODER.encode(text))


def chunk_prose(
    text: str,
    *,
    chunk_size: int = 450,
    chunk_overlap: int = 64,
    page_number: Optional[int] = None,
    metadata: Optional[dict[str, Any]] = None,
) -> list[TextChunk]:
    """
    Token-aware sliding-window chunking preserving 1-based line provenance.
    """
    if not text or not text.strip():
        return []

    lines = text.splitlines()
    line_records: list[tuple[int, str, int]] = [
        (idx, line, len(_ENCODER.encode(line + "\n")))
        for idx, line in enumerate(lines, start=1)
    ]

    chunks: list[TextChunk] = []
    i = 0
    n = len(line_records)

    while i < n:
        window_lines: list[tuple[int, str, int]] = []
        window_tokens = 0
        j = i

        while j < n:
            line_no, line_text, line_tokens = line_records[j]
            if window_lines and window_tokens + line_tokens > chunk_size:
                break
            window_lines.append((line_no, line_text, line_tokens))
            window_tokens += line_tokens
            j += 1

        content = "\n".join(item[1] for item in window_lines).strip()
        if content:
            tok_count = count_tokens(content)
            # Split oversized single-line blocks by raw tokens
            if tok_count > chunk_size and len(window_lines) == 1:
                tokens = _ENCODER.encode(content)
                step = max(1, chunk_size - chunk_overlap)
                for start in range(0, len(tokens), step):
                    sub_tokens = tokens[start : start + chunk_size]
                    sub_text = _ENCODER.decode(sub_tokens).strip()
                    if sub_text:
                        chunks.append(
                            TextChunk(
                                content=sub_text,
                                token_count=len(sub_tokens),
                                start_line=window_lines[0][0],
                                end_line=window_lines[0][0],
                                page_number=page_number,
                                metadata=metadata,
                            )
                        )
            else:
                chunks.append(
                    TextChunk(
                        content=content,
                        token_count=tok_count,
                        start_line=window_lines[0][0],
                        end_line=window_lines[-1][0],
                        page_number=page_number,
                        metadata=metadata,
                    )
                )

        if j >= n:
            break

        # Step back from j to retain ~chunk_overlap tokens of context
        overlap_tokens = 0
        next_i = j
        while next_i > i + 1 and overlap_tokens < chunk_overlap:
            next_i -= 1
            overlap_tokens += line_records[next_i][2]
        if next_i <= i:
            next_i = i + 1
        i = next_i

    return chunks


def chunk_sections(
    sections: list[ParsedSection],
    *,
    chunk_size: int = 450,
    chunk_overlap: int = 64,
) -> list[TextChunk]:
    """Chunk a list of parsed sections while preserving each section's page/metadata."""
    all_chunks: list[TextChunk] = []
    for section in sections:
        all_chunks.extend(
            chunk_prose(
                section.text,
                chunk_size=chunk_size,
                chunk_overlap=chunk_overlap,
                page_number=section.page_number,
                metadata=section.metadata,
            )
        )
    return all_chunks


def chunk_code(code: str, *, language: str) -> list[TextChunk]:
    """Phase 2 placeholder: AST-boundary code chunking."""
    raise NotImplementedError("chunk_code is outside the Phase 1 scope.")
