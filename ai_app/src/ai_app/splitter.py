"""固定窗口与 Markdown 标题段落切块。"""

from __future__ import annotations

import re

from ai_app.models import Chunk, Document

_HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")


def _validate_sizes(chunk_size: int, overlap: int) -> None:
    if chunk_size <= 0:
        raise ValueError("chunk_size 必须大于 0")
    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap 必须大于等于 0 且小于 chunk_size")


def split_fixed(document: Document, *, chunk_size: int = 500, overlap: int = 50) -> list[Chunk]:
    """按字符固定窗口切块，保留原文中的精确偏移量。"""
    _validate_sizes(chunk_size, overlap)
    if not document.content:
        return []

    step = chunk_size - overlap
    chunks: list[Chunk] = []
    for start in range(0, len(document.content), step):
        end = min(start + chunk_size, len(document.content))
        chunks.append(Chunk.create(document, content=document.content[start:end], start_offset=start, end_offset=end))
        if end == len(document.content):
            break
    return chunks


def _append_fixed_segment(
    chunks: list[Chunk],
    document: Document,
    text: str,
    start: int,
    path: tuple[str, ...],
    chunk_size: int,
    overlap: int,
) -> None:
    """把过长段落回退为固定窗口；偏移仍指向整个文档。"""
    step = chunk_size - overlap
    for relative_start in range(0, len(text), step):
        relative_end = min(relative_start + chunk_size, len(text))
        chunks.append(
            Chunk.create(
                document,
                content=text[relative_start:relative_end],
                start_offset=start + relative_start,
                end_offset=start + relative_end,
                title_path=path,
            )
        )
        if relative_end == len(text):
            return


def split_markdown(document: Document, *, chunk_size: int = 500, overlap: int = 50) -> list[Chunk]:
    """按 Markdown 标题下的段落切块，长段落才回退为固定窗口。

    非 Markdown 文档也可调用：它会把内容当作一个无标题层级的段落流处理。
    """
    _validate_sizes(chunk_size, overlap)
    if not document.content:
        return []

    chunks: list[Chunk] = []
    heading_stack: list[str] = []
    paragraph_start: int | None = None
    lines = document.content.splitlines(keepends=True)
    position = 0

    def flush_paragraph(end: int) -> None:
        nonlocal paragraph_start
        if paragraph_start is None:
            return
        text = document.content[paragraph_start:end].strip()
        if text:
            start = paragraph_start + len(document.content[paragraph_start:end]) - len(document.content[paragraph_start:end].lstrip())
            path = tuple(heading_stack) or document.title_path
            if len(text) <= chunk_size:
                chunks.append(Chunk.create(document, content=text, start_offset=start, end_offset=start + len(text), title_path=path))
            else:
                _append_fixed_segment(chunks, document, text, start, path, chunk_size, overlap)
        paragraph_start = None

    for line in lines:
        line_end = position + len(line)
        heading = _HEADING.match(line.rstrip("\n"))
        if heading:
            flush_paragraph(position)
            level = len(heading.group(1))
            heading_stack[level - 1 :] = [heading.group(2).strip()]
        elif line.strip():
            if paragraph_start is None:
                paragraph_start = position
        else:
            flush_paragraph(position)
        position = line_end
    flush_paragraph(len(document.content))
    return chunks
