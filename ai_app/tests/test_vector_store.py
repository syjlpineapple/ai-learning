from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from ai_app.models import Chunk, Document
from ai_app.vector_store import ChromaVectorStore, NumpyVectorStore


def _chunks() -> list[Chunk]:
    first = Document.create(source="one.md", title="一", content="Python 测试")
    second = Document.create(source="two.md", title="二", content="向量检索")
    return [
        Chunk.create(first, content=first.content, start_offset=0, end_offset=len(first.content)),
        Chunk.create(second, content=second.content, start_offset=0, end_offset=len(second.content)),
    ]


def test_numpy_store_persists_and_filters_before_returning(tmp_path: Path) -> None:
    chunks = _chunks()
    store = NumpyVectorStore(tmp_path / "numpy")
    store.upsert(chunks, np.array([[1.0, 0.0], [0.0, 1.0]], dtype=np.float32))

    reopened = NumpyVectorStore(tmp_path / "numpy")
    results = reopened.query(np.array([1.0, 0.0], dtype=np.float32), top_k=2, allowed_document_ids=[chunks[1].document_id])

    assert [result.chunk.id for result in results] == [chunks[1].id]
    assert results[0].score == pytest.approx(0.0)


def test_numpy_store_delete_persists_empty_index(tmp_path: Path) -> None:
    chunks = _chunks()
    store = NumpyVectorStore(tmp_path / "numpy")
    store.add(chunks, np.array([[1.0, 0.0], [0.0, 1.0]], dtype=np.float32))
    store.delete([chunk.document_id for chunk in chunks])

    reopened = NumpyVectorStore(tmp_path / "numpy")

    assert reopened.query(np.array([1.0, 0.0], dtype=np.float32), top_k=1) == []


def test_chroma_store_add_query_delete_and_persist(tmp_path: Path) -> None:
    pytest.importorskip("chromadb")
    chunks = _chunks()
    path = tmp_path / "chroma"
    store = ChromaVectorStore(path, collection_name="course_test")
    store.add(chunks, np.array([[1.0, 0.0], [0.0, 1.0]], dtype=np.float32))

    results = store.query(np.array([1.0, 0.0], dtype=np.float32), top_k=2, allowed_document_ids=[chunks[0].document_id])
    assert [result.chunk.id for result in results] == [chunks[0].id]

    reopened = ChromaVectorStore(path, collection_name="course_test")
    assert reopened.query(np.array([1.0, 0.0], dtype=np.float32), top_k=1)[0].chunk.id == chunks[0].id
    reopened.delete([chunks[0].document_id])
    remaining = reopened.query(np.array([1.0, 0.0], dtype=np.float32), top_k=2)
    assert [result.chunk.id for result in remaining] == [chunks[1].id]
