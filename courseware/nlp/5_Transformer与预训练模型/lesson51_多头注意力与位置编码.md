---
kind: lesson
outline: [2, 2]
time: 75 分钟
uses: [多头注意力, head, Concat, 输出投影, 位置编码, nn.MultiheadAttention]
---

# 第 51 课：多头注意力与位置编码

[《Self-Attention》](./lesson50_SelfAttention.md)已经把一头注意力完整算完：$X$ 变成 Q、K、V，Q 和 K 打分，softmax 变成权重，再用权重混合 V。

这一头注意力有两个还没解决的问题：

1. 它只有一套 $W_Q$、$W_K$、$W_V$，只有一种“匹配视角”。
2. Self-Attention 看的是一行行向量。只交换输入行的顺序，计算也只是交换对应输出行，它没有额外的“第几个位置”信息。

这一页分别解决这两个问题：**多头注意力**让模型同时从多个子空间看同一段序列；**位置编码**把“这是第几个位置”加进每个输入向量。

## 1. 多头不是把同一头算很多遍

假设模型向量维度是 $E=4$，要分成 $h=2$ 个头。每头维度是：

$$
d_{\text{head}}=E\div h=4\div2=2
$$

每个头都有自己的投影矩阵：

$$
\text{head}_r=\text{Attention}(XW_Q^{(r)},XW_K^{(r)},XW_V^{(r)})
$$

第 1 个头和第 2 个头使用不同的 $W_Q^{(r)}$、$W_K^{(r)}$、$W_V^{(r)}$，所以会产生不同的注意力分配。它们不是复制同一组结果。

所有头算完后，沿最后一维拼接，再乘一张输出矩阵 $W_O$：

$$
\text{MultiHead}(X)=\text{Concat}(\text{head}_1,\dots,\text{head}_h)W_O
$$

手算时先不写批量维，形状如下：

| 东西 | 形状 | 意思 |
|---|---|---|
| $X$ | `(L, E)` | L 个位置，每个位置 E 个数 |
| 每头的 Q、K、V | `(L, d_head)` | 每头只在自己的子空间计算 |
| 每头输出 | `(L, d_head)` | 每个位置在这个头里的上下文向量 |
| 拼接后 | `(L, E)` | 把 h 个头的最后一维并排放回 E 维 |
| 乘 $W_O$ 后 | `(L, E)` | 重新混合各头的信息，形状不变 |

$E$ 必须能被 $h$ 整除。比如 $E=5$、$h=2$ 时，不能平均分成两个相同长度的头。

> “不同头会看不同东西”是模型能力，不是固定规则。一个头不一定会自动学到“语法”，另一个也不一定会自动学到“情感”；具体学到什么取决于训练数据和参数。

## 2. 手算最小的两头注意力

用最小例子：2 个位置、每个位置 2 个数、2 个头。所以每个头只有 1 维：

$$
X=\begin{bmatrix}1&0\\0&1\end{bmatrix}
$$

| 位置 | 原始向量 |
|---|---|
| 位置 1 | $[1,0]$ |
| 位置 2 | $[0,1]$ |

### 头 1：只取第一维

令头 1 的 Q、K、V 投影都为：

$$
W_Q^{(1)}=W_K^{(1)}=W_V^{(1)}=\begin{bmatrix}1\\0\end{bmatrix}
$$

这是一个 `(2, 1)` 矩阵，意思是“从原来的两个数里取第一个数”。

$$
Q_1=K_1=V_1=XW_Q^{(1)}=\begin{bmatrix}1\\0\end{bmatrix}
$$

每头维度 $d_{\text{head}}=1$，$\sqrt1=1$，这一例不需要额外缩放。分数矩阵：

$$
Q_1K_1^T=\begin{bmatrix}1&0\\0&0\end{bmatrix}
$$

每一行 softmax：

$$
A_1\approx\begin{bmatrix}0.7311&0.2689\\0.5000&0.5000\end{bmatrix}
$$

再乘 $V_1$：

$$
\text{head}_1=A_1V_1\approx\begin{bmatrix}0.7311\\0.5000\end{bmatrix}
$$

### 头 2：只取第二维

头 2 的三个投影改为：

$$
W_Q^{(2)}=W_K^{(2)}=W_V^{(2)}=\begin{bmatrix}0\\1\end{bmatrix}
$$

于是：

$$
Q_2=K_2=V_2=\begin{bmatrix}0\\1\end{bmatrix}
$$

$$
A_2\approx\begin{bmatrix}0.5000&0.5000\\0.2689&0.7311\end{bmatrix}
$$

$$
\text{head}_2\approx\begin{bmatrix}0.5000\\0.7311\end{bmatrix}
$$

两个头的注意力矩阵不同：头 1 的第一个位置主要看位置 1，头 2 的第二个位置主要看位置 2。这只是两个“子空间”不同的数学示例，不对应真实语言结论。

### 拼接，再乘输出矩阵

沿最后一维拼接：

$$
\text{Concat}(\text{head}_1,\text{head}_2)
\approx
\begin{bmatrix}
0.7311&0.5000\\
0.5000&0.7311
\end{bmatrix}
$$

先令 $W_O$ 是单位矩阵，方便看清拼接结果：

$$
W_O=\begin{bmatrix}1&0\\0&1\end{bmatrix}
$$

乘单位矩阵后，最终输出不变，仍是 `(2, 2)`。真实模型里的 $W_O$ 是要学习的参数，它把各头拼接后的信息重新混合。

## 3. 用 NumPy 验证两个头

下面的代码把上面的两头分别算出来。`softmax_rows` 每一行各自做 softmax，和第 50 课相同。

```python
import numpy as np

X = np.array([
    [1.0, 0.0],   # 位置 1
    [0.0, 1.0],   # 位置 2
])

# 两个头各自的 (2, 1) 投影；这一例 Q、K、V 暂时用同一个投影
W_head_1 = np.array([[1.0], [0.0]])   # 头 1 取第一维
W_head_2 = np.array([[0.0], [1.0]])   # 头 2 取第二维

def softmax_rows(scores):
    shifted = scores - scores.max(axis=1, keepdims=True)   # 每行减自己的最大值，数值更稳定
    exp_values = np.exp(shifted)
    return exp_values / exp_values.sum(axis=1, keepdims=True)

def one_head(projection):
    Q = X @ projection                         # (2, 1)
    K = X @ projection                         # (2, 1)
    V = X @ projection                         # (2, 1)
    weights = softmax_rows(Q @ K.T)            # (2, 2)，每头维度是 1，不用再除 sqrt(1)
    return weights, weights @ V                # 返回该头的权重和输出 (2, 1)

A1, head1 = one_head(W_head_1)
A2, head2 = one_head(W_head_2)
concatenated = np.concatenate([head1, head2], axis=1)  # 沿最后一维拼接：(2, 1)+(2, 1) -> (2, 2)
W_O = np.eye(2)                                      # 单位矩阵，先不混合两个头
output = concatenated @ W_O

print("头 1 权重:\n", np.round(A1, 4))
print("头 2 权重:\n", np.round(A2, 4))
print("拼接后:\n", np.round(concatenated, 4))
print("最终输出:\n", np.round(output, 4))
```

运行结果：

```text
头 1 权重:
 [[0.7311 0.2689]
 [0.5    0.5   ]]
头 2 权重:
 [[0.5    0.5   ]
 [0.2689 0.7311]]
拼接后:
 [[0.7311 0.5   ]
 [0.5    0.7311]]
最终输出:
 [[0.7311 0.5   ]
 [0.5    0.7311]]
```

## 4. Self-Attention 为什么不知道顺序？

第 50 课的公式只用了输入行里的数和矩阵乘法。没有额外一列写“这是第 1 个位置”还是“这是第 2 个位置”。

如果只交换 $X$ 的两行，Self-Attention 会跟着交换输出的两行，但没有别的信号告诉它“原来谁在前”。因此模型能看到有哪些 token 向量，却没有直接的位置坐标。

要补上位置，最简单的办法是：给第 0、1、2……个位置各准备一个位置向量，并且和 token 向量**相加**。

## 5. 正弦和余弦位置编码

原始 Transformer 用固定的正弦、余弦位置编码。向量维度记为 $E$，位置记为 `pos`：

$$
PE(\text{pos},2i)=\sin\left(\frac{\text{pos}}{10000^{2i/E}}\right)
$$

$$
PE(\text{pos},2i+1)=\cos\left(\frac{\text{pos}}{10000^{2i/E}}\right)
$$

偶数维用 sin，奇数维用 cos。不同维度的分母不同，所以有的维度变化快，有的变化慢。

先用 $E=4$ 算位置 0、1：

$$
PE(0)=[0,1,0,1]
$$

$$
PE(1)=[\sin(1),\cos(1),\sin(0.01),\cos(0.01)]
\approx[0.84147,0.54030,0.01000,0.99995]
$$

假设同一个 token 的 Embedding 是：

$$
e=[1,2,3,4]
$$

位置 0、位置 1 的真正输入分别是：

$$
z_0=e+PE(0)=[1,3,3,5]
$$

$$
z_1=e+PE(1)\approx[1.84147,2.54030,3.01000,4.99995]
$$

同一个 token 放到不同位置，送进后续 Q、K、V 的输入已经不同。这就是位置编码提供的“位置线索”。

为什么相加而不是拼接？相加后形状仍是 `(L, E)`，后面的 Q、K、V 投影矩阵不需要改输入维度。拼接会把每个位置从 E 维变成 2E 维，所有后续层也都要改形状。

```python
import numpy as np

def positional_encoding(length, d_model):
    positions = np.arange(length)[:, None]                # (L, 1)：0、1、2……竖着放
    even_dimensions = np.arange(0, d_model, 2)            # 0、2、4……只算偶数维
    angles = positions / np.power(10000, even_dimensions / d_model)
    pe = np.zeros((length, d_model))                       # 先准备全 0 的位置矩阵
    pe[:, 0::2] = np.sin(angles)                           # 偶数列放 sin
    pe[:, 1::2] = np.cos(angles)                           # 奇数列放 cos
    return pe

pe = positional_encoding(length=2, d_model=4)
e = np.array([1.0, 2.0, 3.0, 4.0])
print("PE:\n", np.round(pe, 5))
print("位置 0 的输入:", np.round(e + pe[0], 5))
print("位置 1 的输入:", np.round(e + pe[1], 5))
```

运行结果：

```text
PE:
 [[0.      1.      0.      1.     ]
 [0.84147 0.5403  0.01    0.99995]]
位置 0 的输入: [1. 3. 3. 5.]
位置 1 的输入: [1.84147 2.5403  3.01    4.99995]
```

原始 Transformer 用这种固定位置编码。实际模型也常使用可学习位置 Embedding 或相对位置方法；现在只要知道它们解决的都是“把顺序提供给注意力”这个问题。

## 6. 用 PyTorch 看多头层的形状

上面的 NumPy 是为了看清数学。PyTorch 把多个头和输出投影封装成 `nn.MultiheadAttention`。这里不要求把手算用的三组矩阵塞进它内部，官方层有自己的合并参数；这段代码只验证形状。

```python
import torch
import torch.nn as nn

print("PyTorch:", torch.__version__)
torch.manual_seed(0)

mha = nn.MultiheadAttention(
    embed_dim=4,             # E=4，每个位置 4 个数
    num_heads=2,             # 分成 2 个头，每头 2 维
    batch_first=True,        # 输入、输出都使用 (batch, 序列长度, 特征维度)
    dropout=0.0,             # 这次只看形状，关闭随机 dropout
)
x = torch.randn(2, 3, 4)     # 2 句话、每句 3 个位置、每个位置 4 个数

out, weights = mha(
    x, x, x,                 # self-attention：Q、K、V 都是 x
    need_weights=True,
    average_attn_weights=False,  # 不平均各头，才能看到每个头
)

print("输出形状:", out.shape)
print("每头权重形状:", weights.shape)
print("每行权重之和:", weights.sum(dim=-1))
```

运行结果（本机 PyTorch 2.15.0+cpu）：

```text
PyTorch: 2.15.0+cpu
输出形状: torch.Size([2, 3, 4])
每头权重形状: torch.Size([2, 2, 3, 3])
每行权重之和:
tensor([[[1., 1., 1.],
         [1., 1., 1.]],

        [[1., 1., 1.],
         [1., 1., 1.]]], grad_fn=<SumBackward1>)
```

`weights` 的四个维度依次是：`(batch, 头, Query 位置, Key 位置)`。这里有 2 句话、2 个头、每句话 3 个 Query 位置、每个 Query 对 3 个 Key 位置分配权重。

如果不写 `average_attn_weights=False`，PyTorch 默认会把两个头平均，你只能看到 `(batch, Query 位置, Key 位置)`，看不到每个头的差别。

## 7. 小测

**1.** 模型维度 $E=6$、头数 $h=3$，每头维度是多少？$E=5$、$h=2$ 为什么不能直接构造多头层？

**2.** 拼接后已经回到 `(L,E)`，为什么还要乘输出矩阵 $W_O$？

**3.** 位置编码为什么要和 token 向量相加，而不是只把位置编号单独放在一边？

**4.** `weights` 形状 `(2,2,3,3)` 的四个 2、2、3、3 分别代表什么？

<details>
<summary>答案</summary>

1. $6\div3=2$，每头 2 维。$5\div2$ 不是整数，无法给两个头分出相同长度的特征，所以 PyTorch 会报“`embed_dim must be divisible by num_heads`”。
2. 拼接只是并排保留各头的结果；$W_O$ 是可学习矩阵，可以让模型重新混合不同头的信息，同时保持 `(L,E)` 形状。
3. 相加后，同一个 token 在不同位置得到不同输入，且形状仍是 `(L,E)`，后续层不必改维度。单独放在一边，Q、K、V 的计算仍看不到它；拼接则会改变后续层输入维度。
4. 批量大小 2、头数 2、3 个 Query 位置、3 个 Key 位置。

</details>

## 8. 今天的作业

在 `nlp/course51/lesson51.ipynb` 里：

1. 跑通第 3、5、6 节代码，打印每一个中间结果的形状。
2. 把 `embed_dim=4, num_heads=2` 改成 `embed_dim=6, num_heads=3`，把 `x` 改成 `(2, 3, 6)`，检查输出和每头权重的形状。
3. 故意执行 `nn.MultiheadAttention(embed_dim=5, num_heads=2, batch_first=True)`，记录报错，并解释原因。
4. 用 `positional_encoding(3, 4)` 打印第 0、1、2 行，说明同一个 Embedding 加上三行位置编码后为什么会不同。

<details>
<summary>参考答案（做完再看）</summary>

**第 1 题**

第 3 节里：头 1、头 2 的权重都是 `(2,2)`，每头输出 `(2,1)`，拼接和最终输出都是 `(2,2)`。第 5 节的 `pe` 是 `(2,4)`。第 6 节的 `out` 是 `(2,3,4)`，`weights` 是 `(2,2,3,3)`。

**第 2 题**

```python
mha = nn.MultiheadAttention(embed_dim=6, num_heads=3, batch_first=True, dropout=0.0)
x = torch.randn(2, 3, 6)
out, weights = mha(x, x, x, need_weights=True, average_attn_weights=False)
print(out.shape)
print(weights.shape)
```

运行结果：

```text
torch.Size([2, 3, 6])
torch.Size([2, 3, 3, 3])
```

3 个头，所以第二维从 2 变成 3。每头仍对 3 个 Query、3 个 Key 位置给权重。

**第 3 题**

运行结果：

```text
AssertionError: embed_dim must be divisible by num_heads
```

5 个特征不能平均分给 2 个头。

**第 4 题**

位置 0、1、2 的位置编码不同。对同一个 Embedding 分别加上三行，得到的三个输入向量也不同，所以后面的 Q、K、V 投影能知道它们不在同一个位置。

</details>
