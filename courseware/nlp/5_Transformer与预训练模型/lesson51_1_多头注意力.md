---
kind: lesson
outline: [2, 2]
time: 45 分钟
uses: [多头注意力, head, Concat, 输出投影, nn.MultiheadAttention]
---

# 第 51 课（一）：多头注意力

第 50 课的一头 Self-Attention 用一套 $W_Q$、$W_K$、$W_V$ 计算所有匹配关系。多头注意力的做法是：**把向量维度分成几份，每一份各自做一次注意力，再把结果拼回来。**

## 1. 每个头看一个子空间

模型维度是 $E$，头数是 $h$，每头维度是：

$$d_{head}=E\div h$$

每个头都有独立投影：

$$head_r=Attention(XW_Q^{(r)},XW_K^{(r)},XW_V^{(r)})$$

最后：

$$MultiHead(X)=Concat(head_1,\ldots,head_h)W_O$$

| 阶段 | 形状 | 意思 |
|---|---|---|
| 输入 $X$ | `(L,E)` | L 个位置，每个 E 个数 |
| 每头 Q、K、V | `(L,d_head)` | 每头只用一部分特征空间 |
| 每头输出 | `(L,d_head)` | 每个位置在该头得到的上下文 |
| 拼接 | `(L,E)` | 把 h 个头并排放回 E 维 |
| 输出投影后 | `(L,E)` | 用 $W_O$ 再混合各头信息 |

$E$ 必须能被 $h$ 整除。`E=4,h=2` 时每头 2 维；`E=5,h=2` 时无法平均分配。

## 2. 两头手算

取 2 个位置、2 维输入：

$$X=\begin{bmatrix}1&0\\0&1\end{bmatrix}$$

分成 2 个头，每头 1 维。头 1 的 Q、K、V 都取第一维：

$$W^{(1)}=\begin{bmatrix}1\\0\end{bmatrix}$$

$$Q_1=K_1=V_1=\begin{bmatrix}1\\0\end{bmatrix}$$

这里 $d_{head}=1$，不需要额外缩放。每行 softmax 后：

$$A_1\approx\begin{bmatrix}0.7311&0.2689\\0.5000&0.5000\end{bmatrix}$$

$$head_1=A_1V_1\approx\begin{bmatrix}0.7311\\0.5000\end{bmatrix}$$

头 2 改为取第二维：

$$W^{(2)}=\begin{bmatrix}0\\1\end{bmatrix}$$

$$A_2\approx\begin{bmatrix}0.5000&0.5000\\0.2689&0.7311\end{bmatrix},\qquad head_2\approx\begin{bmatrix}0.5000\\0.7311\end{bmatrix}$$

拼接两个头：

$$Concat(head_1,head_2)\approx\begin{bmatrix}0.7311&0.5000\\0.5000&0.7311\end{bmatrix}$$

先令 $W_O$ 是单位矩阵，输出不变。真实模型会学习 $W_O$，让不同头的结果进一步混合。

## 3. NumPy 验证

```python
import numpy as np

X = np.array([[1.0, 0.0], [0.0, 1.0]])

def softmax_rows(scores):
    values = np.exp(scores - scores.max(axis=1, keepdims=True))
    return values / values.sum(axis=1, keepdims=True)

def one_head(projection):
    q = X @ projection
    k = X @ projection
    v = X @ projection
    weights = softmax_rows(q @ k.T)
    return weights, weights @ v

A1, head1 = one_head(np.array([[1.0], [0.0]]))
A2, head2 = one_head(np.array([[0.0], [1.0]]))
output = np.concatenate([head1, head2], axis=1) @ np.eye(2)
print(np.round(A1, 4))
print(np.round(A2, 4))
print(np.round(output, 4))
```

运行结果：

```text
[[0.7311 0.2689]
 [0.5    0.5   ]]
[[0.5    0.5   ]
 [0.2689 0.7311]]
[[0.7311 0.5   ]
 [0.5    0.7311]]
```

## 4. PyTorch 中的形状

```python
import torch
import torch.nn as nn

torch.manual_seed(0)
mha = nn.MultiheadAttention(4, 2, batch_first=True, dropout=0.0)
x = torch.randn(2, 3, 4)
out, weights = mha(x, x, x, need_weights=True, average_attn_weights=False)
print(out.shape)
print(weights.shape)
print(weights.sum(dim=-1))
```

运行结果：

```text
torch.Size([2, 3, 4])
torch.Size([2, 2, 3, 3])
```

`weights` 是 `(batch, 头, Query位置, Key位置)`。每一行权重之和为 1。下一页处理第二个问题：Self-Attention 如何知道位置。

## 5. 小测与作业

**1.** `E=6,h=3` 时，每头多少维？

**2.** 拼接后为什么还需要 $W_O$？

<details><summary>答案</summary>

1. 每头 $6\div3=2$ 维。
2. 拼接只是并排保留结果；$W_O$ 让模型可学习地重新混合各头信息。

</details>

作业：把 PyTorch 代码改成 `embed_dim=6,num_heads=3`，令 `x` 为 `(2,3,6)`，验证输出 `(2,3,6)`、权重 `(2,3,3,3)`。
