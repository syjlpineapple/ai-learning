"""只读 UTF-8 TXT 与 Markdown 的文档读取器。"""

from __future__ import annotations

import re
from pathlib import Path

from ai_app.errors import DocumentReadError, unsupported_type_message
from ai_app.models import Document
from ai_app.text import clean_text

_SUPPORTED_SUFFIXES = {".txt", ".md", ".markdown"}
_HEADING = re.compile(r"^\s{0,3}#\s+(.+?)(?:\s+#+)?\s*$", re.MULTILINE)


def _title_for(path: Path, content: str) -> str:
    """Markdown 优先采用第一个一级标题，其余采用文件名。"""
    if path.suffix.lower() in {".md", ".markdown"}:
        match = _HEADING.search(content)
        if match:
            return match.group(1).strip()
    return path.stem


def read_document(path: str | Path) -> Document:
    """读取并清洗一个受支持文档，失败时给出可操作的中文错误。"""
    source_path = Path(path)
    if source_path.suffix.lower() not in _SUPPORTED_SUFFIXES:
        raise DocumentReadError(unsupported_type_message(source_path))

    try:
        raw = source_path.read_text(encoding="utf-8-sig")
    except FileNotFoundError as error:
        raise DocumentReadError(f"文档不存在：{source_path}。请检查路径后重试。") from error
    except IsADirectoryError as error:
        raise DocumentReadError(f"文档路径是目录：{source_path}。请传入一个 TXT 或 Markdown 文件。") from error
    except UnicodeDecodeError as error:
        raise DocumentReadError(
            f"文档编码不是 UTF-8：{source_path.name}。请转换为 UTF-8 或 UTF-8 BOM 后重试。"
        ) from error
    except OSError as error:
        raise DocumentReadError(f"无法读取文档：{source_path}。请检查文件权限和路径。") from error

    content = clean_text(raw)
    title = _title_for(source_path, content)
    return Document.create(
        source=str(source_path),
        title=title,
        title_path=(title,),
        metadata={"suffix": source_path.suffix.lower(), "encoding": "utf-8"},
        content=content,
    )
