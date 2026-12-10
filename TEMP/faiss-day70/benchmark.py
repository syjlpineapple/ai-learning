"""Day 70 受控 ANN 教学实验：只用随机、归一化的 float32 向量。"""
from __future__ import annotations

import json
import time
from pathlib import Path

import faiss
import numpy as np

rng = np.random.default_rng(20260320)
dimension = 64
vector_count = 10_000
query_count = 200
top_k = 10
vectors = rng.normal(size=(vector_count, dimension)).astype("float32")
queries = rng.normal(size=(query_count, dimension)).astype("float32")
faiss.normalize_L2(vectors)
faiss.normalize_L2(queries)


def measure(name: str, index: faiss.Index) -> tuple[dict[str, float | str], np.ndarray]:
    started = time.perf_counter()
    index.add(vectors)
    build_seconds = time.perf_counter() - started
    started = time.perf_counter()
    _, indices = index.search(queries, top_k)
    query_ms_per_query = (time.perf_counter() - started) * 1000 / query_count
    return {
        "index": name,
        "build_seconds": round(build_seconds, 4),
        "query_ms_per_query": round(query_ms_per_query, 4),
    }, indices

flat_result, flat_indices = measure("IndexFlatIP", faiss.IndexFlatIP(dimension))
ivf = faiss.IndexIVFFlat(faiss.IndexFlatIP(dimension), dimension, 100, faiss.METRIC_INNER_PRODUCT)
ivf.train(vectors)
ivf.nprobe = 10
ivf_result, ivf_indices = measure("IndexIVFFlat(nlist=100,nprobe=10)", ivf)
hnsw = faiss.IndexHNSWFlat(dimension, 32, faiss.METRIC_INNER_PRODUCT)
hnsw.hnsw.efSearch = 32
hnsw_result, hnsw_indices = measure("IndexHNSWFlat(M=32,efSearch=32)", hnsw)

for result, indices in ((flat_result, flat_indices), (ivf_result, ivf_indices), (hnsw_result, hnsw_indices)):
    result["recall_at_10_vs_flat"] = round(float(np.mean([len(set(found) & set(exact)) / top_k for found, exact in zip(indices, flat_indices, strict=True)])), 4)

report = {
    "environment": {"faiss_version": faiss.__version__, "seed": 20260320, "dimension": dimension, "vector_count": vector_count, "query_count": query_count, "top_k": top_k},
    "results": [flat_result, ivf_result, hnsw_result],
    "scope": "随机归一化向量上的单机教学基准，不代表 ai_app、真实语义语料或生产延迟。",
}
Path(__file__).with_name("benchmark.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(report, ensure_ascii=False, indent=2))
