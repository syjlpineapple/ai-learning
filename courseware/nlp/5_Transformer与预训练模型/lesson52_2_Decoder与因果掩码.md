---
kind: lesson
outline: [2, 2]
time: 55 分钟
uses: [Transformer Decoder, 因果掩码, masked self-attention, cross-attention]
---

# 第 52 课（二）：Decoder 与因果掩码

Decoder 根据已经生成的目标前缀预测下一个 token。它比 Encoder 多两个关键点：不能偷看未来目标 token，以及必须从 Encoder 的 memory 取源序列信息。

## 1. 因果掩码

目标长度是 3 时，第 1 个位置只能看自己，第 2 个位置看前两个，第 3 个位置看前三个。加性 mask 是：

$$\begin{bmatrix}0&-\infty&-\infty\\0&0&-\infty\\0&0&0\end{bmatrix}$$

softmax 前把禁止位置加 $-\infty$，因为 $e^{-\infty}=0$，它们的权重就变为 0。这叫因果掩码：禁止未来，允许自己和过去。

```python
import torch
import torch.nn as nn

mask = nn.Transformer.generate_square_subsequent_mask(3)
print(mask)
```

运行结果：

```text
tensor([[0., -inf, -inf],
        [0., 0., -inf],
        [0., 0., 0.]])
```

## 2. Decoder layer 的三块

```text
目标表示 Z_tgt
 ↓ Masked Self-Attention
 ↓ Add & Norm
 ↓ Cross-Attention
 ↓ Add & Norm
 ↓ FFN
 ↓ Add & Norm
输出 (N,T,E)
```

第一块中 Q、K、V 都来自目标表示，但使用因果 mask。

第二块是 cross-attention：

| 向量 | 来源 | 形状 |
|---|---|---|
| Q | Decoder 当前状态 | `(N,T,E)` |
| K、V | Encoder memory | `(N,S,E)` |

所以权重形状是 `(N,头数,T,S)`。每个目标位置查询所有源位置，输出长度跟 Query 走，仍是 `(N,T,E)`。

## 3. PyTorch 形状验证

```python
import torch
import torch.nn as nn

torch.manual_seed(0)
layer = nn.TransformerDecoderLayer(
    d_model=4, nhead=2, dim_feedforward=8,
    dropout=0.0, batch_first=True,
)
tgt = torch.randn(2, 2, 4)       # 2 条目标序列，长度 T=2
memory = torch.randn(2, 3, 4)    # Encoder memory，源长度 S=3
mask = nn.Transformer.generate_square_subsequent_mask(2)
out = layer(tgt, memory, tgt_mask=mask)
print(mask)
print(out.shape)
```

运行结果：

```text
tensor([[0., -inf],
        [0., 0.]])
torch.Size([2, 2, 4])
```

memory 有 3 个源位置，输出仍是 2 个目标位置，因为 cross-attention 的输出长度由 Decoder Query 决定。

## 4. 小测与作业

**1.** 第 2 个目标位置能看哪几个目标位置？

**2.** cross-attention 中 Q、K、V 分别来自哪里？

<details><summary>答案</summary>

1. 位置 1、2，不能看位置 3 及以后。
2. Q 来自 Decoder；K、V 来自 Encoder memory。

</details>

作业：把 memory 改成 `(2,5,4)`，验证 Decoder 输出仍是 `(2,2,4)`，并解释原因。
