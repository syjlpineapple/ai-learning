---
kind: lesson
outline: [2, 2]
time: 45 分钟
uses: [文本分类, CLS, 分类头, logits, CrossEntropyLoss, 微调]
---

# 第 54 课（三）：从 BERT 表示到文本分类

前两页得到两件事：BERT 型 Encoder 输出的是上下文化表示，预训练提供的是可迁移的初始参数。现在把它接到最具体的任务上：给一条评论输出“正面”或“负面”的分类结果。

## 一、理论概念：Encoder 不等于分类器

`BertModel` 的职责是把 token 序列编码成表示。它本身不会知道你的业务标签叫“好评”“差评”还是“退款咨询”。

文本分类还需要一个**分类头（classification head）**。最小的二分类头可以把 `[CLS]` 位置的最后一层表示 `h_cls` 映射为两个 logits：

```text
h_cls = last_hidden_state[:, 0, :]       形状：(batch, hidden_size)
logits = Linear(h_cls)                   形状：(batch, num_labels)
```

`logits` 是每个类别的未归一化分数。训练时把它交给 `CrossEntropyLoss` 和整数标签比较；推理时再用 `argmax` 选择分数最大的类别。以二分类为例，`num_labels=2` 时，标签映射必须在训练、验证和部署阶段保持一致，例如 `0=负面，1=正面`。

## 二、原理：微调同时调整 Encoder 和分类头

一次常见的训练步骤如下：

```text
评论文本
  → 原模型 tokenizer
  → input_ids + attention_mask
  → BERT 型 Encoder
  → [CLS] 表示
  → Linear 分类头
  → logits 与真实标签计算损失
  → 反向传播更新分类头和 Encoder 参数
```

与“冻结 Encoder，只训练一个新线性层”相比，**微调**通常允许预训练 Encoder 也根据任务数据更新。是否全部更新、学习率设多大、训练几轮，需要用验证集选择，不能只看训练集准确率。

`pooler_output` 与 `last_hidden_state[:, 0, :]` 的形状都可能是 `(batch, hidden_size)`，但它们不是可随意互换的通用约定。原始 BERT 的 pooler 经过额外线性层与激活，并与原始预训练设计有关。实现时应固定一种方案并记录下来；本页为清楚展示数据流，明确使用 `last_hidden_state[:, 0, :]`。

## 三、实际场景：把本机 BGE Encoder 接上一个分类头

下列代码只演示**张量如何连通**。它从本地 BGE 快照加载 `BertModel`，新增的 `Linear` 分类头仍是随机初始化，所以打印出的 logits 不能当作“真实情感预测”。

```python
import torch
from torch import nn
from transformers import AutoTokenizer, BertModel

path = r"C:\Users\hubo\.cache\huggingface\hub\models--BAAI--bge-small-zh-v1.5\snapshots\7999e1d3359715c523056ef9478215996d62a620"

class TextClassifier(nn.Module):
    def __init__(self, encoder: BertModel, num_labels: int = 2):
        super().__init__()
        self.encoder = encoder
        self.classifier = nn.Linear(encoder.config.hidden_size, num_labels)

    def forward(self, input_ids: torch.Tensor, attention_mask: torch.Tensor) -> torch.Tensor:
        outputs = self.encoder(input_ids=input_ids, attention_mask=attention_mask)
        cls_state = outputs.last_hidden_state[:, 0, :]
        return self.classifier(cls_state)


tokenizer = AutoTokenizer.from_pretrained(path, local_files_only=True)
encoder = BertModel.from_pretrained(path, local_files_only=True)
model = TextClassifier(encoder)
model.eval()

batch = tokenizer(["手机续航很差", "这家店服务很好，会再来"], padding=True, return_tensors="pt")
with torch.no_grad():
    logits = model(
        input_ids=batch["input_ids"],
        attention_mask=batch["attention_mask"],
    )

print("input_ids:", tuple(batch["input_ids"].shape))
print("logits:", tuple(logits.shape))
```

运行时可得到：

```text
input_ids: (2, 13)
logits: (2, 2)
```

第一维 `2` 是两条评论，第二维 `2` 是两个待学习的类别分数。只有准备好标签、定义损失函数并完成训练与验证后，才可以把分数映射为可靠的“负面 / 正面”结论。

一个完整的小项目至少应保留：训练集、验证集和测试集（或严格的交叉验证方案）。对同一用户、同一订单或几乎重复的评论要避免跨集合泄漏，否则指标会虚高。

## 四、边界：不要把“能前向传播”误作“分类已完成”

- 本页的 BGE 加 `Linear` 只是接口演示。BGE 案例**不等同于原始 BERT 情感分类器**；随机分类头没有情感判断能力。
- `eval()` 和 `torch.no_grad()` 适用于推理观察，它们不会训练分类头。训练阶段需要 `model.train()`、标签、损失函数和优化器。
- 不要把 `[CLS]`、`pooler_output`、平均池化的结果混在同一次训练与推理中。选定一种表示后，训练和部署必须一致。
- 分类标签、tokenizer、最大长度、预处理规则和权重都是模型交付物。只保存 `Linear` 权重而丢失这些约定，预测很容易错位。

## 五、总结

1. `BertModel` 输出表示，分类头把表示映射为业务类别分数。
2. 二分类的 logits 形状为 `(batch, 2)`，训练时应与一致的整数标签做交叉熵计算。
3. 微调把预训练知识适配到带标签任务，但必须用独立验证和测试防止过拟合与数据泄漏。
4. BGE 的本地前向传播只能说明编码接口可用，不能替代 BERT 情感分类器的训练和评估。

## 六、小测

**1.** `last_hidden_state[:, 0, :]` 在批量分类中表示什么？

**2.** 分类头刚创建、没有训练时，能否把 logits 最大的类别当作可靠情感结论？

**3.** 为什么训练和部署都必须使用同一个标签映射？

<details><summary>答案</summary>

1. 它取出每条样本 `[CLS]` 位置的最后一层表示，形状是 `(batch, hidden_size)`。
2. 不能。新分类头的参数是随机初始值，没有从标签数据学习过类别边界。
3. logits 的第 0、1 列只表示位置。若训练时 `0=负面`、部署时却解释为 `0=正面`，预测语义会完全颠倒。

</details>

## 七、作业

1. 为两类评论各写三条样本，并建立明确标签表：`0` 和 `1` 分别代表什么。检查是否有模棱两可或与任务无关的样本。
2. 在本页代码中打印 `encoder.config.hidden_size`，解释它为什么决定 `nn.Linear` 的输入维度。
3. 写出训练版本还需要补上的四项内容：标签张量、损失函数、优化器、验证指标。说明为什么本页的 `eval()` 与 `torch.no_grad()` 不能直接用于训练。

## 参考资料

- [Google Research：BERT 原始仓库中的下游微调示例](https://github.com/google-research/bert)
- [Hugging Face：`BertModel` 的输入与输出说明](https://huggingface.co/docs/transformers/model_doc/bert)

以上外部理论内容已为遵守许可限制而改写。
