---
kind: lesson
outline: [2, 2]
time: 60 分钟
uses: [Top-K, Recall@K, MRR, 完整证据覆盖, 上下文预算]
---

# 第 79 课：Top-K 与上下文预算

第 67 课固定了 K 来比较切块。今天固定同一份排序，只改变进入上下文的块数，观察证据够不够，以及预留的空间够不够。

做完这课，你应该能指出一道题的证据是没被召回、没排进 Top-K，还是被预算裁掉，并据此选下一次实验要改的变量。

## 一、概念

一次查询有两个数量。`candidate_limit` 限制初检索的候选数，`top_k` 限制从排序中选出的块数。上下文预算还可能让实际送入的块数低于 `top_k`。例如正确证据在第 1 和第 3 位时，K=1 已有一次命中，召回率却只有 1/2。

| 指标 | 这一课怎么算 |
|---|---|
| Hit@K | 可回答问题中，至少找回一个标注块的比例 |
| Recall@K | 每题找回的标注块数除以该题应找回的块数，再对可回答问题取平均 |
| MRR@K | 每题第一个命中的排名取倒数，再取平均，K 内未命中则记 0 |
| 完整证据覆盖 | 全部标注块都出现的可回答问题数 |

### 跟着一道题算一遍

问题是“导出链接多久失效，审计记录留多久”。人工标注需要 `{expiry, retention}`，排序是假设的 `[payment, retention, expiry]`。

| K | 实际截取 | Hit | Recall | 倒数排名 | 完整覆盖 |
|---:|---|---:|---:|---:|---|
| 1 | payment | 0 | 0/2 | 0 | 否 |
| 2 | payment、retention | 1 | 1/2 | 1/2 | 否 |
| 3 | payment、retention、expiry | 1 | 2/2 | 1/2 | 是 |

K 从 2 到 3，第一条正确证据的名次没有变，因此 MRR 这一题的贡献没变，但多证据覆盖有变化。Macro Recall 是每题 Recall 等权平均。比如两题的成绩分别是 `1/1` 和 `1/2`，Macro Recall 为 `0.75`，合并所有块计算则是 `2/3`。

```python
gold = {"expiry", "retention"}
ranking = ["payment", "retention", "expiry"]
for k in (1, 2, 3):
    prefix = ranking[:k]
    matched = gold.intersection(prefix)
    first = next((i for i, block in enumerate(prefix, start=1) if block in gold), None)
    print(k, int(bool(matched)), f"{len(matched) / len(gold):.2f}",
          f"{1 / first if first else 0:.2f}", gold <= set(prefix))
```

```text
1 0 0.00 0.00 False
2 1 0.50 0.50 False
3 1 1.00 0.50 True
```

## 二、演示

[合成开发集](../../../nlp/course79/development.json)有 5 道可回答题和 1 道资料不足题。语料用英文，供下一课的小型英文重排模型复用。每份资料对应一个块。实验沿用 `ai_app` 的词法索引与检索指标，先过滤权限，再检索并缓存候选顺序。其中一份仅供员工看的合成资料留作权限检查。资料不足题保留在日志里，单独观察拒答，从检索指标的分母中排除。

从仓库根目录运行。以下各课沿用同一个环境，缺少项目依赖时可先在根目录执行 `uv sync --all-packages`。

```powershell
$env:PYTHONUTF8 = '1'
$env:PYTHONPATH = (Resolve-Path ai_app/src).Path
.\.venv\Scripts\python.exe -m nlp.course79.course_79 --top-k 1 2 4 --budget 240 --output TEMP/rag-followup/top-k.json
```

[实验脚本](../../../nlp/course79/course_79.py)按排序保留连续的完整块，遇到放不下的块就停止。预算计算正文字符，供课堂比较。真实模型的输入预算还要计入分词、问题、引用和模板，第 81 课会记录实际 token 数。

| K | Hit@K | Recall@K | 完整覆盖（预算前 → 后） | 预算后每题平均正文字符 |
|---:|---:|---:|---:|---:|
| 1 | 1.00 | 0.80 | 3/5 → 3/5 | 105.4 |
| 2 | 1.00 | 1.00 | 5/5 → 5/5 | 215.0 |
| 4 | 1.00 | 1.00 | 5/5 → 5/5 | 215.0 |

这次 K=1 已经让五题都有命中，客服时段和导出保留期两道题仍各缺一块。K=4 和 K=2 的实际入模资料相同，因为 240 字符预算最多容纳前两块。固定 K=2、单独把预算降到 180 后，排序里的完整覆盖仍是 5/5，截断后的完整覆盖降为 3/5。

### 顺着报告找客服题丢块的位置

`support-hours` 和 `support-response` 都在词法候选池里，两块合计超过 180 字符。K=1 时只取了第一个，预算仍有空间。K=2 且预算 180 时，两块虽然都排进前两名，前缀规则仍只能发送第一块。

```powershell
.\.venv\Scripts\python.exe -m nlp.course79.course_79 --top-k 2 --budget 180 --output TEMP/rag-followup/top-k-180.json
$report = Get-Content -Raw -Encoding UTF8 TEMP/rag-followup/top-k-180.json | ConvertFrom-Json
$report.candidate_sources.support
$report.runs[0].context_sources.support
```

先查 `candidate_sources[题目]`，再取前 K 项，最后查 `context_sources[题目]`。当前规则一遇到放不下的块就停止。改成跳过长块继续装时，要重新检查重要证据优先级和干扰文本。

保持权限范围相同时再比较 K。`staff-only` 应在召回时就排除。把没有金标的资料不足题分开评估拒答，否则会遇到没有意义的 `0/0` 召回率。

## 三、今天的作业

1. 重跑两组对照。第一组固定 240 字符，比较 K=1、2、4。第二组固定 K=2，比较 180 与 240 字符。
2. 对 `support` 和 `export` 画三列，记录候选、Top-K 和实际入模来源。指出每条证据在哪一层丢失。
3. 写断言检查 `staff-only` 未进入候选列表。记录设置下能完整覆盖的题数，提交参数和 JSON 报告。
4. 提交一张三层错误表，用 `support` 或 `export` 分别展示一次 Top-K 丢失和一次预算丢失。两个预算实验的其他参数填写在同一行，便于审阅。

## 四、小测

**Hit@1 为 1.00，为什么仍然有两题证据不完整？**

<details>
<summary>答案</summary>

Hit 只检查有无命中。两道题各需要两块，第一名只能命中其中一块，召回率为 1/2。

</details>

**两条必要证据都不在候选池，把 K 从 2 调到 4 能补回吗？**

<details>
<summary>答案</summary>

K 只从现有候选里取更多块。先查权限、初检索上限、分块或召回方式。

</details>

<!-- 讲评：交作业后追加 -->
