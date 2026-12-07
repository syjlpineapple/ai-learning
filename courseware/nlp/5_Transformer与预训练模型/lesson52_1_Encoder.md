---
kind: lesson
outline: [2, 2]
time: 45 分钟
uses: [Transformer Encoder, self-attention, 残差连接, LayerNorm, FFN]
---

# 第 52 课（一）：Encoder

Encoder 的任务是读完整源序列，给每个位置产生一个带上下文的向量。输入 `Z` 的形状是 `(N,S,E)`，输出仍是 `(N,S,E)`：它不把整句压成一个向量。

## 1. 一个 Encoder layer

```text
Z
 ↓ Multi-Head Self-Attention，Q=K=V=Z
 ↓ Add & Norm
 ↓ FFN：每个位置各自做两层线性变换
 ↓ Add & Norm
输出，仍是 (N,S,E)
```

Self-Attention 让源位置彼此交流。源序列没有生成时的“未来泄漏”问题，所以每个位置可看全部源位置。

残差连接把子层输入加回输出：

$$Z+Attention(Z)$$

两边形状相同，结果仍是 `(N,S,E)`。LayerNorm 在每个位置的 E 个特征上稳定数值尺度，不改变形状。

FFN 对每个位置独立做：

$$FFN(x)=Linear_2(ReLU(Linear_1(x)))$$

若 `E=4`、中间维度 `F=8`，形状是 `(N,S,4) → (N,S,8) → (N,S,4)`。注意力负责位置间交流，FFN 负责变换每个位置已经收集的信息。

## 2. PyTorch 形状验证

```python
import torch
import torch.nn as nn

torch.manual_seed(0)
layer = nn.TransformerEncoderLayer(
    d_model=4, nhead=2, dim_feedforward=8,
    dropout=0.0, batch_first=True,
)
src = torch.randn(2, 3, 4)
out = layer(src)
print(src.shape)
print(out.shape)
```

运行结果：

```text
torch.Size([2, 3, 4])
torch.Size([2, 3, 4])
```

2 是 batch，3 是源长度 S，4 是模型维度 E。Encoder 改变每个位置的内容，不改变位置个数和向量维度。

## 3. 小测与作业

**1.** Encoder self-attention 中 Q、K、V 分别来自哪里？

**2.** FFN 为什么不负责位置间交流？

<details><summary>答案</summary>

1. 都来自 Encoder 当前的输入表示 Z。
2. FFN 对每个位置独立使用同一套线性层；位置间信息已经由注意力混合。

</details>

作业：把 `src` 改成 `(2,5,4)`，验证 Encoder 输出形状仍是 `(2,5,4)`。
