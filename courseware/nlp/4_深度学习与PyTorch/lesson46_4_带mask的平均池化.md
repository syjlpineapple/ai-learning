---
kind: lesson
outline: [2, 2]
time: 45 分钟
uses: [平均池化, mask, padding_idx, "unsqueeze(-1)", "sum(dim=1)"]
---

# 第 46 课（四）：带 mask 的平均池化

到现在，一批评论经过 Embedding，变成了这样的形状：

$$
(\text{几条评论},\ \text{每条几个字},\ \text{每个字几个数})
$$

比如 64 条评论、每条 50 个字、每个字 32 个数，就是 `(64, 50, 32)`。

可最后判断好评差评的线性层，要的是**每条评论一个向量**，也就是 `(64, 32)`。

中间要做一步：**把一条评论里所有字的向量，合成一个向量。**

最简单的办法是**求平均**。这一页学怎么正确地求这个平均。

## 1. 为什么是平均？

一条评论「太慢」，两个字各有一个向量：

| 字 | 向量 |
|---|---|
| 太 | $[1,\ 2]$ |
| 慢 | $[3,\ 4]$ |

平均一下：

$$
\frac{[1,\ 2]+[3,\ 4]}{2}=[2,\ 3]
$$

$[2,\ 3]$ 就代表了「太慢」这整句话。

为什么平均有用？如果模型学到「慢」「凉」「难」这些字的向量都指向「差评」那一边，一句话里这种字多，平均出来的向量就会偏向差评那边。

把好几个向量合成一个，叫做**池化**（pooling）。求平均，就叫**平均池化**。

## 2. 问题：补的 0 也被算进去了

上一页说过，评论长短不一，短的要在后面补 `[PAD]`。截到 4 个字的话，「太慢」变成：

```text
太  慢  [PAD]  [PAD]
```

`[PAD]` 也会查出向量。假设它的向量是 $[0,\ 0]$，直接对 4 个向量求平均：

```python
import torch
import torch.nn as nn

vectors = torch.tensor([
    [1.0, 2.0],   # 太
    [3.0, 4.0],   # 慢
    [0.0, 0.0],   # [PAD]
    [0.0, 0.0],   # [PAD]
])
print("直接平均:", vectors.mean(dim=0))
print("只平均前两个:", vectors[:2].mean(dim=0))
```

新建 `nlp/course46/course46_4.ipynb` 运行，结果：

```text
直接平均: tensor([1.0000, 1.5000])
只平均前两个: tensor([2., 3.])
```

正确答案是 $[2,\ 3]$，直接平均却得到了 $[1,\ 1.5]$，**被补的 0 拉低了一半**。

原因是：加起来是 $[4,\ 6]$，没错；可是**除以了 4**，而真正的字只有 2 个。

更麻烦的是：**补得越多，被拉得越低**。同样的「太慢」，补 2 个 0 是 $[1,\ 1.5]$，补 6 个 0 就变成 $[0.5,\ 0.75]$。一句话的意思，不应该因为补了几个 0 就变了。

所以要做两件事：

1. 补的位置，向量不能算进总和
2. 除的时候，**只除以真正的字数**

## 3. 第一件事：padding_idx

`nn.Embedding` 有一个参数，专门处理 `[PAD]`：

```python
torch.manual_seed(0)
embedding = nn.Embedding(5, 2, padding_idx=0)
print(embedding.weight)
```

运行结果：

```text
Parameter containing:
tensor([[ 0.0000,  0.0000],
        [-2.1788,  0.5684],
        [-1.0845, -1.3986],
        [ 0.4033,  0.8380],
        [-0.7193, -0.4033]], requires_grad=True)
```

`padding_idx=0` 的意思是：**编号 0 是补齐用的**。所以第 0 行一开始就是全 0。

而且训练时，这一行也不会被改：

```python
out = embedding(torch.tensor([3, 4, 0, 0]))
out.sum().backward()
print(embedding.weight.grad)
```

运行结果：

```text
tensor([[0., 0.],
        [0., 0.],
        [0., 0.],
        [1., 1.],
        [1., 1.]])
```

编号 0 出现了两次，可第 0 行的梯度还是 0。PyTorch 特意不给它算梯度，所以 `[PAD]` 的向量永远是 0。

这样，补的位置加起来不会影响总和。但还剩第二件事：**除以几**。

## 4. 第二件事：mask 记下哪些是真的字

**mask**（遮罩）就是一张表，记录每个位置是真的字，还是补的空位。

两条评论，一条 2 个字、一条 4 个字：

```python
input_ids = torch.tensor([
    [3, 4, 0, 0],   # 两个字
    [2, 3, 4, 1],   # 四个字
])
mask = (input_ids != 0)
print(mask)
```

运行结果：

```text
tensor([[ True,  True, False, False],
        [ True,  True,  True,  True]])
```

`input_ids != 0`：每个位置和 0 比一比，不是 0 的（真的字）是 `True`，是 0 的（补的空位）是 `False`。

把 `True`、`False` 变成 1 和 0，再按行加起来，就是每条评论有几个真的字：

```python
mask = mask.float()
print(mask)
print("每句几个字:", mask.sum(dim=1))
```

运行结果：

```text
tensor([[1., 1., 0., 0.],
        [1., 1., 1., 1.]])
每句几个字: tensor([2., 4.])
```

`sum(dim=1)` 是沿着第 1 维加，也就是**每一行各自加起来**：第一行 2，第二行 4。

## 5. 让 mask 和向量对上形状

送进 Embedding 以后，向量的形状是 `(2, 4, 2)`：2 条评论、每条 4 个位置、每个位置 2 个数。

mask 的形状是 `(2, 4)`，少了最后一维。要让 mask 乘到向量上，先给它加一维：

```python
m = mask.unsqueeze(-1)
print("mask:", mask.shape, " unsqueeze 后:", m.shape)
```

运行结果：

```text
mask: torch.Size([2, 4])  unsqueeze 后: torch.Size([2, 4, 1])
```

`unsqueeze(-1)` 是在**最后**加一维，大小是 1。

为什么要这样？`(2, 4, 2)` 和 `(2, 4, 1)` 相乘时，最后一维的 1 会**自动复制**成 2。效果就是：**每个位置的 1 或 0，乘到这个位置的每一个数上**。

| 位置 | 向量 | mask | 相乘后 |
|---|---|---:|---|
| 太 | $[1,\ 2]$ | 1 | $[1,\ 2]$ |
| 慢 | $[3,\ 4]$ | 1 | $[3,\ 4]$ |
| [PAD] | $[0,\ 0]$ | 0 | $[0,\ 0]$ |
| [PAD] | $[0,\ 0]$ | 0 | $[0,\ 0]$ |

这样，就算 `[PAD]` 的向量不是 0，乘上 mask 以后也一定是 0。

## 6. 完整的平均池化

把表设成好算的数，一步一步看：

```python
embedding = nn.Embedding(5, 2, padding_idx=0)
embedding.weight = nn.Parameter(torch.tensor([
    [0.0, 0.0],    # 0 [PAD]
    [0.5, 0.5],    # 1 [UNK]
    [2.0, 0.0],    # 2
    [1.0, 2.0],    # 3
    [3.0, 4.0],    # 4
]))

vectors = embedding(input_ids)
print("vectors.shape:", vectors.shape)
print("m.shape:", m.shape)

masked = vectors * m
print("masked.shape:", masked.shape)

summed = masked.sum(dim=1)
print("summed:", summed)

count = m.sum(dim=1)
print("count:", count)

sentence = summed / count
print("sentence:", sentence)
print("sentence.shape:", sentence.shape)
```

运行结果：

```text
vectors.shape: torch.Size([2, 4, 2])
m.shape: torch.Size([2, 4, 1])
masked.shape: torch.Size([2, 4, 2])
summed: tensor([[4.0000, 6.0000],
        [6.5000, 6.5000]], grad_fn=<SumBackward1>)
count: tensor([[2.],
        [4.]])
sentence: tensor([[2.0000, 3.0000],
        [1.6250, 1.6250]], grad_fn=<DivBackward0>)
sentence.shape: torch.Size([2, 2])
```

一步一步看：

| 步骤 | 代码 | 形状 | 做了什么 |
|---|---|---|---|
| 1 | `vectors * m` | (2, 4, 2) | 补的位置变成 0 |
| 2 | `.sum(dim=1)` | (2, 2) | 每条评论，把所有位置的向量加起来 |
| 3 | `m.sum(dim=1)` | (2, 1) | 每条评论有几个真的字 |
| 4 | `summed / count` | (2, 2) | 总和除以真的字数 |

验算第一条 `[3, 4, 0, 0]`：编号 3 是 $[1,\ 2]$，编号 4 是 $[3,\ 4]$，加起来 $[4,\ 6]$，除以 2，得 $[2,\ 3]$。对上了。

第二条 4 个位置都是真的字：$[2,0]+[1,2]+[3,4]+[0.5,0.5]=[6.5,\ 6.5]$，除以 4，得 $[1.625,\ 1.625]$。

**形状从 `(2, 4, 2)` 变成了 `(2, 2)`：每条评论一个向量。** 这正是线性层要的。

### 和直接平均比一比

```python
print("直接 mean:", vectors.mean(dim=1))
```

运行结果：

```text
直接 mean: tensor([[1.0000, 1.5000],
        [1.6250, 1.6250]], grad_fn=<MeanBackward1>)
```

第二条没有补 0，两种算法一样。第一条补了 2 个 0，直接平均就错了。

## 7. 补多少个 0 都不影响

同一条「编号 3、4」的评论，补 0 个、2 个、6 个 0：

| 输入 | 带 mask 的平均 | 直接平均 |
|---|---|---|
| `[3, 4]` | $[2,\ 3]$ | $[2,\ 3]$ |
| `[3, 4, 0, 0]` | $[2,\ 3]$ | $[1,\ 1.5]$ |
| `[3, 4, 0, 0, 0, 0, 0, 0]` | $[2,\ 3]$ | $[0.5,\ 0.75]$ |

表里的数是实际运行算出来的。**带 mask 的平均，结果只和真的字有关。**

## 8. 写成一个函数

```python
def mean_pool(vectors, input_ids):
    mask = (input_ids != 0).float().unsqueeze(-1)
    return (vectors * mask).sum(dim=1) / mask.sum(dim=1)


print(mean_pool(embedding(input_ids), input_ids))
print(mean_pool(torch.randn(8, 50, 32), torch.randint(1, 100, (8, 50))).shape)
```

运行结果：

```text
tensor([[2.0000, 3.0000],
        [1.6250, 1.6250]], grad_fn=<DivBackward0>)
torch.Size([8, 32])
```

第二行用随机数测试形状：8 条评论、每条 50 个字、每个字 32 个数，池化后是 `(8, 32)`。`torch.randint(1, 100, (8, 50))` 是 8 行 50 列、1 到 99 之间的随机整数，当成编号用。

第 46 课（五）的模型，在 `forward` 里就会用这三行。这也是为什么第 45 课说要学 `nn.Module`：这一步不是现成的层，要自己写。

## 9. 小测

**1.** 为什么要把一条评论里所有字的向量合成一个？

**2.** 「太慢」补成 4 个位置以后，直接对 4 个向量求平均，结果为什么会变小？

**3.** `padding_idx=0` 做了哪两件事？

**4.** `input_ids` 是 `[[5, 2, 0], [1, 0, 0]]`，`(input_ids != 0).float()` 是什么？每句有几个真的字？

**5.** mask 为什么要先 `unsqueeze(-1)`？

<details>
<summary>答案</summary>

1. 最后判断好评差评的线性层，要的是每条评论一个向量。
2. 总和没错，但除以了 4，而真的字只有 2 个。
3. 让编号 0 那一行一开始就是全 0；训练时不给这一行算梯度，所以它一直是 0。
4. `[[1., 1., 0.], [1., 0., 0.]]`；第一句 2 个，第二句 1 个。注意编号 1（`[UNK]`）也算真的字，它只是不认识的字，不是补的空位。
5. 向量是 `(条数, 字数, 每个字几个数)`，mask 是 `(条数, 字数)`，少一维。加一维变成 `(条数, 字数, 1)`，相乘时最后的 1 会自动复制，每个位置的 1 或 0 乘到这个位置的每一个数上。

</details>

## 10. 今天的作业

在 `nlp/course46/course46_4.ipynb` 里：

1. 跑通第 2～6 节和第 8 节的代码
2. 用第 6 节那张表，算 `[[2, 2, 4, 0, 0], [1, 3, 0, 0, 0]]` 两条评论的带 mask 平均。**先在纸上算**，再运行对照；再看直接平均是多少
3. 用第 8 节的 `mean_pool`，验证第 7 节的表：同一条评论补 0 个、2 个、6 个 0，结果是不是都一样

做完把纸上的计算、代码输出和小测答案发给我。

<details>
<summary>参考答案（做完再看）</summary>

**第 1 题**

输出和正文一样（第 3 节的随机数会不一样，但第 0 行一定是 0）。

**第 2 题**

手算：

- 第一条 `[2, 2, 4]` 是真的字：$[2,0]+[2,0]+[3,4]=[7,\ 4]$，除以 3，得 $[2.333,\ 1.333]$
- 第二条 `[1, 3]` 是真的字：$[0.5,0.5]+[1,2]=[1.5,\ 2.5]$，除以 2，得 $[0.75,\ 1.25]$

```python
ids = torch.tensor([[2, 2, 4, 0, 0], [1, 3, 0, 0, 0]])
v = embedding(ids)
print(mean_pool(v, ids))
print(v.mean(dim=1))
```

运行结果：

```text
tensor([[2.3333, 1.3333],
        [0.7500, 1.2500]], grad_fn=<DivBackward0>)
tensor([[1.4000, 0.8000],
        [0.3000, 0.5000]], grad_fn=<MeanBackward1>)
```

直接平均都除以了 5，所以都偏小。第二条只有 2 个真的字，被拉低得更多。

**第 3 题**

```python
for ids in ([[3, 4]], [[3, 4, 0, 0]], [[3, 4, 0, 0, 0, 0, 0, 0]]):
    ids = torch.tensor(ids)
    print(ids.tolist(), mean_pool(embedding(ids), ids).tolist(), "直接 mean:", embedding(ids).mean(dim=1).tolist())
```

运行结果：

```text
[[3, 4]] [[2.0, 3.0]] 直接 mean: [[2.0, 3.0]]
[[3, 4, 0, 0]] [[2.0, 3.0]] 直接 mean: [[1.0, 1.5]]
[[3, 4, 0, 0, 0, 0, 0, 0]] [[2.0, 3.0]] 直接 mean: [[0.5, 0.75]]
```

</details>
