"""确定性的词法稀疏检索索引，不依赖外部中文分词器。"""

from __future__ import annotations

from collections import Counter, defaultdict
import json
from math import log
from pathlib import Path
import re
from typing import Collection, Iterable

from ai_app.models import Chunk
from ai_app.vector_store import SearchResult

_TOKEN = re.compile(r"[\w]+|[\u4e00-\u9fff]|[^\s\w]", re.UNICODE)
_FILENAME = "lexical_index.json"


def tokenize(text: str) -> tuple[str, ...]:
    """以 Unicode 词、单个汉字和标点构成可复现的教学 token。"""
    return tuple(token.lower() for token in _TOKEN.findall(text) if token.strip())


class LexicalIndex:
    """内存倒排索引，使用 TF-IDF 词项权重并按 ID 稳定断开平分。"""

    def __init__(self, chunks: Iterable[Chunk] = ()) -> None:
        self._chunks: dict[str, Chunk] = {}
        self._term_counts: dict[str, Counter[str]] = {}
        self._document_frequency: Counter[str] = Counter()
        self.rebuild(chunks)

    def rebuild(self, chunks: Iterable[Chunk]) -> None:
        self._chunks = {chunk.id: chunk for chunk in chunks}
        self._term_counts = {}
        self._document_frequency = Counter()
        for chunk_id, chunk in self._chunks.items():
            counts = Counter(tokenize(f"{' '.join(chunk.title_path)} {chunk.content}"))
            self._term_counts[chunk_id] = counts
            self._document_frequency.update(counts.keys())

    def query(
        self,
        text: str,
        *,
        top_k: int,
        allowed_document_ids: Collection[str] | None = None,
    ) -> list[SearchResult]:
        """先依据文档白名单选候选，再计算词法分数。"""
        if top_k <= 0:
            raise ValueError("top_k 必须大于 0。")
        allowed = None if allowed_document_ids is None else set(allowed_document_ids)
        if allowed is not None and not allowed:
            return []
        query_counts = Counter(tokenize(text))
        if not query_counts:
            return []
        total = len(self._chunks)
        scores: defaultdict[str, float] = defaultdict(float)
        for term, query_count in query_counts.items():
            frequency = self._document_frequency.get(term, 0)
            if not frequency:
                continue
            inverse_frequency = log((total + 1) / (frequency + 1)) + 1.0
            for chunk_id, counts in self._term_counts.items():
                chunk = self._chunks[chunk_id]
                if allowed is not None and chunk.document_id not in allowed:
                    continue
                term_count = counts.get(term, 0)
                if term_count:
                    scores[chunk_id] += query_count * (1.0 + log(term_count)) * inverse_frequency
        results = [SearchResult(self._chunks[chunk_id], score) for chunk_id, score in scores.items()]
        return sorted(results, key=lambda result: (-result.score, result.chunk.id))[:top_k]

    @property
    def chunks(self) -> tuple[Chunk, ...]:
        return tuple(self._chunks.values())

    def save(self, directory: str | Path) -> None:
        path = Path(directory) / _FILENAME
        path.parent.mkdir(parents=True, exist_ok=True)
        records = [
            {
                "id": chunk.id,
                "document_id": chunk.document_id,
                "source": chunk.source,
                "title": chunk.title,
                "title_path": list(chunk.title_path),
                "metadata": dict(chunk.metadata),
                "content": chunk.content,
                "content_hash": chunk.content_hash,
                "start_offset": chunk.start_offset,
                "end_offset": chunk.end_offset,
            }
            for chunk in self._chunks.values()
        ]
        path.write_text(json.dumps({"version": 1, "chunks": records}, ensure_ascii=False, indent=2), encoding="utf-8")

    @classmethod
    def load(cls, directory: str | Path) -> "LexicalIndex":
        path = Path(directory) / _FILENAME
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError as error:
            raise ValueError(f"词法索引不存在：{path}。请先执行 build 或 update。") from error
        except (OSError, json.JSONDecodeError) as error:
            raise ValueError(f"无法读取词法索引：{path}。") from error
        if data.get("version") != 1 or not isinstance(data.get("chunks"), list):
            raise ValueError("词法索引格式不兼容，请重建索引。")
        chunks = []
        for record in data["chunks"]:
            chunks.append(
                Chunk(
                    id=str(record["id"]), document_id=str(record["document_id"]), source=str(record["source"]),
                    title=str(record["title"]), title_path=tuple(record["title_path"]), metadata=record.get("metadata", {}),
                    content=str(record["content"]), content_hash=str(record["content_hash"]),
                    start_offset=int(record["start_offset"]), end_offset=int(record["end_offset"]),
                )
            )
        return cls(chunks)
