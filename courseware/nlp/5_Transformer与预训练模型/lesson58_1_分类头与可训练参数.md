---
kind: lesson
outline: [2, 2]
time: 45 分钟
uses: [分类头, logits, CrossEntropyLoss, requires_grad, optimizer step, local_files_only]
---

# 第 58 课（一）：分类头与可训练参数

第 57 课得到的是冻结 BGE 表示加轻量分类器的基线。本页开始端到端微调：仍从本地 BGE 快照加载，但在 Encoder 顶部接二分类头，让 loss 的梯度同时更新分类头和 Encoder。

> 理论参考：[Hugging Face 文本分类指南](https://huggingface.co/docs/transformers/tasks/sequence_classification)、[PyTorch `CrossEntropyLoss` 文档](https://docs.pytorch.org/docs/stable/generated/torch.nn.CrossEntropyLoss.html)。本页内容为中文改写，实验只加载本地文件。

## 一、理论：预训练 Encoder 如何变成分类器

BGE 的 `last_hidden_state` 是每个 token 的上下文化向量。二分类模型通常取第一个位置的向量 $h_{[CLS]}$，接一个线性分类头：

$$
\text{logits} = W h_{[CLS]} + b
$$

这里的 `logits` 有两个数，不是概率。`CrossEntropyLoss` 会在内部完成 softmax 和负对数似然：对真实类别 $y$，损失是 $-\log(\operatorname{softmax}(\text{logits})_y)$。因此训练代码应把原始 logits 交给 loss，而不是先手动做 softmax。

从只训练头到端到端微调的差别，在于哪些参数参加优化器：

| 策略 | Encoder 参数 | 分类头参数 | 适用情况 |
|---|---|---|---|
| 冻结表示基线 | 不更新 | 由外部轻量分类器拟合 | 快速验证表示是否可用 |
| 只训分类头 | `requires_grad=False` | 更新 | 显存/时间有限的过渡方案 |
| 端到端微调 | 更新 | 更新 | 让表示适应当前任务，但成本和过拟合风险更高 |

本课的 CPU 硬门槛采用最后一种策略。预训练 BGE 快照原本没有这个数据集的分类头，因此加载二分类模型时提示 `classifier.weight` 和 `classifier.bias` 新初始化是正常现象，不能误解为加载失败。

## 二、原理：本地加载、批处理与优化器更新

下面的最小代码只从本地 snapshot 读取模型和 tokenizer。`labels` 为 `torch.long` 的类别编号，模型收到它后返回 CrossEntropy loss。

```python
import torch
from torch.optim import AdamW
from transformers import AutoModelForSequenceClassification, AutoTokenizer

snapshot = r"C:\\Users\\hubo\\.cache\\huggingface\\hub\\models--BAAI--bge-small-zh-v1.5\\snapshots\\7999e1d3359715c523056ef9478215996d62a620"
tokenizer = AutoTokenizer.from_pretrained(snapshot, local_files_only=True)
model = AutoModelForSequenceClassification.from_pretrained(
    snapshot,
    num_labels=2,
    local_files_only=True,
    ignore_mismatched_sizes=True,  # 预训练权重里没有任务专用分类头
)
optimizer = AdamW(model.parameters(), lr=2e-5)

batch = tokenizer(["配送很慢", "味道不错"], padding=True, truncation=True,
                  max_length=64, return_tensors="pt")
batch["labels"] = torch.tensor([0, 1], dtype=torch.long)

model.train()
before = model.classifier.weight.detach().clone()
optimizer.zero_grad(set_to_none=True)
output = model(**batch)
output.loss.backward()
optimizer.step()
assert (model.classifier.weight.detach() - before).abs().max().item() > 0
```

最后的断言比“程序没有报错”更强：它证明这一个 batch 已经完成前向、有限的 loss、反向传播和优化器更新，而且分类头确实发生了数值变化。

## 三、真实运行结果：CPU 硬门槛通过

2026-12-07 本机只读取固定 manifest 的 train/validation 成员，使用本地 BGE 快照和 `local_files_only=True` 实测。固定配置为：seed `20261207`、CPU、`max_length=64`、batch size `4`、学习率 `2e-5`。

```text
单 batch input_ids shape = [4, 54]
单 batch CrossEntropy loss = 0.7428613901138306
分类头 weight 的最大绝对变化 = 2.0012259483337402e-05
断言：变化量 > 0，通过
```

这只证明梯度链路和优化步骤可用。它不证明模型已经学好，也不构成测试集成绩。

## 四、实际场景：差评分流为什么需要任务专用头

外卖评论的通用语义相近，不一定等于业务标签相同。例如“菜很好，但骑手迟到”既有正面词又可能需要配送问题分流。分类头把本任务的标签边界映射到 logits；端到端微调再让 Encoder 对这些边界调整表示。若业务目标改成“是否需要人工介入”，必须重新定义标签和评估，而不能直接沿用情感分类头。

## 五、边界

1. `num_labels=2` 只是输出类别数，不说明 `0`、`1` 的业务含义。标签语义仍应以第 57 课的数据审计和原始数据说明为准。
2. 分类头参数变化不保证梯度方向正确或模型泛化。还需在未参与更新的 validation 集评估。
3. `ignore_mismatched_sizes=True` 只适合任务头尺寸与预训练权重不同的预期情况。若 Encoder 主体出现大量缺失键，必须停止检查快照、配置和架构契约。
4. batch 的动态补齐长度为 54，不表示所有评论长度都不超过 54；`max_length=64` 仍会截断更长文本。

## 六、总结

文本分类的核心连接是“Encoder 表示 → 分类头 logits → CrossEntropy → 反向传播”。一次可验证的训练步骤应至少确认 loss 有限、反向传播成功、优化器运行且分类头参数实际变化。

## 七、小测

**1.** 为什么不能把 `softmax(logits)` 再传给 `CrossEntropyLoss`？

<details><summary>答案</summary>

`CrossEntropyLoss` 期望原始 logits，内部已包含数值稳定的 softmax 与对数计算。先手动 softmax 会改变它期望的输入，并可能降低数值稳定性。

</details>

**2.** `classifier.weight` 发生变化，能否证明验证集会提升？

<details><summary>答案</summary>

不能。它只能证明优化器更新到了分类头。是否泛化必须由独立 validation 集指标判断。

</details>

## 八、课后练习与参考答案

1. 将 Encoder 参数的 `requires_grad` 全部设为 `False`，只把分类头传给 `AdamW`；比较可训练参数数量。
2. 故意把 `labels` 改成浮点张量，观察错误并解释 CrossEntropy 对类别标签类型的要求。

<details><summary>参考答案</summary>

1. 遍历 `model.named_parameters()`，冻结名称不含 `classifier` 的参数；优化器只接收 `model.classifier.parameters()`。可训练参数会大幅减少，但这不再是端到端微调。
2. 单标签多分类的目标是离散类别索引，应为 `torch.long`。浮点标签会与该损失的目标格式不匹配。

</details>
