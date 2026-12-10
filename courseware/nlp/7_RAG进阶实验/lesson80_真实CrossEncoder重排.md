---
kind: lesson
outline: [2, 2]
time: 60 分钟
uses: [Cross-Encoder, 候选池, 重排序, MRR, 延迟]
---

# 第 80 课：真实 Cross-Encoder 重排

第 69 课已经比较过规则与语义打分的思路。今天让一个真实模型给问题和候选打分，观察同一批证据能否排得更靠前。

## 一、概念

Cross-Encoder 联合读入问题和一个候选文本。例如“付款超时后能否重试”会分别与“付款状态”和“草稿重试”拼成两组输入，模型为每对输出一个相关性分数。用分数改变候选顺序，平分时沿用原顺序。原始分数在课堂里只用于排序。

三个对照组共用第 79 课的授权候选池。固定每题最多 8 个候选和最终 K=2，分别使用词法原序、`RuleReranker` 与真实模型。先看候选池能否覆盖标注，再看哪些排序改变了 Top-2。若正确证据没进候选池，需要回到检索环节。

### 从三个候选走到三个分数

同一问题有三个候选，就构造三对 `(query, passage)`，问题重复三次。批量输入可看成 `(3, 批内最长配对长度)`，不足部分补齐。Cross-Encoder 允许问题与候选 token 在同一次编码里交互，最后每对返回一个分数。脚本启用截断，过长候选即使进了模型，也有可能丢掉尾部关键信息。

假设原序 `[A,B,C]`，唯一正确证据是 `C`，分数为 `[0.2,-0.3,1.4]`。重排为 `[C,A,B]`，单题候选池 Recall 仍为 1，倒数排名从 `1/3` 变为 1，Hit@2 从 0 变为 1。池里若只有 `A,B`，不存在任何重排能把 `C` 取回来。

```python
ids = ["A", "B", "C"]
for scores in ([0.2, -0.3, 1.4], [0.2, 0.2, 0.1]):
    order = sorted(range(len(scores)), key=lambda index: -scores[index])
    print([ids[index] for index in order])
```

```text
['C', 'A', 'B']
['A', 'B', 'C']
```

第二组分数展示同分时保留原排名。模型原始分数用于组内排序，也需要核对它给每个配对恰好返回一个有限值。

## 二、演示

选用 TinyBERT L2 做 CPU 英文实测。从仓库根目录首次下载固定版本。命令只取配置、分词与 safetensors 权重，数据仍使用本地合成英文样例。重复实验可直接读本地目录。

```powershell
$env:PYTHONUTF8 = '1'
$env:PYTHONPATH = (Resolve-Path ai_app/src).Path
$reranker = '.venv/nlp-course-models/tinybert-reranker'
.\.venv\Scripts\hf.exe download cross-encoder/ms-marco-TinyBERT-L2-v2 `
  config.json model.safetensors special_tokens_map.json tokenizer.json tokenizer_config.json vocab.txt `
  --revision 81d1926f67cb8eee2c2be17ca9f793c7c3bd20cc --local-dir $reranker
.\.venv\Scripts\python.exe -m nlp.course80.course_80 --model-dir $reranker --top-k 2 --output TEMP/rag-followup/reranker.json
```

[实验脚本](../../../nlp/course80/course_80.py)把每对输入限制在 256 token，批大小为 8。各组预热后重复 3 遍，每组计时 18 次。计时范围从候选已就绪开始，到新顺序排出为止。报告记录依赖版本和权重 SHA-256。省略 `--model-dir` 可单独复跑两个本地基线。

| 本次 CPU 实验 | Recall@2 | MRR@2 | 完整证据覆盖 | 单题排序中位耗时 |
|---|---:|---:|---:|---:|
| 词法原序 | 1.00 | 1.00 | 5/5 | 约 0.0002 ms |
| 规则重排 | 1.00 | 1.00 | 5/5 | 约 0.18 ms |
| TinyBERT L2 | 1.00 | 1.00 | 5/5 | 约 9.32 ms |

`support` 的两条正确证据交换了位置，`access` 的第 2 条换成了客服时段，正确的第 1 条仍在。这次模型确实改变了顺序，五道题上的指标打平。用同义改写、否定表达和同词干扰题扩充开发集后，再判断额外耗时是否换来质量收益。中文选做可以换成支持中文的 `BAAI/bge-reranker-base` 和独立中文样例，单独报告。

### 刻意把初检索候选上限压到 1

```powershell
.\.venv\Scripts\python.exe -m nlp.course80.course_80 --model-dir $reranker --candidate-limit 1 --top-k 1 --output TEMP/rag-followup/reranker-c1.json
```

每题只剩一个候选，三种方法排序自然一样。两道多证据题最多各有一块，完整覆盖为 3/5。缩小候选池的实验展示的是召回上限。要比较是否值得换排序器，应让三组共用同样的候选上限和输出 K。

### 查日志时按这个顺序

1. 看 `candidate_metrics`，明确当前候选池覆盖的上限。
2. 看各组 `top_sources`，记录正确证据和错误候选是否换位，以及有限上下文会怎样变化。
3. 看 `median_rank_ms` 时记录候选数量、批大小、设备和预热。排序是请求的一部分，另外测量检索和生成的费用才能做端到端选择。

## 三、今天的作业

1. 用同一个候选池跑完三组，提交每题 Top-2 来源、指标和计时范围。记录本机模型版本与 CPU 线程数。
2. 增加 3 道英文开发题，覆盖同义表达、否定和相似但无关的长段落。先独立标注，再跑实验。找一条成功换位的样例和一条重排仍无法修复的失误。若没有命中这些现象，记录实际观察和下一次准备怎样扩充样例。
3. 验证重排前后的候选 ID 集合一致，并检查未授权块未进入模型输入。中文选做时保持候选池和对照配置一致。
4. 做候选上限 1 的对照。交一张表同时写候选覆盖、Top-K 覆盖和耗时。用一条样例解释真实排序改变的名次，以及是否影响证据进入模型。

## 四、小测

**重排后 Recall@2 没涨，但 `support` 的两条正确证据换了顺序。这两件事冲突吗？**

<details>
<summary>答案</summary>

没有冲突。Recall 只关心 Top-2 里覆盖了哪些标注块。在 Top-2 内对换位置，集合没有变。MRR 也可能维持不变，因为第一名仍是相关块。

</details>

**增加候选为什么会显著影响真实重排耗时？**

<details>
<summary>答案</summary>

每增加一条候选就多一对文本需要编码。实际耗时还受批数、配对长度和批内最大长度影响。

</details>

[TinyBERT L2 模型卡](https://huggingface.co/cross-encoder/ms-marco-TinyBERT-L2-v2) · [CrossEncoder 接口](https://www.sbert.net/docs/package_reference/cross_encoder/model.html) · [BGE 中文重排模型卡](https://huggingface.co/BAAI/bge-reranker-base)

<!-- 讲评：交作业后追加 -->
