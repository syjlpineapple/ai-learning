---
kind: lesson
outline: [2, 2]
time: 20 分钟
uses: [形状规则, "(5,6) @ (6,)", "(5,6) @ (6,1)", 能否交换顺序]
record:
  - text: 当时的代码 course39/
    link: https://github.com/syjlpineapple/ai-learning/tree/main/nlp/course39
---

# NumPy 补充第 6 课：矩阵乘法与维度判断

前五节学了一维和二维、索引、`reshape`、`.T`、三种乘法。今天把它们串起来，解决一个问题：**看到两个数组的 shape，怎么马上判断能不能相乘、结果是什么形状？**

## 一、复习：你记得的那条规则

你在第 39 课说：「我记得以前学的时候，(3, 4) 只能乘以 (4, N) 的矩阵。」记得没错，这是[预备课 2 第四节](../1_数学与文本向量化/lesson00_2_矩阵乘法.md)的形状规则：

- 前一个的列数，必须等于后一个的行数
- 结果保留两边外侧的数字

$$
(3,4)\,@\,(4,2)=(3,2)
$$

用 NumPy 验证一下：

```python
import numpy as np

A = np.array([
    [1, 2, 3, 4],
    [5, 6, 7, 8],
    [9, 10, 11, 12]
])
B = np.array([
    [1, 2],
    [3, 4],
    [5, 6],
    [7, 8]
])

C = A @ B

print("A:", A.shape)
print("B:", B.shape)
print("C:", C.shape)
print(C)
```

```text
A: (3, 4)
B: (4, 2)
C: (3, 2)
[[ 50  60]
 [114 140]
 [178 220]]
```

中间的 4 和 4 对上了，所以能乘。对不上就报错，比如 `(3, 4) @ (5, 2)`：

```text
ValueError: matmul: Input operand 1 has a mismatch in its core dimension 0, with gufunc signature (n?,k),(k,m?)->(n?,m?) (size 5 is different from 4)
```

## 二、二维 × 一维

语义搜索里用的是这一种：

```python
reviews_embedding.shape    # (5, 6)
query_embedding[0].shape   # (6,)

scores = reviews_embedding @ query_embedding[0]
scores.shape               # (5,)
```

5 行，每一行和那个 6 维向量做一次点积，得到 5 个分数。

你当时问：「所以是 NumPy 自动做了转置吗？」**不是。** 一维数组根本没有行列，没有东西可转（第 4 节你亲手验证过 `(6,).T` 还是 `(6,)`）。NumPy 只是规定了：二维数组可以直接乘一维数组，每一行和它做点积。

## 三、二维 × 二维（列向量）

如果按数学书的写法，把查询写成真正的列向量：

```python
X = np.ones((5, 6))
v = np.ones(6)

print((X @ v).shape)
print((X @ v.reshape(6, 1)).shape)
```

```text
(5,)
(5, 1)
```

| 运算 | 结果形状 |
|---|---|
| `(5, 6) @ (6,)` | `(5,)` |
| `(5, 6) @ (6, 1)` | `(5, 1)` |

两种写法算出的 5 个数一样，只是装它们的「盒子」不同：一个是一维的 5 个数，一个是 5 行 1 列。

在语义搜索里，`query_embedding` 本来就是 `(1, 512)`。想要列向量，正确的写法是 `query_embedding.T`，得到 `(512, 1)`，结果就是 `(N, 1)`。

## 四、两个参数能不能交换顺序

你问过：`np.dot(reviews_embedding, query_embedding[0])` 的两个参数能不能对调？

数学上，两个向量的点积可以交换：$A\cdot B=B\cdot A$。但这里一个是矩阵、一个是向量，**不能直接对调**。用第 39 课的真实形状试：

```python
np.dot(query_embedding[0], reviews_embedding)
```

```text
ValueError: shapes (512,) and (11987,512) not aligned: 512 (dim 0) != 11987 (dim 0)
```

`(512,)` 在前，NumPy 要拿它的 512 去对 `(11987, 512)` 的第一维 11987，对不上。要换顺序，后面那个得转置：

```python
np.dot(query_embedding[0], reviews_embedding.T)   # (512,) @ (512, 11987) = (11987,)
```

我实测这样算出的 11987 个分数，和原来的写法完全一样。不过原来的写法读起来就是「每条评论和查询比一比」，保留原样更清楚。

## 五、小测

先别写代码，直接按规则判断。

**1.** `A.shape = (8, 6)`，`B.shape = (6, 3)`，`A @ B` 的形状是什么？

- A. `(8, 3)`
- B. `(6, 6)`
- C. `(8, 6)`

**2.** `A.shape = (5, 6)`，`B.shape = (6,)`，`A @ B` 的形状是什么？

- A. `(5, 6)`
- B. `(6,)`
- C. `(5,)`

**3.** `A.shape = (5, 6)`，`B.shape = (6, 1)`，`A @ B` 的形状是什么？

- A. `(5,)`
- B. `(5, 1)`
- C. `(6, 5)`

**4.** `A.shape = (3, 4)`，`B.shape = (5, 2)`，能执行 `A @ B` 吗？

- A. 可以
- B. 不可以

<details>
<summary>答案</summary>

1. A。中间的 6 对上，保留外侧的 8 和 3。
2. C。5 行分别和一维向量做点积。
3. B。二维乘二维，保留外侧的 5 和 1。
4. B。4 不等于 5，第一节那句报错就是它。

</details>

## 讲评（11-24）

你交的是 1A、2C、3B、4B，全对。

这一节的几个知识点，其实都是你在第 39 课自己问出来的：先想起了「(3, 4) 只能乘 (4, N)」，再问「是不是 NumPy 自动转置了」，最后自己总结出「我们这里是用了二维乘一维」。最后那句话就是这一节的答案。

> 注意：交换顺序那个问题，GPT 当时先说了「可以交换顺序，结果完全相同」，后面才补充要转置。准确的说法是第四节：不转置就不能对调，会直接报错。
