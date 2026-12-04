---
kind: lesson
outline: [2, 2]
time: 45 分钟
uses: [Embedding, one-hot, 查表, nn.Embedding, "(batch, 句子长度, 向量维度)"]
---

# 第 46 课（一）：Embedding

上一课最后的结论是：输入还是人定规则的 TF-IDF，网络再深，帮助也有限。

这一课换掉 TF-IDF，**让模型自己学每个字的向量**。

这一页先学最关键的一块：**Embedding**。

## 1. 先回忆：bge 做了什么

第 38 课你用过 bge 模型：输入一句话，它给你一个 512 维的向量。意思相近的两句话，向量也相近。

这些向量不是人定的规则，而是 bge 在大量文字上**训练出来**的。

这一课，我们自己从头训练一个小模型，让它学出每个字的向量。用到的工具，就叫 Embedding。

## 2. 每个字一个编号

计算机不认识字。所以第一步，先给每个字一个编号。

为了好算，假设整个词表只有 4 个字：

| 编号 | 字 |
|---:|---|
| 0 | 好 |
| 1 | 吃 |
| 2 | 太 |
| 3 | 慢 |

「太慢」就变成了两个编号：$[2,\ 3]$。

可编号只是一个名字，2 和 3 之间没有任何意思上的关系。不能直接把编号送进线性层去乘权重，那样 3 就会被当成比 2「大」。

所以要把每个编号，换成一串有意义的数，也就是一个**向量**。

## 3. 方法一：one-hot 乘矩阵

先用你已经会的东西来做。

**第一步：把编号写成 one-hot。**

one-hot 的意思是：一共几个字，就写几个数；是第几个字，第几个位置就写 1，其余都是 0。

| 字 | 编号 | one-hot |
|---|---:|---|
| 好 | 0 | $[1, 0, 0, 0]$ |
| 吃 | 1 | $[0, 1, 0, 0]$ |
| 太 | 2 | $[0, 0, 1, 0]$ |
| 慢 | 3 | $[0, 0, 0, 1]$ |

**第二步：准备一个矩阵 $E$，一行对应一个字。**

每个字用 2 个数表示（这个 2 叫**向量维度**）：

$$
E=\begin{bmatrix}0.5 & 1.0\\ 0.2 & 0.8\\ -0.3 & 0.1\\ -1.0 & -0.5\end{bmatrix}
\begin{matrix}\leftarrow \text{好}\\ \leftarrow \text{吃}\\ \leftarrow \text{太}\\ \leftarrow \text{慢}\end{matrix}
$$

**第三步：one-hot 乘 $E$。**

「慢」的 one-hot 是 $[0, 0, 0, 1]$。乘以 $E$，按矩阵乘法，每一列都是 $0\times\cdots+0\times\cdots+0\times\cdots+1\times\cdots$：

$$
[0,\ 0,\ 0,\ 1]\ E=[\,-1.0,\ -0.5\,]
$$

结果正好是 $E$ 的**第 3 行**。

前面三个位置都是 0，乘出来也是 0；只有第 3 个位置是 1，把第 3 行原样留了下来。

## 4. 方法二：直接查表

既然结果就是「第几个字，取第几行」，那根本不用做乘法，**直接去表里取那一行**就行了。

新建 `nlp/course46/course46_1.ipynb`，验证一下：

```python
import torch
import torch.nn as nn

E = torch.tensor([
    [0.5, 1.0],    # 0 好
    [0.2, 0.8],    # 1 吃
    [-0.3, 0.1],   # 2 太
    [-1.0, -0.5],  # 3 慢
])

slow = torch.tensor([0.0, 0.0, 0.0, 1.0])
print("one-hot @ E:", slow @ E)
print("E[3]:", E[3])
```

运行结果：

```text
one-hot @ E: tensor([-1.0000, -0.5000])
E[3]: tensor([-1.0000, -0.5000])
```

一模一样。

**这就是 Embedding：一张表，每个字占一行。输入编号，取出那一行。**

它和「one-hot 乘一个矩阵」算出的结果完全一样，所以 Embedding 本质上就是一个**特殊的线性层**：输入是 one-hot，权重就是这张表，没有偏置。只是查表比做乘法快得多：真实的词表有几千个字，one-hot 就有几千个数，几乎全是 0，乘起来很浪费。

## 5. nn.Embedding

PyTorch 把这张表做成了现成的层，叫 `nn.Embedding`：

```python
embedding = nn.Embedding(4, 2)
print(embedding)
print(embedding.weight)
print("weight.shape:", embedding.weight.shape)
```

运行结果（表里是随机数，你的会不一样）：

```text
Embedding(4, 2)
Parameter containing:
tensor([[ 1.5410, -0.2934],
        [-2.1788,  0.5684],
        [-1.0845, -1.3986],
        [ 0.4033,  0.8380]], requires_grad=True)
weight.shape: torch.Size([4, 2])
```

这里：

- `nn.Embedding(4, 2)`：第一个数是**词表里有几个字**（表有几行），第二个数是**每个字用几个数表示**（每行几个数）
- `embedding.weight` 就是那张表，形状 `(4, 2)`
- 它是 Parameter，带着 `requires_grad=True`。也就是说，**这张表是要学的参数**，和 `nn.Linear` 的权重一样

把表换成第 3 节的那组数，再查「慢」：

```python
embedding.weight = nn.Parameter(E.clone())
print("embedding([3]):", embedding(torch.tensor([3])))
```

运行结果：

```text
embedding([3]): tensor([[-1.0000, -0.5000]], grad_fn=<EmbeddingBackward0>)
```

`E.clone()` 是复制一份，免得以后改这张表时，把上面的 `E` 也改了。

注意：交给 `nn.Embedding` 的是**编号**，是整数。这和类别编号一样，不能写成小数。

## 6. 一句话、一批话

### 一句话

「太慢」是编号 $[2,\ 3]$：

```python
ids = torch.tensor([2, 3])          # 太 慢
out = embedding(ids)
print("ids.shape:", ids.shape)
print("out.shape:", out.shape)
print(out)
```

运行结果：

```text
ids.shape: torch.Size([2])
out.shape: torch.Size([2, 2])
tensor([[-0.3000,  0.1000],
        [-1.0000, -0.5000]], grad_fn=<EmbeddingBackward0>)
```

2 个字进去，出来 2 行：第一行是「太」，第二行是「慢」。**每个字都换成了自己的向量。**

### 一批话

3 句话，每句 2 个字，叠成一个 `(3, 2)` 的矩阵：

```python
batch = torch.tensor([
    [0, 1],   # 好 吃
    [2, 3],   # 太 慢
    [3, 3],   # 慢 慢
])
out = embedding(batch)
print("batch.shape:", batch.shape)
print("out.shape:", out.shape)
print(out)
```

运行结果：

```text
batch.shape: torch.Size([3, 2])
out.shape: torch.Size([3, 2, 2])
tensor([[[ 0.5000,  1.0000],
         [ 0.2000,  0.8000]],
        [[-0.3000,  0.1000],
         [-1.0000, -0.5000]],
        [[-1.0000, -0.5000],
         [-1.0000, -0.5000]]], grad_fn=<EmbeddingBackward0>)
```

形状从 `(3, 2)` 变成了 `(3, 2, 2)`，多了一维：

| 形状里的数 | 意思 |
|---|---|
| 第一个 3 | 3 句话 |
| 第二个 2 | 每句 2 个字 |
| 最后一个 2 | 每个字变成 2 个数 |

**记住这个形状：`(几句话, 每句几个字, 每个字几个数)`。** 以后学 Transformer，几乎每一步都是这个形状。

第三句「慢慢」的两行完全一样：同一个字，查的是同一行。

## 7. 这张表是怎么学的？

`embedding.weight` 是参数，所以它和其他参数一样，能算梯度、能被优化器更新。

看一个简单的例子：把「太慢」两个字的向量取出来，全部加起来当 Loss，看梯度落在哪里：

```python
out = embedding(torch.tensor([2, 3]))
loss = out.sum()
loss.backward()
print(embedding.weight.grad)
```

运行结果：

```text
tensor([[0., 0.],
        [0., 0.],
        [1., 1.],
        [1., 1.]])
```

**只有第 2 行（太）和第 3 行（慢）有梯度，第 0 行（好）、第 1 行（吃）是 0。**

这和你在反向传播那一页发现的规律一样：评论里没出现的词，它的权重和这次的错误没有关系，梯度是 0，这次不用调。

所以训练时，每条评论只会调整**这条评论里出现过的那些字**的向量。一个字在训练数据里出现得越多，它的向量被调整的次数就越多，学得也越好。

## 8. 一张表有多少参数？

表有几行、每行几个数，乘起来就是：

$$
\text{参数个数}=\text{词表大小}\times\text{向量维度}
$$

第 46 课（五）会用到 `nn.Embedding(1937, 32)`：词表 1937 个字，每个字 32 个数：

```python
print(nn.Embedding(1937, 32).weight.numel())
```

运行结果：

```text
61984
```

$1937\times32=61984$。这 6 万多个数，就是模型要自己学出来的「每个字的意思」。

## 9. 小测

**1.** 词表有 5 个字，「慢」的编号是 3。它的 one-hot 是什么？

**2.** one-hot 乘矩阵 $E$，结果为什么正好是 $E$ 的某一行？

**3.** `nn.Embedding(1000, 16)` 的 `weight` 形状是什么？一共多少个参数？

**4.** 输入形状 `(8, 20)`（8 句话，每句 20 个字），交给 `nn.Embedding(1000, 16)`，输出形状是什么？

**5.** 一条评论只有「好吃」两个字，用它训练一次，Embedding 表里哪些行会被更新？

<details>
<summary>答案</summary>

1. $[0, 0, 0, 1, 0]$。一共 5 个位置，第 3 个（从 0 数）是 1。
2. one-hot 只有一个位置是 1，其他都是 0。乘下来，只有 1 对应的那一行被留下，其他行都乘了 0。
3. `(1000, 16)`；$1000\times16=16000$ 个参数。
4. `(8, 20, 16)`。每个字变成 16 个数，多出最后一维。
5. 只有「好」和「吃」那两行。其他字没出现，梯度是 0，不会变。

</details>

## 10. 今天的作业

在 `nlp/course46/course46_1.ipynb` 里：

1. 跑通第 4～7 节的代码
2. 用 one-hot 乘矩阵的方法，同时算出「吃」和「好」的向量：把两个 one-hot 叠成一个 `(2, 4)` 的矩阵再乘 `E`。再用 `embedding(torch.tensor([1, 0]))` 查一次，对比
3. 输入 `torch.tensor([[0, 1, 3], [3, 2, 1]])`，**先说出输出的形状**，再运行
4. 新建一个 Embedding，表设成第 3 节的 `E`。用「好好慢」（编号 `[0, 0, 3]`）的向量之和当 Loss，`backward()` 以后看梯度。**先猜**哪几行有梯度、是多少
5. 验证小测第 3 题：打印 `nn.Embedding(5000, 64)` 的形状和参数个数（换个数字试试）

做完把代码、输出和小测答案发给我。

<details>
<summary>参考答案（做完再看）</summary>

**第 1 题**

输出和正文一样（第 5 节的随机数会不一样）。

**第 2 题**

```python
emb = nn.Embedding(4, 2)
emb.weight = nn.Parameter(E.clone())

x = torch.tensor([
    [0.0, 1.0, 0.0, 0.0],   # 吃
    [1.0, 0.0, 0.0, 0.0],   # 好
])
print(x @ emb.weight)
print(emb(torch.tensor([1, 0])))
```

运行结果：

```text
tensor([[0.2000, 0.8000],
        [0.5000, 1.0000]], grad_fn=<MmBackward0>)
tensor([[0.2000, 0.8000],
        [0.5000, 1.0000]], grad_fn=<EmbeddingBackward0>)
```

两种方法结果一样。`(2, 4) @ (4, 2) = (2, 2)`：2 个字，每个 2 个数。

**第 3 题**

```python
print(emb(torch.tensor([[0, 1, 3], [3, 2, 1]])).shape)
```

运行结果：

```text
torch.Size([2, 3, 2])
```

2 句话，每句 3 个字，每个字 2 个数。

**第 4 题**

```python
emb = nn.Embedding(4, 2)
emb.weight = nn.Parameter(E.clone())

out = emb(torch.tensor([0, 0, 3]))
out.sum().backward()
print(emb.weight.grad)
```

运行结果：

```text
tensor([[2., 2.],
        [0., 0.],
        [0., 0.],
        [1., 1.]])
```

「好」出现了 2 次，它那一行的梯度是 2；「慢」出现 1 次，是 1；没出现的「吃」「太」是 0。同一个字出现几次，梯度就累加几次。

**第 5 题**

```python
print(nn.Embedding(5000, 64).weight.shape, nn.Embedding(5000, 64).weight.numel())
```

运行结果：

```text
torch.Size([5000, 64]) 320000
```

</details>
