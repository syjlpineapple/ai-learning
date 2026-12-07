---
kind: lesson
outline: [2, 2]
time: 40 分钟
uses: [Tokenizer, token, 词表, input_ids, Embedding, PAD, UNK]
---

# 第 53 课（一）：为什么不能只按字切

[《文本变张量》](../4_深度学习与PyTorch/lesson46_2_文本变张量.md)已经把一条中文评论按字拆开，加入 `[PAD]`、`[UNK]`，再做截断和补齐。这是一条很好的**自建中文基线**：规则简单，能清楚看到文本怎样变成 `input_ids`。

这一页不再逐行讲 `Counter` 或 `encode`。现在要补上一个边界：按字切不是所有模型都能直接用的通用方案。

## 1. Tokenizer 做的事

**Tokenizer（分词器）**把文本切成 token，再按自己的词表把 token 换成 ID。token 可以是一个字、一个词，也可以是一段子词。

```text
文本 → token 序列 → input_ids → Embedding 表查向量 → Transformer
```

第 46-2 的自建方案中，token 恰好是单个汉字。它保留了三个仍然重要的处理：

- `[UNK]`：词表没有的单位；
- `[PAD]`：为了把不同长度的序列叠成矩阵而补的空位；
- 截断和补齐：先限制最大长度，再让一批样本长度相同。

这些概念没有过时。变化的是：**token 的切分规则、特殊 token 和 ID 都由模型的 tokenizer 决定。**

## 2. 自建词表只能配自建 Embedding

下面的代码复现一个极小的按字基线。`新品`不在词表中，所以两个字都成为 `[UNK]`。这些 ID 只能拿去查询同一段代码创建的 `Embedding`。

```python
import torch
import torch.nn as nn

vocab = {"[PAD]": 0, "[UNK]": 1, "好": 2, "吃": 3}
text = "好吃新品"
input_ids = torch.tensor([[vocab.get(ch, vocab["[UNK]"]) for ch in text]])
embedding = nn.Embedding(num_embeddings=len(vocab), embedding_dim=4)

print("按字:", list(text))
print("自建 input_ids:", input_ids.tolist())
print("自建词表大小:", len(vocab))
print("查表后的形状:", tuple(embedding(input_ids).shape))
```

运行结果：

```text
按字: ['好', '吃', '新', '品']
自建 input_ids: [[2, 3, 1, 1]]
自建词表大小: 4
查表后的形状: (1, 4, 4)
```

`2` 在这里表示“好”，`3` 表示“吃”。这两个数字没有天然语义，只是这张 `vocab` 和这张 `Embedding` 表共同约定的行号。

## 3. 为什么不能直接喂给预训练模型

预训练模型训练时已经固定了两件配套物品：

1. tokenizer 的词表和切分规则；
2. 模型的 Embedding 表，其中第 `i` 行就是训练时 ID `i` 对应 token 的向量。

因此，预训练模型的 ID **必须**来自它训练时的词表。即使自建 ID 都落在某个模型允许的数字范围内，也不能直接送进去：数字能查到一行，不代表那一行仍是你以为的字或词。

例如，本机 BGE tokenizer 中 `[UNK]` 的 ID 是 100，而第 46-2 的自建基线把 `[UNK]` 放在 1。两张词表的约定不同。把 `[[2, 3, 1, 1]]` 直接交给 BGE 的 Embedding，本质上是在让 BGE 按它自己的第 2、3、1、1 行解释，语义已经错位。

| 使用场景 | 应配套使用的 tokenizer 与 ID |
|---|---|
| 自己从头训练小分类器 | 自建词表 + 自建 `nn.Embedding` |
| 加载预训练 BERT、BGE 等模型 | 该模型发布的 tokenizer + 它产生的 ID |

## 4. 按字切的优点和缺口

按字切对中文很直观，词表也容易控制。但它把“手机”“续航”“好吃”一律拆成独立字，无法在切分阶段表达某些常见片段；遇到英文、数字、罕见字时，策略也较粗。

词级切分可以保留完整词，却会遇到词表膨胀和未登录词。子词切分在两者之间取折中：常见片段可以合并，少见的新词仍能拆成较小单位。这正是 [《BPE 与子词切分》](./lesson53_2_BPE与子词切分.md)要讨论的问题。

## 5. 小测与作业

**1.** 为什么 `[PAD]` 和 `[UNK]` 仍然是 tokenizer 的重要概念？

**2.** 自建词表中 ID `2` 是“好”。能否把它原样传给预训练模型，理由是什么？

<details><summary>答案</summary>

1. `[PAD]` 使一批不同长度的序列能组成矩阵；`[UNK]` 表示词表无法识别的单位。具体 ID 和行为由 tokenizer 的词表约定。
2. 不能。ID 只是某张词表和对应 Embedding 表共同使用的行号。预训练模型只能正确解释它自己 tokenizer 产生的 ID。

</details>

作业：用第 46-2 的自建 `vocab`，分别编码“好吃”和“手机好吃”，写出 `[UNK]` 出现的位置。然后说明：若改用预训练模型，哪一段代码负责产生正确的 `input_ids`？
