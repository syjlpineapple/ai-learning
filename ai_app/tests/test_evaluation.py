from __future__ import annotations

from ai_app.evaluation import answer_meets_rules, answer_rule_errors, hit_at_k, mean_reciprocal_rank, recall_at_k
from ai_app.models import Chunk, Document
from ai_app.rag import Answer, AnswerStatus, Citation
from ai_app.vector_store import SearchResult


def _results() -> list[SearchResult]:
    document = Document.create(source="notes.md", title="笔记", content="一二三")
    chunks = [
        Chunk.create(document, content="一", start_offset=0, end_offset=1),
        Chunk.create(document, content="二", start_offset=1, end_offset=2),
        Chunk.create(document, content="三", start_offset=2, end_offset=3),
    ]
    return [SearchResult(chunk, 1.0 - index * 0.1) for index, chunk in enumerate(chunks)]


def test_retrieval_metrics_and_empty_boundaries() -> None:
    results = _results()
    ranked = [results, results[:1]]
    expected = [{results[1].chunk.id, results[2].chunk.id}, {results[2].chunk.id}]

    assert hit_at_k(ranked, expected, 2) == 0.5
    assert recall_at_k(ranked, expected, 2) == 0.25
    assert mean_reciprocal_rank(ranked, expected) == 0.25
    assert hit_at_k([], [], 1) == recall_at_k([], [], 1) == mean_reciprocal_rank([], []) == 0.0


def test_metrics_reject_invalid_k_and_mismatched_cases() -> None:
    results = _results()
    try:
        hit_at_k([results], [{results[0].chunk.id}], 0)
    except ValueError as error:
        assert "k" in str(error)
    else:
        raise AssertionError("应拒绝非正 k")
    try:
        recall_at_k([results], [], 1)
    except ValueError as error:
        assert "数量" in str(error)
    else:
        raise AssertionError("应拒绝不等长评测集")


def test_answer_rules_check_real_citations_and_refusals() -> None:
    result = _results()[0]
    valid = Answer(AnswerStatus.ANSWERED, "答案", (Citation.from_search_result(result),))
    forged = Answer(AnswerStatus.ANSWERED, "答案", (Citation("fake", "doc", "x", (), 0, 1, 1.0),))
    refusal = Answer(AnswerStatus.INSUFFICIENT_CONTEXT, "资料不足", (Citation.from_search_result(result),))

    assert answer_meets_rules(valid, [result])
    assert "不来自实际检索结果" in answer_rule_errors(forged, [result])[0]
    assert "不能包含引用" in answer_rule_errors(refusal, [result])[0]
