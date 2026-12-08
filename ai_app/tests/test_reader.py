from __future__ import annotations

from pathlib import Path

import pytest

from ai_app.errors import DocumentReadError
from ai_app.reader import read_document


def test_read_utf8_bom_markdown_builds_stable_immutable_document(tmp_path: Path) -> None:
    path = tmp_path / "notes.md"
    path.write_bytes("\ufeff# 标题\r\n\r\n第一段。  \r\n\r\n\r\n第二段。\r\n".encode("utf-8"))

    document = read_document(path)

    assert document.title == "标题"
    assert document.title_path == ("标题",)
    assert document.content == "# 标题\n\n第一段。\n\n第二段。"
    assert document.content_hash
    assert document.id == read_document(path).id
    with pytest.raises(TypeError):
        document.metadata["new"] = "value"  # type: ignore[index]


def test_read_rejects_pdf_with_actionable_message(tmp_path: Path) -> None:
    path = tmp_path / "manual.pdf"
    path.write_bytes(b"not a real pdf")

    with pytest.raises(DocumentReadError, match="不支持读取 PDF"):
        read_document(path)


def test_read_rejects_unknown_type_and_non_utf8(tmp_path: Path) -> None:
    csv_path = tmp_path / "notes.csv"
    csv_path.write_text("a,b", encoding="utf-8")
    gbk_path = tmp_path / "legacy.txt"
    gbk_path.write_bytes("中文".encode("gbk"))

    with pytest.raises(DocumentReadError, match="不支持的文档类型"):
        read_document(csv_path)
    with pytest.raises(DocumentReadError, match="不是 UTF-8"):
        read_document(gbk_path)
