"""不可变的文档与文本块值对象。"""

from __future__ import annotations

from dataclasses import dataclass, field
from hashlib import sha256
from types import MappingProxyType
from typing import Mapping


def stable_hash(*parts: str) -> str:
    """用分隔符避免不同字段组合产生相同摘要输入。"""
    digest = sha256()
    for part in parts:
        encoded = part.encode("utf-8")
        digest.update(len(encoded).to_bytes(8, "big"))
        digest.update(encoded)
    return digest.hexdigest()


def freeze_metadata(metadata: Mapping[str, str] | None) -> Mapping[str, str]:
    """复制并冻结元数据，避免 frozen dataclass 内仍保留可变字典。"""
    return MappingProxyType(dict(metadata or {}))


@dataclass(frozen=True, slots=True)
class Document:
    """已读入并清洗的源文档。ID 由来源和正文稳定计算。"""

    id: str
    source: str
    title: str
    title_path: tuple[str, ...]
    metadata: Mapping[str, str] = field(default_factory=lambda: MappingProxyType({}))
    content: str = ""
    content_hash: str = ""

    @classmethod
    def create(
        cls,
        *,
        source: str,
        title: str,
        content: str,
        title_path: tuple[str, ...] = (),
        metadata: Mapping[str, str] | None = None,
    ) -> "Document":
        """从规范化内容创建带稳定 ID 与内容摘要的文档。"""
        content_hash = stable_hash(content)
        return cls(
            id=stable_hash(source, content_hash),
            source=source,
            title=title,
            title_path=title_path or (title,),
            metadata=freeze_metadata(metadata),
            content=content,
            content_hash=content_hash,
        )


@dataclass(frozen=True, slots=True)
class Chunk:
    """带来源定位信息的不可变文本块。"""

    id: str
    document_id: str
    source: str
    title: str
    title_path: tuple[str, ...]
    metadata: Mapping[str, str] = field(default_factory=lambda: MappingProxyType({}))
    content: str = ""
    content_hash: str = ""
    start_offset: int = 0
    end_offset: int = 0

    @classmethod
    def create(
        cls,
        document: Document,
        *,
        content: str,
        start_offset: int,
        end_offset: int,
        title_path: tuple[str, ...] | None = None,
    ) -> "Chunk":
        """从文档的一段正文创建可追溯文本块。"""
        content_hash = stable_hash(content)
        path = title_path or document.title_path
        return cls(
            id=stable_hash(document.id, str(start_offset), str(end_offset), content_hash),
            document_id=document.id,
            source=document.source,
            title=document.title,
            title_path=path,
            metadata=freeze_metadata(document.metadata),
            content=content,
            content_hash=content_hash,
            start_offset=start_offset,
            end_offset=end_offset,
        )
