"""Check whether the three development reports describe one comparable run."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def compare(top_k: dict, ranking: dict, generation: dict) -> dict:
    reports = (top_k, ranking, generation)
    if {report["split"] for report in reports} != {"development"}:
        raise ValueError("Expected development reports from lessons 79–81.")
    if len({report["data_sha256"] for report in reports}) != 1:
        raise ValueError("The reports use different data revisions.")
    if len({report["candidate_limit"] for report in reports}) != 1:
        raise ValueError("The reports use different candidate limits.")
    k = generation["top_k"]
    configs = [run for run in top_k["runs"] if run["k"] == k]
    if len(configs) != 1 or ranking["top_k"] != k or top_k["budget_chars"] != generation["budget_chars"]:
        raise ValueError("The reports use incompatible Top-K or character budgets.")
    reranker = generation["reranker_weights_sha256"]
    method = "cross_encoder" if reranker is not None else "lexical"
    if reranker is not None and (ranking["model"] or {}).get("weights_sha256") != reranker:
        raise ValueError("Ranking and generation used different reranker weights.")
    ranked_sources = ranking["runs"][method]["top_sources"]
    candidates = top_k["candidate_sources"]
    cases = generation["records"]
    if sorted(case["id"] for case in cases) != sorted(candidates):
        raise ValueError("The reports cover different queries.")
    answerable = candidate_complete = ranked_complete = context_complete = no_gold = 0
    for case in cases:
        case_id = case["id"]
        if case["candidate_sources"] != candidates[case_id] or case["ranked_top_sources"] != ranked_sources[case_id]:
            raise ValueError(f"Candidate or ranked sources differ for {case_id}.")
        gold = set(case["gold_sources"])
        if not gold:
            no_gold += 1
            continue
        answerable += 1
        candidate_complete += gold <= set(case["candidate_sources"])
        ranked_complete += gold <= set(case["ranked_top_sources"])
        context_complete += gold <= set(case["runs"]["retrieved"]["sources"])
    return {
        "split": "development", "method": method, "k": k, "answerable": answerable,
        "candidate_complete": candidate_complete, "ranked_complete": ranked_complete,
        "context_complete": context_complete, "no_gold_cases_for_separate_review": no_gold,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("top_k", type=Path)
    parser.add_argument("ranking", type=Path)
    parser.add_argument("generation", type=Path)
    args = parser.parse_args()
    try:
        reports = [json.loads(path.read_text(encoding="utf-8")) for path in (args.top_k, args.ranking, args.generation)]
        print(json.dumps(compare(*reports), indent=2, ensure_ascii=False))
    except (KeyError, OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
