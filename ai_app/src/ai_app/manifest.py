"""版本化索引清单：记录源文件摘要、当前文档 ID 与检索配置。"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Mapping


_MANIFEST_VERSION = 1
_FILENAME = "manifest.json"


@dataclass(frozen=True, slots=True)
class SourceEntry:
    content_hash: str
    document_id: str
    chunk_ids: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class IndexManifest:
    config: Mapping[str, object]
    sources: Mapping[str, SourceEntry] = field(default_factory=dict)
    version: int = _MANIFEST_VERSION

    @classmethod
    def empty(cls, config: Mapping[str, object]) -> "IndexManifest":
        return cls(dict(config))

    @classmethod
    def load(cls, directory: str | Path) -> "IndexManifest | None":
        path = Path(directory) / _FILENAME
        if not path.exists():
            return None
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if data.get("version") != _MANIFEST_VERSION:
                raise ValueError("索引清单版本不兼容，请使用新索引目录或重建索引。")
            records = data["sources"]
            sources = {
                key: SourceEntry(str(value["content_hash"]), str(value["document_id"]), tuple(value["chunk_ids"]))
                for key, value in records.items()
            }
            return cls(dict(data["config"]), sources)
        except (KeyError, TypeError, json.JSONDecodeError) as error:
            raise ValueError(f"无法读取索引清单：{path}。") from error

    def validate_config(self, config: Mapping[str, object]) -> None:
        if dict(self.config) != dict(config):
            raise ValueError("索引配置与 manifest 不兼容，请使用新的索引目录或显式重建。")

    def save(self, directory: str | Path) -> None:
        path = Path(directory) / _FILENAME
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "version": self.version,
            "config": dict(self.config),
            "sources": {key: asdict(value) for key, value in self.sources.items()},
        }
        with NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False, suffix=".tmp") as temporary:
            json.dump(payload, temporary, ensure_ascii=False, indent=2)
            temporary.write("\n")
            temporary_path = Path(temporary.name)
        temporary_path.replace(path)

    def with_sources(self, sources: Mapping[str, SourceEntry]) -> "IndexManifest":
        return IndexManifest(dict(self.config), dict(sources))
