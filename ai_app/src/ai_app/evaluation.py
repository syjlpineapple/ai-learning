"""RAG 检索指标和答案结构规则的纯函数。"""

from __future__ import annotations

from collections.abc import Collection, Sequence

from ai_app.rag import Answer, AnswerStatus, Citation
from ai_app.vector_store import SearchResult


def _validate_cases(
    ranked_results: Sequence[Sequence[SearchResult]],
    expected_chunk_ids: Sequence[Collection[str]],
    k: int,
) -> None:
    if k <= 0:
        raise ValueError("k 必须大于 0。")
    if len(ranked_results) != len(expected_chunk_ids):
        raise ValueError("检索结果与标注集数量必须一致。")


def hit_at_k(
    ranked_results: Sequence[Sequence[SearchResult]],
    expected_chunk_ids: Sequence[Collection[str]],
    k: int,
) -> float:
    """返回至少命中一个标注块的查询比例；空评测集定义为 0。"""
    _validate_cases(ranked_results, expected_chunk_ids, k)
    if not ranked_results:
        return 0.0
    hits = sum(
        bool({result.chunk.id for result in results[:k]} & set(expected))
        for results, expected in zip(ranked_results, expected_chunk_ids, strict=True)
    )
    return hits / len(ranked_results)


def recall_at_k(
    ranked_results: Sequence[Sequence[SearchResult]],
    expected_chunk_ids: Sequence[Collection[str]],
    k: int,
) -> float:
    """返回每条查询的标注块召回率均值；无标注的查询记为 0。"""
    _validate_cases(ranked_results, expected_chunk_ids, k)
    if not ranked_results:
        return 0.0
    recalls = []
    for results, expected in zip(ranked_results, expected_chunk_ids, strict=True):
        expected_ids = set(expected)
        if not expected_ids:
            recalls.append(0.0)
            continue
        retrieved_ids = {result.chunk.id for result in results[:k]}
        recalls.append(len(retrieved_ids & expected_ids) / len(expected_ids))
    return sum(recalls) / len(recalls)


def mean_reciprocal_rank(
    ranked_results: Sequence[Sequence[SearchResult]],
    expected_chunk_ids: Sequence[Collection[str]],
) -> float:
    """返回第一个标注块排名倒数的均值；没有命中或无标注记为 0。"""
    if len(ranked_results) != len(expected_chunk_ids):
        raise ValueError("检索结果与标注集数量必须一致。")
    if not ranked_results:
        return 0.0
    reciprocal_ranks = []
    for results, expected in zip(ranked_results, expected_chunk_ids, strict=True):
        expected_ids = set(expected)
        rank = next(
            (index for index, result in enumerate(results, start=1) if result.chunk.id in expected_ids),
            None,
        )
        reciprocal_ranks.append(0.0 if rank is None else 1.0 / rank)
    return sum(reciprocal_ranks) / len(reciprocal_ranks)


def answer_rule_errors(answer: Answer, results: Sequence[SearchResult]) -> tuple[str, ...]:
    """检查回答、状态和引用是否符合确定性结构规则。"""
    errors: list[str] = []
    if not answer.content.strip():
        errors.append("回答正文不能为空。")
    if answer.status is AnswerStatus.INSUFFICIENT_CONTEXT:
        if answer.citations:
            errors.append("资料不足的回答不能包含引用。")
        return tuple(errors)
    if answer.status is not AnswerStatus.ANSWERED:
        errors.append("回答状态无效。")
        return tuple(errors)
    if not answer.citations:
        errors.append("有依据的回答必须包含引用。")
        return tuple(errors)

    actual = {result.chunk.id: Citation.from_search_result(result) for result in results}
    for citation in answer.citations:
        if actual.get(citation.chunk_id) != citation:
            errors.append(f"引用 {citation.chunk_id} 不来自实际检索结果。")
    return tuple(errors)


def answer_meets_rules(answer: Answer, results: Sequence[SearchResult]) -> bool:
    """回答是否通过全部可自动检查的结构规则。"""
    return not answer_rule_errors(answer, results)
