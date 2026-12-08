from __future__ import annotations

import numpy as np

from ai_app.lexical import LexicalIndex
from ai_app.models import Chunk, Document
from ai_app.retrieval import DenseRetriever, HybridRetriever, RuleReranker
from ai_app.vector_store import NumpyVectorStore, SearchResult


def _chunks() -> list[Chunk]:
    alpha = Document.create(source="alpha.md", title="Python 测试", content="pytest 测试空列表")
    beta = Document.create(source="beta.md", title="检索", content="RRF 融合向量候选")
    return [
        Chunk.create(alpha, content=alpha.content, start_offset=0, end_offset=len(alpha.content)),
        Chunk.create(beta, content=beta.content, start_offset=0, end_offset=len(beta.content)),
    ]


def test_hybrid_rrf_is_stable_and_filters_before_both_candidates(tmp_path) -> None:
    chunks = _chunks()
    store = NumpyVectorStore(tmp_path / "index")
    store.upsert(chunks, np.array([[1.0, 0.0], [1.0, 0.0]], dtype=np.float32))
    retriever = HybridRetriever(DenseRetriever(store), LexicalIndex(chunks), rrf_k=10, candidate_k=2)

    results = retriever.search("pytest", np.array([1.0, 0.0], dtype=np.float32), top_k=2, allowed_document_ids=[chunks[0].document_id])

    assert [result.chunk.id for result in results] == [chunks[0].id]
    assert results[0].score == 2 / 11


def test_rule_reranker_only_reorders_existing_candidates_stably() -> None:
    chunks = _chunks()
    candidates = [SearchResult(chunks[1], 0.9), SearchResult(chunks[0], 0.1)]

    results = RuleReranker().rerank("pytest", candidates, top_k=2)

    assert [result.chunk.id for result in results] == [chunks[0].id, chunks[1].id]
    assert RuleReranker().rerank("不存在", candidates, top_k=2) == candidates
