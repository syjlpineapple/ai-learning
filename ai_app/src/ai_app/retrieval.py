"""稠密、词法和 RRF 混合检索，以及可解释的规则重排序。"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Collection, Protocol, Sequence, runtime_checkable

import numpy as np

from ai_app.lexical import LexicalIndex, tokenize
from ai_app.vector_store import SearchResult, VectorStore


@runtime_checkable
class Retriever(Protocol):
    """接收原始查询和查询向量的检索契约。"""

    def search(
        self,
        query_text: str,
        query_vector: np.ndarray,
        *,
        top_k: int,
        allowed_document_ids: Collection[str] | None = None,
    ) -> list[SearchResult]: ...


@runtime_checkable
class Reranker(Protocol):
    """只重排既有候选，不能生成或扩大候选集。"""

    def rerank(self, query_text: str, candidates: Sequence[SearchResult], *, top_k: int) -> list[SearchResult]: ...


@dataclass(frozen=True, slots=True)
class DenseRetriever:
    store: VectorStore

    def search(self, query_text: str, query_vector: np.ndarray, *, top_k: int, allowed_document_ids: Collection[str] | None = None) -> list[SearchResult]:
        del query_text
        return self.store.query(query_vector, top_k=top_k, allowed_document_ids=allowed_document_ids)


@dataclass(frozen=True, slots=True)
class RuleReranker:
    """按精确词项、完整短语和标题命中排序的确定性规则重排器。

    它不是语义 reranker，也不调用模型；分数只代表教学用的规则命中。
    """

    title_weight: float = 2.0
    phrase_weight: float = 3.0

    def rerank(self, query_text: str, candidates: Sequence[SearchResult], *, top_k: int) -> list[SearchResult]:
        if top_k <= 0:
            raise ValueError("top_k 必须大于 0。")
        terms = set(tokenize(query_text))
        normalized_query = " ".join(tokenize(query_text))
        scored = []
        for original_rank, candidate in enumerate(candidates, start=1):
            content_terms = set(tokenize(candidate.chunk.content))
            title_terms = set(tokenize(" ".join(candidate.chunk.title_path)))
            score = float(len(terms & content_terms)) + self.title_weight * len(terms & title_terms)
            if normalized_query and normalized_query in " ".join(tokenize(candidate.chunk.content)):
                score += self.phrase_weight
            scored.append((score, original_rank, candidate.chunk.id, candidate))
        return [item[3] for item in sorted(scored, key=lambda item: (-item[0], item[1], item[2]))[:top_k]]


@dataclass(frozen=True, slots=True)
class HybridRetriever:
    """对各路已授权候选分别排名，再用 Reciprocal Rank Fusion 融合。"""

    dense: DenseRetriever
    lexical: LexicalIndex
    rrf_k: int = 60
    candidate_k: int = 10
    reranker: Reranker | None = None

    def __post_init__(self) -> None:
        if self.rrf_k <= 0 or self.candidate_k <= 0:
            raise ValueError("rrf_k 与 candidate_k 必须大于 0。")

    def search(self, query_text: str, query_vector: np.ndarray, *, top_k: int, allowed_document_ids: Collection[str] | None = None) -> list[SearchResult]:
        if top_k <= 0:
            raise ValueError("top_k 必须大于 0。")
        allowed = None if allowed_document_ids is None else set(allowed_document_ids)
        if allowed is not None and not allowed:
            return []
        dense_results = self.dense.search(query_text, query_vector, top_k=self.candidate_k, allowed_document_ids=allowed)
        lexical_results = self.lexical.query(query_text, top_k=self.candidate_k, allowed_document_ids=allowed)
        fused: dict[str, tuple[SearchResult, float]] = {}
        for ranking in (dense_results, lexical_results):
            for rank, result in enumerate(sorted(ranking, key=lambda item: (-item.score, item.chunk.id)), start=1):
                existing = fused.get(result.chunk.id)
                score = 1.0 / (self.rrf_k + rank) + (existing[1] if existing else 0.0)
                fused[result.chunk.id] = (result, score)
        candidates = [SearchResult(result.chunk, score) for result, score in fused.values()]
        # 防御性再次检查：混合与重排阶段都不允许未授权块留下。
        if allowed is not None:
            candidates = [result for result in candidates if result.chunk.document_id in allowed]
        ordered = sorted(candidates, key=lambda item: (-item.score, item.chunk.id))
        if self.reranker is not None:
            ordered = self.reranker.rerank(query_text, ordered, top_k=top_k)
        return ordered[:top_k]
