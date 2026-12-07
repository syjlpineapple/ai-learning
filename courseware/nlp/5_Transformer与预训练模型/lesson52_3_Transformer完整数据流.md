---
kind: lesson
outline: [2, 2]
time: 40 分钟
uses: [Transformer, Encoder, Decoder, memory, logits, 完整数据流]
---

# 第 52 课（三）：Transformer 完整数据流

前两页已经分别拆开了 [《Encoder》](./lesson52_1_Encoder.md) 和 [《Decoder 与因果掩码》](./lesson52_2_Decoder与因果掩码.md)。这一页不重复讲它们内部的 Self-Attention、FFN 或 mask 公式，只把输入到输出的整条路线串起来。

![原始 Transformer：源序列经过 Encoder 产生 memory；目标前缀经过带因果掩码的 Decoder，并通过 cross-attention 查阅 memory，最后输出目标词概率](./img/lesson52_transformer.svg)

## 1. 两条输入线

原始 Transformer 面向“源序列变目标序列”的任务。源和目标都先经过 Embedding 与位置编码：

```text
源 token ID → Embedding + 位置编码 → src     (N, S, E)
目标前缀 ID → Embedding + 位置编码 → tgt     (N, T, E)
```

| 记号 | 是什么 |
|---|---|
| N | batch size，一次几条序列 |
| S | 源序列长度 |
| T | 目标序列长度 |
| E | 模型向量维度 `d_model` |
| V | 目标词表大小 |

整数 token ID 不能直接交给 Transformer；Transformer 接收的是最后一维为 E 的浮点向量。

## 2. 中间的 memory

Encoder 读 `src` 后得到：

$$memory=Encoder(src)$$

形状仍是 `(N,S,E)`。它不是整句压缩出的一个向量，而是**每个源位置一个上下文化向量**。

Decoder 读 `tgt` 时，先在目标前缀内做因果 self-attention，再用 cross-attention 查询 `memory`。cross-attention 中 Query 来自 Decoder，Key、Value 来自 memory，因此它把目标位置和全部源位置连接起来。

Decoder 输出形状是 `(N,T,E)`，长度跟目标序列走，而不是跟源序列走。

## 3. 从隐藏状态到词表概率

Decoder 的隐藏状态 H 经过最后一个线性层：

$$logits=Linear(E,V)(H)$$

形状从 `(N,T,E)` 变成 `(N,T,V)`。每个目标位置有 V 个分数，分别对应词表里的 V 个 token；对最后一维做 softmax，才得到概率。

这和第 45 课两分类的“两个分数变概率”是同一件事，只是这里类别数从 2 变成了整个词表大小。

## 4. 统一验证所有形状

下面只验证完整路线的形状。`nn.Transformer` 内部已经包含 Encoder、Decoder、注意力、残差、LayerNorm 和 FFN；Embedding、位置编码、最终词表线性层仍在它外面。

```python
import torch
import torch.nn as nn

torch.manual_seed(0)
model = nn.Transformer(
    d_model=4, nhead=2,
    num_encoder_layers=1, num_decoder_layers=1,
    dim_feedforward=8, dropout=0.0, batch_first=True,
)

src = torch.randn(2, 3, 4)       # N=2，S=3，E=4；假装已经做过 Embedding + 位置编码
tgt = torch.randn(2, 2, 4)       # N=2，T=2，E=4
tgt_mask = nn.Transformer.generate_square_subsequent_mask(2)
hidden = model(src, tgt, tgt_mask=tgt_mask)
logits = nn.Linear(4, 7)(hidden) # 假设词表大小 V=7

print("src:", src.shape)
print("tgt:", tgt.shape)
print("hidden:", hidden.shape)
print("logits:", logits.shape)
```

运行结果：

```text
src: torch.Size([2, 3, 4])
tgt: torch.Size([2, 2, 4])
hidden: torch.Size([2, 2, 4])
logits: torch.Size([2, 2, 7])
```

源长度 3 只存在于 `src` 和 memory 中。输出有 2 个目标位置，因为它跟 `tgt` 的长度 T=2 走。

## 5. 从完整图到后续模型

| 后续课 | 从完整 Transformer 中取哪一部分 |
|---|---|
| BERT | 主要使用 Encoder，读双向上下文 |
| GPT | 主要使用带因果 mask 的 Decoder，逐 token 生成 |

因此 BERT、GPT 不是新的神秘结构，而是本页完整架构的不同取用方式。

## 6. 小测与作业

**1.** 为什么 memory 的形状是 `(N,S,E)`，不是 `(N,E)`？

**2.** `src` 是 `(2,3,4)`、`tgt` 是 `(2,2,4)`，为什么 logits 是 `(2,2,V)`？

<details><summary>答案</summary>

1. Encoder 为每个源位置保留一个上下文化向量，供 Decoder 的 cross-attention 查询。
2. Decoder 的输出长度由目标 Query 数量决定，是 T=2；最后线性层只把最后一维 E 变为词表大小 V。

</details>

作业：把 `src` 改成 `(2,5,4)`，保持 `tgt` 不变，验证 `hidden` 仍是 `(2,2,4)`；再把词表线性层改成 `nn.Linear(4,1000)`，验证 logits 是 `(2,2,1000)`。
