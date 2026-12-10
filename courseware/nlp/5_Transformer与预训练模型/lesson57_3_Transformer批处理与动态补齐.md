---
kind: lesson
outline: [2, 2]
time: 45 分钟
uses: [DataLoader, collate_fn, 动态补齐, attention_mask, 冻结表示, LogisticRegression]
---

# 第 57 课（三）：Transformer 批处理与动态补齐

同一批文本长度不同，不能直接堆成矩阵。本页在 `DataLoader` 的 `collate_fn` 中调用 BGE tokenizer，让每一批只补到本批最长；随后实际跑一个“冻结 BGE 表示 + 轻量分类器”的验证集基线。

开始拟合基线前，先完成第 57 课（二）的开发集重叠检查。用同一份已核对的 CSV 与 manifest，复现历史结果时记录其中发现的跨集冲突。[训练前切分检查](lesson57_2_固定三分切分Manifest.md#在训练前检查开发集重叠)

> 理论参考：[PyTorch `DataLoader` 文档](https://docs.pytorch.org/docs/stable/data.html#torch.utils.data.DataLoader)、[Hugging Face 序列分类指南](https://huggingface.co/docs/transformers/tasks/sequence_classification)。内容为中文改写。

## 一、理论概念：动态补齐节约的是无效位置

全局补齐到 128 会让短评论也带大量 `[PAD]`。动态补齐在每个 batch 内取最长长度，因此张量形状会随 batch 变化。模型仍需要 `attention_mask`，使补齐位置不参与有效注意力。

冻结表示基线的含义是：BGE 权重不更新，只从 `last_hidden_state` 提取特征，再用训练集拟合一个轻量分类器。它是“表示是否有用”的快速基线，不等于端到端微调。

## 二、原理：collate_fn 在哪里发生

```python
import torch
from torch.utils.data import DataLoader
from transformers import AutoTokenizer

# samples 的每项形如 {"text": "配送太慢", "label": 0}
tokenizer = AutoTokenizer.from_pretrained(SNAPSHOT, local_files_only=True)

def collate_fn(rows):
    batch = tokenizer(
        [row["text"] for row in rows],
        padding=True, truncation=True, max_length=64, return_tensors="pt"
    )
    batch["labels"] = torch.tensor([row["label"] for row in rows], dtype=torch.long)
    return batch

first = next(iter(DataLoader(samples, batch_size=4, shuffle=False, collate_fn=collate_fn)))
assert first["input_ids"].shape == first["attention_mask"].shape
assert first["input_ids"].shape[0] == 4
assert int(first["attention_mask"].sum(dim=1).max()) == first["input_ids"].shape[1]
assert torch.all(first["attention_mask"][first["input_ids"].eq(tokenizer.pad_token_id)] == 0)
```

最后一条断言检查所有 `[PAD]` 对应 mask 为 0；它不是完整数据质量检查，但能尽早发现 tokenizer/批处理的基本错配。

## 三、真实运行结果：首 batch 与 Encoder 断言

使用第 57-2 页固定 manifest 的前四条训练样本，本机实测：

```text
input_ids      shape = [4, 39]
token_type_ids shape = [4, 39]
attention_mask shape = [4, 39]
labels         shape = [4]
各样本真实 token 长度 = [9, 31, 39, 16]
BertModel last_hidden_state shape = [4, 39, 512]
```

四条样本没有被补到全局 64，而是补到本批最长的 39。上述四个断言均已实际通过；模型只从本地 BGE 快照以 `local_files_only=True` 加载。

## 四、真实场景：冻结 BGE 的轻量分类器基线

为避免把 BGE 称成分类 checkpoint，本次实验明确分两步：

1. 用冻结的 `BertModel`，取 `last_hidden_state[:, 0, :]` 作为 512 维特征，`max_length=128`。
2. 只用 8,390 条 train 样本拟合 `LogisticRegression(class_weight="balanced")`；在 1,199 条 validation 样本报告结果，未查看 test。

本机 CPU 实际运行 152.91 秒，结果如下：

| 指标 | 验证集真实结果 |
|---|---:|
| Accuracy | 0.8749 |
| Macro F1 | 0.8618 |
| 混淆矩阵（真实 0/1 为行，预测 0/1 为列） | `[[709, 90], [60, 340]]` |

这只是一个冻结表示基线，不是 BGE 官方指标、不是端到端微调结果，也不能推广到其他数据集。下一批若做微调，应在不读取 test 的前提下比较池化方式、长度和训练策略。

## 五、边界

1. 批内动态补齐不等于无限长度支持；`max_length=64/128` 仍会截断长文本，必须记录并分析截断比例。
2. 基线使用 `[CLS]` 位置是可复现实验选择，不是唯一或已证明最优的 BGE 句向量方案。
3. `class_weight="balanced"` 是分类器设置，不能替代检查标签噪声、重复样本和业务阈值。

## 六、总结

`collate_fn` 把变长文本转换为一批对齐张量，`attention_mask` 标出有效位置。固定 manifest、冻结特征和验证集指标让第一个 Transformer 基线可复跑、可比较。

## 七、小测

**1.** 为什么 `input_ids` 的形状为 `[4, 39]` 而不是 `[4, 64]`？

<details><summary>答案</summary>

因为 `padding=True` 默认补齐到当前 batch 最长序列；本批最长长度是 39。`max_length=64` 是截断上限，不会强制补齐到 64。

</details>

**2.** 本页的 0.8618 Macro F1 能否作为最终测试成绩？

<details><summary>答案</summary>

不能。它是用于开发决策的 validation 结果；最终方案固定后才应在保留的 test 集做一次报告。

</details>

## 八、课后练习与参考答案

1. 将 batch size 改为 8，记录首 batch 的张量形状和真实长度；解释形状为何可能变化。
2. 在不查看 test 的条件下，设计一个比较 `max_length=64` 与 `128` 的验证实验。

<details><summary>参考答案</summary>

1. batch 维会变为 8，序列维等于那 8 条中最长编码长度，因样本组成改变而变化。\n2. 固定 manifest、BGE 快照、池化、分类器和随机种子，仅改变 max_length；分别在同一 validation 集报告 Macro F1、耗时和截断统计，再选择方案。

</details>
