"""Compare lexical, rule, and local cross-encoder ranking on fixed candidates."""

from __future__ import annotations

import argparse
from hashlib import file_digest
from importlib.metadata import version
from pathlib import Path
import platform
from statistics import median
from time import perf_counter

import numpy as np

from ai_app.retrieval import RuleReranker
from ai_app.vector_store import SearchResult
from nlp.course79.course_79 import load_lab, metrics, publish

PAIR_MAX_LENGTH = 256


def weights_sha256(directory: Path) -> str:
    with (directory / "model.safetensors").open("rb") as weights:
        return file_digest(weights, "sha256").hexdigest()


class LocalCrossEncoder:
    def __init__(self, directory: Path, batch_size: int, threads: int) -> None:
        from sentence_transformers import CrossEncoder
        import torch

        self.weights_sha256 = weights_sha256(directory)
        torch.set_num_threads(threads)
        self.model = CrossEncoder(
            str(directory.resolve()), device="cpu", local_files_only=True, trust_remote_code=False,
            model_kwargs={"use_safetensors": True}, max_length=PAIR_MAX_LENGTH,
            activation_fn=torch.nn.Identity(),
        )
        self.batch_size = batch_size

    def rank(self, question: str, rows: list[SearchResult]) -> list[SearchResult]:
        if not rows:
            return []
        pairs = [(question, row.chunk.content) for row in rows]
        scores = np.asarray(self.model.predict(pairs, batch_size=self.batch_size, show_progress_bar=False))
        if scores.shape != (len(rows),) or not np.isfinite(scores).all():
            raise ValueError("Expected one finite score per query–passage pair.")
        order = sorted(range(len(rows)), key=lambda position: -float(scores[position]))
        return [rows[position] for position in order]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir", type=Path)
    parser.add_argument("--candidate-limit", type=int, default=8)
    parser.add_argument("--top-k", type=int, default=2)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--threads", type=int, default=2)
    parser.add_argument("--repeat", type=int, default=3)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if not 1 <= args.top_k <= args.candidate_limit or min(args.batch_size, args.threads, args.repeat) < 1:
        parser.error("Require 1 <= top-k <= candidate-limit and positive batch size, threads, and repeat.")
    lab = load_lab()
    candidates = lab.candidates(args.candidate_limit)
    rule = RuleReranker()
    methods = {
        "lexical": lambda _, rows: list(rows),
        "rule": lambda question, rows: rule.rerank(question, rows, top_k=len(rows)) if rows else [],
    }
    model = None
    if args.model_dir:
        model = LocalCrossEncoder(args.model_dir, args.batch_size, args.threads)
        methods["cross_encoder"] = model.rank

    runs = {}
    for name, rank in methods.items():
        for case in lab.cases:
            rank(case.question, candidates[case.id])
        timings = []
        ranking = {}
        for _ in range(args.repeat):
            for case in lab.cases:
                initial = candidates[case.id]
                started = perf_counter()
                ranked = rank(case.question, initial)
                elapsed = (perf_counter() - started) * 1000
                if initial:
                    timings.append(elapsed)
                if sorted(item.chunk.id for item in initial) != sorted(item.chunk.id for item in ranked):
                    raise ValueError(f"Candidate membership changed: {name}/{case.id}")
                ranking[case.id] = ranked
        runs[name] = {
            "metrics": metrics(lab, ranking, args.top_k),
            "median_rank_ms": round(median(timings), 4) if timings else None,
            "timed_queries": len(timings),
            "top_sources": {case_id: [item.chunk.source for item in rows[:args.top_k]] for case_id, rows in ranking.items()},
        }

    publish({
        "split": "development", "data_sha256": lab.data_sha256,
        "top_k": args.top_k, "candidate_limit": args.candidate_limit,
        "candidate_metrics": metrics(lab, candidates, args.candidate_limit),
        "batch_size": args.batch_size, "threads": args.threads, "repeat": args.repeat,
        "device": platform.machine() + " CPU",
        "model": {
            "directory_name": args.model_dir.name, "weights_sha256": model.weights_sha256,
            "sentence_transformers": version("sentence-transformers"),
            "transformers": version("transformers"), "torch": version("torch"),
            "pair_max_length": PAIR_MAX_LENGTH,
        } if model is not None else None,
        "runs": runs,
    }, args.output)


if __name__ == "__main__":
    main()
