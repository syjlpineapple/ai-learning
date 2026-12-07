---
kind: lesson
outline: [2, 2]
time: 45 分钟
uses: [数据审计, 标签定义, 缺失值, 重复样本, 数据泄漏]
---

# 第 57 课（一）：数据审计与标签边界

在训练 Transformer 前，先确认 CSV 实际有什么，而不是假定“10k”就正好 10,000 条、`1` 的含义就永远正确。本页只读审计 `nlp/data/waimai_10k.csv`，不改动原始数据。

> 理论参考：[scikit-learn 的数据切分文档](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.train_test_split.html) 与 [Hugging Face 文本分类任务指南](https://huggingface.co/docs/transformers/tasks/sequence_classification)。内容为中文改写。

## 一、理论概念：标签是业务约定，不是数字本身

`label=0`、`label=1` 只是编码。只有通过数据说明、抽样核对和后续任务定义，才能写出“0=差评、1=好评”的业务语义。模型学习的是训练数据中的编码规律；若标签反转、混入未知类或边界样本含义不清，指标会失去解释力。

数据审计至少检查字段、行数、标签计数、缺失、空文本、重复文本和长度分布。这些量不能直接证明数据“好”，但能决定清洗、切分和评测是否可信。

## 二、原理：审计先于清洗

```python
from pathlib import Path
import hashlib
import pandas as pd

csv = Path("nlp/data/waimai_10k.csv")
df = pd.read_csv(csv, encoding="utf-8")
print(len(df), df.columns.tolist())
print(df["label"].value_counts(dropna=False))
print(df.isna().sum())
print("blank", df["review"].fillna("").astype(str).str.strip().eq("").sum())
print("duplicate", df["review"].duplicated().sum())
print(df["review"].fillna("").astype(str).str.len().describe())
print(hashlib.sha256(csv.read_bytes()).hexdigest())
```

先记录原始情况，再决定是否去重、剔除或标记。不能在审计前默默删行，否则后续无法解释样本数为什么变化。

## 三、真实运行结果：本机数据事实

本机实测结果如下：

| 项目 | 结果 |
|---|---:|
| 行数 | 11,987 |
| 字段 | `label`, `review` |
| 标签计数 | `0: 7,987`；`1: 4,000` |
| `label`/`review` 缺失 | 0 / 0 |
| 空白评论 | 0 |
| 重复评论 | 7 |
| 评论长度均值 / 最大值 | 25.05 / 463 |
| 原始 CSV SHA-256 | `b8b5c11c00b51578d35937fca56e03a126b45381f1ea4b22893237cb377a26fe` |

类别不平衡约为 2:1；因此第 57-3 页除了 Accuracy，还报告 Macro F1。7 条重复评论暂不删除，也不改变原始 CSV；它们是后续检查跨切分泄漏风险的待审计对象。

## 四、真实场景：差评预警的标签边界

“好吃但配送很慢”可能同时包含正负体验。若业务目标是拦截配送问题，它不一定应沿用整条评论的情感标签。需要明确：标签描述的是总体情感、配送问题，还是是否需要人工介入。边界不清时，应抽样复核并记录规则，而不是期待模型自动解决歧义。

## 五、边界

1. `waimai_10k.csv` 文件名不是样本数量承诺，真实行数以运行审计为准。
2. 重复评论可能是真实重复下单、爬取重复或模板文本；仅凭计数不能断言根因。
3. 数据审计没有证明标签完全正确。它只暴露可量化风险，仍需人工抽样。

## 六、总结

先固定数据文件哈希和原始统计，再谈切分和模型。标签编码、业务含义、重复文本与长度分布必须写清楚，才能解释后续验证分数。

## 七、小测

**1.** 为什么不能看到 `label=1` 就直接断言它代表“好评”？

<details><summary>答案</summary>

数字本身没有业务语义。必须依据数据说明或抽样核对确认编码，否则可能将训练和评估解释反了。

</details>

## 八、课后练习与参考答案

1. 抽样各 5 条 `label=0` 与 `label=1` 评论，写下你用来核对标签语义的观察规则。
2. 写出重复评论跨训练/验证集可能造成的一个风险。

<details><summary>参考答案</summary>

1. 例如记录是否表达满意、投诉、退款/配送问题，并标注模糊样本，不以单个关键词断言。\n2. 近乎相同文本若落在两边，验证集可能变成“记住已见文本”，使分数高估泛化能力。

</details>
