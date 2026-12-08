# 第 70 课：近似最近邻（FAISS Flat、IVF、HNSW）

近似最近邻（ANN）以部分召回率换取更低查询成本。今天先确认环境真实可用，再在受控随机向量上同时比较 Flat、IVF 和 HNSW。这个实验不改 `ai_app`，也不假装它已经有 FAISS 后端。

## 一、理论：精确与近似

`IndexFlatIP` 对全部向量计算内积。向量已 L2 归一化时，内积等价于余弦相似度；它是精确检索，不是 ANN。

IVF 先把空间划分为 `nlist` 个簇，查询时只搜索 `nprobe` 个簇。`nprobe` 越大，通常召回越高、查询越慢。HNSW 构造多层近邻图；`M` 影响图连接度，`efSearch` 影响查询扩展宽度。两种 ANN 都必须相对精确基线测召回，不能只看速度。

## 二、原理：受控实验设计

本机根目录 `.venv` 实测可导入 `faiss 1.16.0`，并包含 `IndexFlatIP`、`IndexIVFFlat`、`IndexHNSWFlat`。实验写入 `TEMP/faiss-day70/`，固定随机种子 20260320、10,000 条 64 维归一化 `float32` 向量、200 条查询、Top-10：

```powershell
.\.venv\Scripts\python.exe TEMP\faiss-day70\benchmark.py
```

Flat 作为精确真值。IVF 使用 `nlist=100,nprobe=10`；HNSW 使用 `M=32,efSearch=32`。所有组使用同一批向量、查询、度量和 Top-K。

## 三、真实场景：受控实验结果

| 索引 | 建索引秒数 | 每查询毫秒 | 相对 Flat 的 Recall@10 |
|---|---:|---:|---:|
| IndexFlatIP | 0.0030 | 0.1172 | 1.0000 |
| IndexIVFFlat（nlist=100, nprobe=10） | 0.0057 | 0.0091 | 0.4495 |
| IndexHNSWFlat（M=32, efSearch=32） | 0.3138 | 0.0271 | 0.8075 |

这一次机器、这一组随机向量上，IVF 查询最快但仅找回约 44.95% 的 Flat Top-10；HNSW 更慢一些，但召回约 80.75%，建图时间也更高。它们不是“谁绝对更好”，而是不同的速度、构建成本和召回折中。

## 四、边界

1. 这是随机向量的单机教学基准，不代表真实语义语料、生产硬件、并发延迟或 `ai_app` 性能。
2. 只测一种 IVF/HNSW 参数，不能推导所有参数的 Pareto 最优点。
3. `ai_app` 依赖和 CLI 目前没有 FAISS；这些结果不能写成“系统已使用 IVF/HNSW”。
4. 变更索引类型或参数后，应以 Flat 或人工标注真值复测 Recall@K，并单独测权限过滤与持久化行为。

## 五、总结

Flat 提供精确参考；IVF 和 HNSW 用不同方式减少查询工作量。真实实验显示速度提升伴随召回下降和不同构建成本。索引选择必须同时报告数据规模、参数、延迟与召回。

## 六、小测

**1.** 为什么不能把 `IndexFlatIP` 的 1.000 Recall@10 解释为“它更先进”？

<details><summary>答案</summary>

它被定义为比较真值，当然会与自身完全一致。它的价值是提供精确基线，不代表在大规模下成本最低。

</details>

**2.** 想提高 IVF 的召回，优先应检查哪个参数？

<details><summary>答案</summary>

可在开发集上提高 `nprobe`，因为它决定一次搜索多少倒排簇；同时必须记录增加的查询成本。

</details>

## 七、作业与答案

1. **作业**：预登记 IVF 的 `nprobe=5,10,20` 开发集实验，写出固定项和停止条件。
2. **作业**：解释为什么 ANN 结果仍需保持源文档 ID 与元数据映射。

<details><summary>参考答案</summary>

固定向量、查询、归一化、nlist、Top-K、硬件和计时方法，以 Flat Top-K 计算 Recall@K；当满足预设延迟预算且召回不再有实际提升时停止。索引只返回向量位置或 ID，系统仍须用稳定 ID 找回正确文本、权限和引用信息。

</details>
