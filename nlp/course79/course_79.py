"""Evaluate Top-K and the context budget on a public teaching corpus."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
from statistics import mean

from ai_app.evaluation import hit_at_k, mean_reciprocal_rank, recall_at_k
from ai_app.lexical import LexicalIndex
from ai_app.models import Chunk, Document
from ai_app.vector_store import SearchResult

DEVELOPMENT = Path(__file__).with_name("development.json")


@dataclass(frozen=True)
class Case:
    id: str
    question: str
    evidence: tuple[str, ...]


@dataclass(frozen=True)
class Lab:
    chunks: dict[str, Chunk]
    public_ids: frozenset[str]
    cases: tuple[Case, ...]
    data_sha256: str

    def candidates(self, limit: int) -> dict[str, list[SearchResult]]:
        index = LexicalIndex(self.chunks.values())
        return {
            case.id: index.query(case.question, top_k=limit, allowed_document_ids=self.public_ids)
            for case in self.cases
        }


def load_lab(path: Path = DEVELOPMENT) -> Lab:
    raw = path.read_bytes()
    data = json.loads(raw)
    if data["split"] != "development":
        raise ValueError("Lessons 79–81 use the development split.")
    chunks = {}
    public_ids = set()
    for entry in data["passages"]:
        source = entry["source"]
        if source in chunks or not entry["text"].strip():
            raise ValueError(f"Duplicate source or empty passage: {source}")
        doc = Document.create(source=source, title=entry["title"], content=entry["text"])
        chunks[source] = Chunk.create(doc, content=doc.content, start_offset=0, end_offset=len(doc.content))
        if entry["public"] is True:
            public_ids.add(doc.id)
    cases = tuple(Case(row["id"], row["question"], tuple(row["evidence"])) for row in data["cases"])
    if len({case.id for case in cases}) != len(cases):
        raise ValueError("Case IDs must be unique.")
    for case in cases:
        if any(source not in chunks or chunks[source].document_id not in public_ids for source in case.evidence):
            raise ValueError(f"Expected evidence must be public: {case.id}")
    return Lab(chunks, frozenset(public_ids), cases, sha256(raw).hexdigest())


def select_context(ranking: list[SearchResult], top_k: int, budget: int) -> list[SearchResult]:
    """Keep a ranked prefix of whole passages within the text character budget."""
    if top_k < 1 or budget < 1:
        raise ValueError("Top-K and the character budget must be positive.")
    context = []
    remaining = budget
    for result in ranking[:top_k]:
        length = len(result.chunk.content)
        if length > remaining:
            break
        context.append(result)
        remaining -= length
    return context


def metrics(lab: Lab, rankings: dict[str, list[SearchResult]], top_k: int) -> dict[str, int | float]:
    answerable = [case for case in lab.cases if case.evidence]
    ranked = [rankings[case.id][:top_k] for case in answerable]
    expected = [{lab.chunks[source].id for source in case.evidence} for case in answerable]
    complete = sum(
        gold <= {result.chunk.id for result in results}
        for gold, results in zip(expected, ranked, strict=True)
    )
    return {
        "answerable_cases": len(answerable),
        "hit": hit_at_k(ranked, expected, top_k),
        "recall": recall_at_k(ranked, expected, top_k),
        "mrr": mean_reciprocal_rank(ranked, expected),
        "complete": complete,
    }


def publish(report: dict, output: Path | None) -> None:
    text = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
    if output is not None:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(text + "\n", encoding="utf-8")
    print(text)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate-limit", type=int, default=8)
    parser.add_argument("--top-k", type=int, nargs="+", default=[1, 2, 4])
    parser.add_argument("--budget", type=int, default=240)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if not 1 <= min(args.top_k) <= max(args.top_k) <= args.candidate_limit or args.budget < 1:
        parser.error("Require 1 <= top-k <= candidate-limit and a positive budget.")
    lab = load_lab()
    rankings = lab.candidates(args.candidate_limit)
    runs = []
    for k in args.top_k:
        contexts = {case.id: select_context(rankings[case.id], k, args.budget) for case in lab.cases}
        runs.append({
            "k": k,
            "before_budget": metrics(lab, rankings, k),
            "after_budget": metrics(lab, contexts, k),
            "mean_context_chars_answerable": round(mean(
                sum(len(item.chunk.content) for item in contexts[case.id])
                for case in lab.cases if case.evidence
            ), 1),
            "context_sources": {case_id: [item.chunk.source for item in rows] for case_id, rows in contexts.items()},
        })
    publish({
        "split": "development", "data_sha256": lab.data_sha256,
        "candidate_limit": args.candidate_limit, "budget_chars": args.budget,
        "candidate_sources": {case_id: [item.chunk.source for item in rows] for case_id, rows in rankings.items()},
        "runs": runs,
    }, args.output)


if __name__ == "__main__":
    main()
