---
kind: lesson
outline: [2, 2]
time: 85 分钟
uses: [Transformer, Encoder, Decoder, cross-attention, 因果掩码, 残差连接, LayerNorm, FFN]
---

# 第 52 课：Transformer 架构

第 50 课学了单头 Self-Attention，第 51 课把它扩成多头，并给输入加了位置编码。现在把这些零件放进完整的原始 Transformer。

这里的“原始 Transformer”指论文最初用于**序列到序列**任务的 Encoder–Decoder 架构：输入一条源序列，输出一条目标序列。后面的 BERT、GPT 会分别使用它的一部分，但先看完整图，才能知道每个部分在做什么。

![原始 Transformer：源序列经过 Encoder 产生 memory；目标前缀经过带因果掩码的 Decoder，并通过 cross-attention 查阅 memory，最后输出目标词概率](./img/lesson52_transformer.svg)

这一页先理解数据怎样流动，再用 PyTorch 只验证结构和形状。不会训练翻译模型，也不要求手算完整的多层网络。

## 1. Encoder 和 Decoder 各负责什么？

假设有一条源序列和一条目标序列。暂时把它们理解成两串 token，具体怎样切 token、怎样训练翻译，后面再学。

```text
源序列 token ID
  ↓ Embedding + 位置编码
源表示 Z_src                         形状 (N, S, E)
  ↓ Encoder 堆叠
memory                               形状 (N, S, E)

目标序列的已知前缀 token ID
  ↓ Embedding + 位置编码
目标表示 Z_tgt                         形状 (N, T, E)
  ↓ Decoder 堆叠，并查询 memory
目标隐藏状态 H                          形状 (N, T, E)
  ↓ Linear(E, 词表大小) + softmax
每个目标位置的下一个 token 概率        形状 (N, T, V)
```

| 记号 | 意思 |
|---|---|
| N | 一批有几条序列，batch size |
| S | 源序列长度 |
| T | 目标序列长度 |
| E | 模型向量维度，也叫 `d_model` |
| V | 目标词表大小 |
| memory | Encoder 为源序列每个位置生成的上下文化向量，不是一个句向量 |

Encoder 负责读完整源序列，让每个源位置都看见其他源位置。Decoder 负责根据已经生成的目标前缀，并查阅 Encoder 的 memory，预测目标序列的下一个 token。

## 2. 一个 Encoder layer 里有什么？

Encoder 的输入是 $Z$，形状 `(N, S, E)`。一个 Encoder layer 有两块主要计算：

```text
Z
 ↓ Multi-Head Self-Attention：Q=K=V=Z，源序列每个位置可看全部源位置
 ↓ Add & Norm
 ↓ Feed-Forward Network：每个位置各自做两层线性变换
 ↓ Add & Norm
Encoder layer 输出，形状仍是 (N, S, E)
```

### Self-Attention

这里是 self-attention，因为 Q、K、V 都来自同一个 $Z$。源序列没有“未来不能看”的限制，所以每个源位置都可以关注所有源位置。

### Add：残差连接

注意力层输出和它的输入相加：

$$
\text{Add}(Z,\text{Attention}(Z))=Z+\text{Attention}(Z)
$$

这叫残差连接。它让原来的表示可以直接往后走，不必完全依赖子层刚算出的新表示。相加要求两边形状一样，所以仍是 `(N,S,E)`。

### Norm：LayerNorm

LayerNorm 会在每个位置的 E 个特征上做归一化，再带上可学习的缩放、偏移参数。这里先把它理解成：**让每层数值尺度更稳定，方便深层网络训练。** 这一课不手推它的均值、方差公式；重要的是它不改变形状。

### FFN：每个位置自己的小网络

FFN（Feed-Forward Network）常写成：

$$
\text{FFN}(x)=\text{Linear}_2(\text{ReLU}(\text{Linear}_1(x)))
$$

它对每个位置**独立**做同一套两层网络。例如 $E=4$、中间维度 $F=8$：

$$
(N,S,4)\rightarrow(N,S,8)\rightarrow(N,S,4)
$$

FFN 不让位置之间交流，位置之间的信息交流已经由注意力完成。它负责对每个位置收集到的信息再做非线性变换。

一个 Encoder layer 的最后还有一次 Add & Norm。图里的 `N×` 表示这样的 layer 可以堆叠多层，**不是** batch size N。

## 3. Decoder 为什么必须遮住未来？

Decoder 预测目标序列时，不能偷看还没有生成的未来 token。

目标长度是 3 时，允许关系可以画成：

| 当前目标位置 | 可以看 | 不可以看 |
|---:|---|---|
| 1 | 1 | 2、3 |
| 2 | 1、2 | 3 |
| 3 | 1、2、3 | 无 |

如果把“允许看”写成 1，矩阵是：

$$
\begin{bmatrix}
1&0&0\\
1&1&0\\
1&1&1
\end{bmatrix}
$$

实际在 softmax 前常用加性 mask：允许位置加 0，禁止位置加 $-\infty$。因为 $e^{-\infty}=0$，被禁止位置的 softmax 权重就会变成 0：

$$
\begin{bmatrix}
0&-\infty&-\infty\\
0&0&-\infty\\
0&0&0
\end{bmatrix}
$$

这个下三角规则叫**因果掩码**（causal mask）。它只禁止未来位置，允许当前位置看自己和过去。

有了这个 mask，Decoder 在训练时可以把整条目标序列并行送进去，但每个位置的计算仍不会泄漏未来答案。真正生成时，目标前缀会一个 token 一个 token 地变长，Decoder 也需要反复运行。

## 4. Decoder 比 Encoder 多了什么？

一个 Decoder layer 有三块子层，顺序是：

```text
目标表示 Z_tgt
 ↓ Masked Multi-Head Self-Attention
 ↓ Add & Norm
 ↓ Cross-Attention
 ↓ Add & Norm
 ↓ FFN
 ↓ Add & Norm
Decoder layer 输出，形状 (N, T, E)
```

第一块是 masked self-attention：Q、K、V 都来自目标表示，但用刚才的因果 mask 禁止未来目标位置。

第二块是 **cross-attention**。这是 Encoder 和 Decoder 真正交汇的地方：

| 向量 | 来自哪里 | 形状 |
|---|---|---|
| Q | Decoder 当前状态 | `(N, T, E)` |
| K | Encoder memory | `(N, S, E)` |
| V | Encoder memory | `(N, S, E)` |

因此 cross-attention 的权重形状是 `(N, 头数, T, S)`：每个目标位置都对所有源位置分配注意力。

输出的长度跟 Query 一样，仍是 `(N,T,E)`，不是 `(N,S,E)`。例如目标正在生成第 2 个 token，它可以看全部 S 个源位置，但最终仍只得到“第 2 个目标位置”的一个新向量。

## 5. 最后一层如何变成 token 概率？

Decoder 堆叠后的隐藏状态是 `(N,T,E)`。最后接一个线性层：

$$
\text{logits}=\text{Linear}(E,V)(H)
$$

得到 `(N,T,V)`。其中每个目标位置有 V 个分数，分别对应词表里的每个 token。再对最后一维做 softmax，才是概率：

$$
P=\text{softmax}(\text{logits},\text{dim}=-1)
$$

这和第 45 课的两分类很像，只是两分类的 V 是 2；语言模型或翻译模型的 V 通常是成千上万个 token。

## 6. 用 PyTorch 核对结构和形状

`nn.Transformer` 已经包含 Encoder、Decoder、注意力、残差、LayerNorm 和 FFN。它**不包含** token 的 Embedding、位置编码和最终词表分类层，所以这一节用随机的浮点向量假装它们已经做完，只核对形状。

```python
import torch
import torch.nn as nn

torch.manual_seed(0)

model = nn.Transformer(
    d_model=4,               # E=4，每个位置 4 个数
    nhead=2,                 # 2 个头，每头 2 维
    num_encoder_layers=1,    # 为了看结构，只放 1 层 Encoder
    num_decoder_layers=1,    # 只放 1 层 Decoder
    dim_feedforward=8,       # FFN 中间维度 F=8
    dropout=0.0,             # 只核对形状，关闭随机 dropout
    batch_first=True,        # 统一使用 (batch, 序列长度, 特征维度)
)

src = torch.randn(2, 3, 4)   # N=2，源长度 S=3，向量维度 E=4
tgt = torch.randn(2, 2, 4)   # N=2，目标长度 T=2，向量维度 E=4
tgt_mask = nn.Transformer.generate_square_subsequent_mask(2)  # (T,T)，挡住目标位置右上角的未来

hidden = model(src, tgt, tgt_mask=tgt_mask)  # Decoder 输出，长度跟 tgt 一样
classifier = nn.Linear(4, 7)                  # 假设目标词表只有 7 个 token
logits = classifier(hidden)

print("tgt_mask:\n", tgt_mask)
print("hidden 形状:", hidden.shape)
print("logits 形状:", logits.shape)
```

运行结果（本机 PyTorch 2.15.0+cpu）：

```text
tgt_mask:
 tensor([[0., -inf],
        [0., 0.]])
hidden 形状: torch.Size([2, 2, 4])
logits 形状: torch.Size([2, 2, 7])
```

这里：

- `src` 有 3 个源位置，`tgt` 有 2 个目标位置
- `hidden` 的第二维是 2，说明 Transformer 输出跟目标长度 T 走，不跟源长度 S 走
- `logits` 最后一维是 7，说明每个目标位置对 7 个词表 token 各给一个分数
- `tgt_mask` 的右上角是 `-inf`，第 1 个目标位置不能关注第 2 个目标位置

> 常见错误：不能把整数 `input_ids` 直接交给 `nn.Transformer`。它需要的是最后一维等于 `d_model` 的浮点向量，也就是先经过 Embedding 和位置编码后的表示。

## 7. 第 5 阶段到这里的地图

| 课 | 回答的问题 |
|---|---|
| 49 | 每个位置为什么应该有不同的关注权重？ |
| 50 | Q、K、V 怎样从输入算出权重？ |
| 51 | 为什么要有多个头？Self-Attention 怎么知道位置？ |
| 52 | Encoder、Decoder、mask、cross-attention、FFN 怎样接成完整 Transformer？ |
| 53 | token 具体怎样切，为什么不只按字切？ |
| 54 | BERT 怎样只用 Encoder 做预训练？ |
| 55 | GPT 怎样只用 Decoder 逐词生成？ |

后面的 BERT、GPT 不是突然出现的新魔法，它们都是从这张完整图里取出适合任务的一部分。

## 8. 小测

**1.** Encoder self-attention 与 cross-attention 的 Q、K、V 分别来自哪里？

**2.** Decoder 为什么必须用因果掩码？目标长度是 3 时，第 2 个位置可以看哪些位置？

**3.** 源表示 `src` 是 `(2,3,4)`，目标表示 `tgt` 是 `(2,2,4)`，Transformer 输出 `hidden` 的形状是什么？为什么？

**4.** FFN 为什么说“每个位置独立”，它和注意力的分工是什么？

<details>
<summary>答案</summary>

1. Encoder self-attention：Q、K、V 都来自 Encoder 当前表示。cross-attention：Q 来自 Decoder 当前表示，K、V 来自 Encoder memory。
2. 防止当前目标位置偷看未来的正确答案。第 2 个位置可以看位置 1、2，不能看位置 3。
3. `(2,2,4)`。Decoder 输出的每一个位置对应一个目标位置，所以长度跟 tgt 的 T=2 相同。
4. FFN 对每个位置单独用同一套线性层和激活函数变换，不混合不同位置；注意力负责位置之间的信息交流。

</details>

## 9. 今天的作业

在 `nlp/course52/lesson52.ipynb` 里：

1. 跑通第 6 节代码，改 `src` 的源长度 S 为 5，保持 `tgt` 不变，验证 `hidden` 的形状是否改变。
2. 用 `nn.Transformer.generate_square_subsequent_mask(3)` 打印 3×3 mask，逐行说明每个目标位置允许看哪里。
3. 把 `classifier = nn.Linear(4, 7)` 改为 `nn.Linear(4, 1000)`，预测并验证 `logits` 的形状。
4. 用自己的话画一张 Encoder–Decoder 数据流图，至少标出 source、memory、target prefix、cross-attention、logits 五项。

<details>
<summary>参考答案（做完再看）</summary>

**第 1 题**

```python
src = torch.randn(2, 5, 4)
hidden = model(src, tgt, tgt_mask=tgt_mask)
print(hidden.shape)
```

运行结果：

```text
torch.Size([2, 2, 4])
```

源长度从 3 变为 5，Decoder 输出仍是 2 个目标位置，所以形状不变。cross-attention 内部会有 2×5 的目标到源权重，但输出长度由 Query，也就是目标长度决定。

**第 2 题**

```python
print(nn.Transformer.generate_square_subsequent_mask(3))
```

运行结果：

```text
tensor([[0., -inf, -inf],
        [0., 0., -inf],
        [0., 0., 0.]])
```

第 1 行只允许看位置 1；第 2 行允许看位置 1、2；第 3 行允许看位置 1、2、3。

**第 3 题**

```python
classifier = nn.Linear(4, 1000)
logits = classifier(hidden)
print(logits.shape)
```

运行结果：

```text
torch.Size([2, 2, 1000])
```

线性层只把最后一维从 4 变为 1000，前面的 batch 维、目标长度维不变。

**第 4 题**

图的画法不唯一，但数据流必须是：源序列先变成 `src`，Encoder 把它变成 `memory`；目标前缀变成 `tgt`，Decoder 先做 masked self-attention，再通过 cross-attention 查 `memory`，最后的隐藏状态经 Linear 变成 `logits`。

</details>
