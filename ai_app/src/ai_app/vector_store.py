"""可持久化的 NumPy 与 Chroma 向量存储。"""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
from typing import Collection, Protocol, Sequence, runtime_checkable

import numpy as np

from ai_app.models import Chunk, freeze_metadata


class VectorStoreError(ValueError):
    """向量存储参数、索引文件或后端状态无效。"""


@dataclass(frozen=True, slots=True)
class SearchResult:
    """一条带来源信息的检索结果。"""

    chunk: Chunk
    score: float


@runtime_checkable
class VectorStore(Protocol):
    """持久化向量存储的最小契约。"""

    def upsert(self, chunks: Sequence[Chunk], vectors: np.ndarray) -> None:
        """按稳定 Chunk ID 写入或替换向量。"""

    def query(
        self,
        vector: np.ndarray,
        *,
        top_k: int,
        allowed_document_ids: Collection[str] | None = None,
    ) -> list[SearchResult]:
        """在计算相似度前，按文档 ID 白名单限制候选集。"""

    def delete(self, document_ids: Collection[str]) -> None:
        """删除属于指定文档的全部块。"""

    def all_chunks(self) -> list[Chunk]:
        """返回当前索引的全部块，用于重建附属词法索引。"""


def _validate_vectors(chunks: Sequence[Chunk], vectors: np.ndarray) -> np.ndarray:
    matrix = np.asarray(vectors, dtype=np.float32)
    if matrix.ndim != 2:
        raise VectorStoreError("文档向量必须是二维矩阵。")
    if len(chunks) != matrix.shape[0]:
        raise VectorStoreError("文本块数量与文档向量数量不一致。")
    if not chunks and matrix.shape == (0, 0):
        return matrix
    if matrix.shape[1] == 0:
        raise VectorStoreError("文档向量维度必须大于 0。")
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    if np.any(norms == 0):
        raise VectorStoreError("文档向量不能包含零向量。")
    return (matrix / norms).astype(np.float32, copy=False)


def _validate_query(vector: np.ndarray, *, dimension: int, top_k: int) -> np.ndarray:
    if top_k <= 0:
        raise VectorStoreError("top_k 必须大于 0。")
    query = np.asarray(vector, dtype=np.float32)
    if query.ndim != 1 or query.shape[0] != dimension:
        raise VectorStoreError(f"查询向量维度必须为 {dimension}。")
    norm = float(np.linalg.norm(query))
    if norm == 0:
        raise VectorStoreError("查询向量不能是零向量。")
    return query / norm


def _chunk_to_dict(chunk: Chunk) -> dict[str, object]:
    return {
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


def _chunk_from_dict(data: dict[str, object]) -> Chunk:
    return Chunk(
        id=str(data["id"]),
        document_id=str(data["document_id"]),
        source=str(data["source"]),
        title=str(data["title"]),
        title_path=tuple(str(value) for value in data["title_path"]),  # type: ignore[index]
        metadata=freeze_metadata(data["metadata"]),  # type: ignore[arg-type]
        content=str(data["content"]),
        content_hash=str(data["content_hash"]),
        start_offset=int(data["start_offset"]),
        end_offset=int(data["end_offset"]),
    )


class NumpyVectorStore:
    """用 NPZ 文件持久化的教学向量库，使用余弦相似度检索。"""

    _FILENAME = "index.npz"

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self._chunks: list[Chunk] = []
        self._vectors = np.empty((0, 0), dtype=np.float32)
        self._load()

    @property
    def _index_path(self) -> Path:
        return self.path / self._FILENAME

    @property
    def dimension(self) -> int | None:
        return None if not self._chunks else int(self._vectors.shape[1])

    def _load(self) -> None:
        if not self._index_path.exists():
            return
        try:
            with np.load(self._index_path, allow_pickle=False) as data:
                vectors = np.asarray(data["vectors"], dtype=np.float32)
                chunks_data = json.loads(str(data["chunks_json"].item()))
            chunks = [_chunk_from_dict(chunk) for chunk in chunks_data]
            self._vectors = _validate_vectors(chunks, vectors)
            self._chunks = chunks
        except (KeyError, OSError, ValueError, json.JSONDecodeError) as error:
            raise VectorStoreError(f"无法读取 NumPy 索引：{self._index_path}。") from error

    def _persist(self) -> None:
        self.path.mkdir(parents=True, exist_ok=True)
        chunks_json = json.dumps([_chunk_to_dict(chunk) for chunk in self._chunks], ensure_ascii=False)
        np.savez_compressed(self._index_path, vectors=self._vectors, chunks_json=np.array(chunks_json))

    def upsert(self, chunks: Sequence[Chunk], vectors: np.ndarray) -> None:
        if not chunks:
            return
        normalized = _validate_vectors(chunks, vectors)
        if self.dimension is not None and normalized.shape[1] != self.dimension:
            raise VectorStoreError(f"文档向量维度必须为 {self.dimension}。")
        records = {chunk.id: (chunk, vector) for chunk, vector in zip(self._chunks, self._vectors, strict=True)}
        records.update({chunk.id: (chunk, vector) for chunk, vector in zip(chunks, normalized, strict=True)})
        self._chunks = [record[0] for record in records.values()]
        self._vectors = np.vstack([record[1] for record in records.values()]).astype(np.float32, copy=False)
        self._persist()

    add = upsert

    def query(
        self,
        vector: np.ndarray,
        *,
        top_k: int,
        allowed_document_ids: Collection[str] | None = None,
    ) -> list[SearchResult]:
        if not self._chunks:
            return []
        query = _validate_query(vector, dimension=self._vectors.shape[1], top_k=top_k)
        allowed = None if allowed_document_ids is None else set(allowed_document_ids)
        if allowed is not None and not allowed:
            return []
        # 先依据白名单选择候选块，再做向量打分，不能在结果展示阶段才过滤。
        candidates = [index for index, chunk in enumerate(self._chunks) if allowed is None or chunk.document_id in allowed]
        scored = [SearchResult(self._chunks[index], float(np.dot(query, self._vectors[index]))) for index in candidates]
        return sorted(scored, key=lambda result: (-result.score, result.chunk.id))[:top_k]

    def all_chunks(self) -> list[Chunk]:
        """返回当前块的副本，供附属词法索引重建使用。"""
        return list(self._chunks)

    def delete(self, document_ids: Collection[str]) -> None:
        targets = set(document_ids)
        if not targets or not self._chunks:
            return
        kept = [index for index, chunk in enumerate(self._chunks) if chunk.document_id not in targets]
        self._chunks = [self._chunks[index] for index in kept]
        if kept:
            self._vectors = self._vectors[kept]
        else:
            self._vectors = np.empty((0, 0), dtype=np.float32)
        self._persist()


def _chroma_metadata(chunk: Chunk) -> dict[str, str | int]:
    return {
        "document_id": chunk.document_id,
        "source": chunk.source,
        "title": chunk.title,
        "title_path": json.dumps(chunk.title_path, ensure_ascii=False),
        "chunk_metadata": json.dumps(dict(chunk.metadata), ensure_ascii=False),
        "content_hash": chunk.content_hash,
        "start_offset": chunk.start_offset,
        "end_offset": chunk.end_offset,
    }


def _chunk_from_chroma(chunk_id: str, content: str, metadata: dict[str, object]) -> Chunk:
    return Chunk(
        id=chunk_id,
        document_id=str(metadata["document_id"]),
        source=str(metadata["source"]),
        title=str(metadata["title"]),
        title_path=tuple(json.loads(str(metadata["title_path"]))),
        metadata=freeze_metadata(json.loads(str(metadata["chunk_metadata"]))),
        content=content,
        content_hash=str(metadata["content_hash"]),
        start_offset=int(metadata["start_offset"]),
        end_offset=int(metadata["end_offset"]),
    )


class ChromaVectorStore:
    """Chroma 的持久化适配器，接口与 NumPy 后端保持一致。"""

    def __init__(self, path: str | Path, *, collection_name: str = "rag_chunks") -> None:
        try:
            import chromadb
        except ImportError as error:
            raise VectorStoreError("未安装 chromadb。请在 ai_app 中执行 uv sync。") from error
        self.path = Path(path)
        self._client = chromadb.PersistentClient(path=str(self.path))
        self._collection = self._client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def upsert(self, chunks: Sequence[Chunk], vectors: np.ndarray) -> None:
        if not chunks:
            return
        normalized = _validate_vectors(chunks, vectors)
        self._collection.upsert(
            ids=[chunk.id for chunk in chunks],
            embeddings=normalized.tolist(),
            documents=[chunk.content for chunk in chunks],
            metadatas=[_chroma_metadata(chunk) for chunk in chunks],
        )

    add = upsert

    def query(
        self,
        vector: np.ndarray,
        *,
        top_k: int,
        allowed_document_ids: Collection[str] | None = None,
    ) -> list[SearchResult]:
        if top_k <= 0:
            raise VectorStoreError("top_k 必须大于 0。")
        query = np.asarray(vector, dtype=np.float32)
        if query.ndim != 1:
            raise VectorStoreError("查询向量必须是一维向量。")
        norm = float(np.linalg.norm(query))
        if norm == 0:
            raise VectorStoreError("查询向量不能是零向量。")
        allowed = None if allowed_document_ids is None else sorted(set(allowed_document_ids))
        if allowed == []:
            return []
        where = None if allowed is None else {"document_id": {"$in": allowed}}
        response = self._collection.query(
            query_embeddings=[(query / norm).tolist()],
            n_results=top_k,
            where=where,
            include=["documents", "metadatas", "distances"],
        )
        ids = response["ids"][0]
        documents = response["documents"][0]
        metadatas = response["metadatas"][0]
        distances = response["distances"][0]
        results = [
            SearchResult(_chunk_from_chroma(chunk_id, content, metadata), 1.0 - float(distance))
            for chunk_id, content, metadata, distance in zip(ids, documents, metadatas, distances, strict=True)
        ]
        return sorted(results, key=lambda result: (-result.score, result.chunk.id))

    def all_chunks(self) -> list[Chunk]:
        """读取全部块，供附属词法索引重建使用。"""
        response = self._collection.get(include=["documents", "metadatas"])
        return [
            _chunk_from_chroma(chunk_id, content, metadata)
            for chunk_id, content, metadata in zip(
                response["ids"], response["documents"], response["metadatas"], strict=True
            )
        ]

    def delete(self, document_ids: Collection[str]) -> None:
        targets = sorted(set(document_ids))
        if not targets:
            return
        records = self._collection.get(where={"document_id": {"$in": targets}}, include=[])
        ids = records["ids"]
        if ids:
            self._collection.delete(ids=ids)
