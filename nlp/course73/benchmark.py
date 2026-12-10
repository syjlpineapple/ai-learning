"""Measure warm CPU classification with the course 36 TF-IDF pipeline."""

from __future__ import annotations

import argparse
from importlib.metadata import version
import json
from pathlib import Path
from time import perf_counter_ns

import joblib
import numpy as np
from threadpoolctl import threadpool_limits

MODEL_PATH = Path(__file__).resolve().parents[1] / "course36/models/LogisticRegression.pkl"
EXAMPLES = (
    "送得很快，包装也好",
    "等了两个小时，饭都凉了",
    "味道还可以，但是配送太慢",
    "骑手态度很好，下次还会点",
    "漏汤了，米饭也没熟",
    "这家份量足，送到还是热的",
    "餐具没有带，少了一份配菜",
    "口味偏淡，整体还可以",
)


def compare_batch_sizes(model, texts: list[str], repeats: int) -> list[dict]:
    baseline = model.predict_proba(texts)
    baseline_labels = baseline.argmax(axis=1)
    summary = []
    for size in (1, 8, 32):
        batches = [texts[start:start + size] for start in range(0, len(texts), size)]
        model.predict_proba(batches[0])
        request_ms = []
        elapsed_ns = 0
        max_difference = 0.0
        label_matches = 0
        for _ in range(repeats):
            outputs = []
            wall_started = perf_counter_ns()
            for batch in batches:
                started = perf_counter_ns()
                outputs.append(model.predict_proba(batch))
                request_ms.append((perf_counter_ns() - started) / 1e6)
            elapsed_ns += perf_counter_ns() - wall_started
            probabilities = np.vstack(outputs)
            max_difference = max(max_difference, float(np.max(np.abs(probabilities - baseline))))
            label_matches += int(np.sum(probabilities.argmax(axis=1) == baseline_labels))
        summary.append({
            "batch": size, "requests": len(request_ms),
            "batch_p50_ms": round(float(np.percentile(request_ms, 50)), 3),
            "batch_p95_ms": round(float(np.percentile(request_ms, 95)), 3),
            "texts_per_second": round(len(texts) * repeats * 1e9 / elapsed_ns, 1),
            "label_agreement": label_matches / (len(texts) * repeats),
            "max_probability_difference": max_difference,
        })
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tiles", type=int, default=48, help="Number of repetitions of the eight example texts.")
    parser.add_argument("--repeat", type=int, default=5)
    args = parser.parse_args()
    if min(args.tiles, args.repeat) < 1:
        parser.error("tiles and repeat must be positive.")
    # This checked-in artifact came from the course's own training code.
    model = joblib.load(MODEL_PATH)
    texts = list(EXAMPLES) * args.tiles
    with threadpool_limits(limits=1):
        results = compare_batch_sizes(model, texts, args.repeat)
    print(json.dumps({
        "scikit_learn": version("scikit-learn"), "texts_per_pass": len(texts),
        "repeat": args.repeat, "thread_limit": 1, "results": results,
    }, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
