from __future__ import annotations

import pytest

from ai_app.models import Document
from ai_app.splitter import split_fixed, split_markdown


def make_document(content: str) -> Document:
    return Document.create(source="memory.md", title="文档", content=content)


def test_fixed_split_keeps_offsets_overlap_and_stable_ids() -> None:
    document = make_document("abcdefghij")

    chunks = split_fixed(document, chunk_size=4, overlap=1)

    assert [(chunk.content, chunk.start_offset, chunk.end_offset) for chunk in chunks] == [
        ("abcd", 0, 4),
        ("defg", 3, 7),
        ("ghij", 6, 10),
    ]
    assert [chunk.id for chunk in chunks] == [chunk.id for chunk in split_fixed(document, chunk_size=4, overlap=1)]
    assert all(chunk.source == "memory.md" and chunk.metadata == document.metadata for chunk in chunks)


def test_markdown_split_keeps_heading_path_and_falls_back_for_long_paragraph() -> None:
    document = make_document("# 指南\n\n短段。\n\n## 规则\n\nabcdefghij")

    chunks = split_markdown(document, chunk_size=4, overlap=1)

    assert [(chunk.content, chunk.title_path) for chunk in chunks] == [
        ("短段。", ("指南",)),
        ("abcd", ("指南", "规则")),
        ("defg", ("指南", "规则")),
        ("ghij", ("指南", "规则")),
    ]
    assert all(document.content[chunk.start_offset : chunk.end_offset] == chunk.content for chunk in chunks)


@pytest.mark.parametrize("chunk_size, overlap", [(0, 0), (4, -1), (4, 4)])
def test_split_rejects_invalid_window(chunk_size: int, overlap: int) -> None:
    document = make_document("内容")

    with pytest.raises(ValueError):
        split_fixed(document, chunk_size=chunk_size, overlap=overlap)
