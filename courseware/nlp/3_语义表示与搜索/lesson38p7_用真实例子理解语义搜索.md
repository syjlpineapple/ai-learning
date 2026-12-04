---
kind: lesson
outline: [2, 2]
time: 20 分钟
uses: [L2 归一化, 点积与余弦相似度, np.argsort, 语义搜索的形状]
record:
  - text: 当时的代码 course39/
    link: https://github.com/syjlpineapple/ai-learning/tree/main/nlp/course39
---

# NumPy 补充第 7 课：用真实例子理解语义搜索

最后一节，把前六节串成第 39 课的语义搜索。先不用 512 维，用 6 维模拟 Embedding。

## 一、5 条评论，1 条查询

```python
import numpy as np

reviews_embedding = np.array([
    [0.1, 0.2, 0.3, 0.4, 0.5, 0.6],
    [0.2, 0.3, 0.4, 0.5, 0.6, 0.7],
    [0.3, 0.4, 0.5, 0.6, 0.7, 0.8],
    [0.4, 0.5, 0.6, 0.7, 0.8, 0.9],
    [0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
])

query_embedding = np.array([
    [0.1, 0.2, 0.3, 0.4, 0.5, 0.6]
])

print(reviews_embedding.shape)
print(query_embedding.shape)

query = query_embedding[0]
print(query.shape)
```

```text
(5, 6)
(1, 6)
(6,)
```

5 条评论每条 6 个数；1 条查询是二维的 `(1, 6)`，取 `[0]` 以后变成一维的 `(6,)`（第 2 节）。

## 二、一次算出 5 个分数

```python
similarity_scores = np.dot(reviews_embedding, query)

print(similarity_scores)
print(similarity_scores.shape)
```

```text
[0.91 1.12 1.33 1.54 1.75]
(5,)
```

`(5, 6) @ (6,) = (5,)`：每条评论和查询做一次点积，一条一个分数（第 5、6 节）。

## 三、找出最相似的评论

```python
top_indices = np.argsort(similarity_scores)[::-1][:5]
print(top_indices)
```

```text
[4 3 2 1 0]
```

`argsort` 返回的是「按分数从小到大的**下标**」，`[::-1]` 倒过来变成从大到小，`[:5]` 取前 5 个。分数最高的是评论 4（1.75），所以它排第一。

等一下。查询向量 `[0.1, 0.2, ..., 0.6]` 和评论 0 **一模一样**，最该排第一的是评论 0，它却排在最后。问题出在哪？

## 四、点积什么时候才等于余弦相似度

你问过：「两个向量的余弦相似度，就是两个向量的点积吗？」**不完全是。** 回到第 18 课的公式：

$$
\cos\theta=\frac{A\cdot B}{\|A\|\,\|B\|}
$$

余弦相似度是点积**再除以两个向量的长度**。看一个例子：$A=[3,4]$，$B=[6,8]$，方向完全相同，$B$ 只是长了一倍。

- 点积：$3\times6+4\times8=50$
- 长度：$\|A\|=5$，$\|B\|=10$
- 余弦相似度：$50\div(5\times10)=1$

点积 50 里混进了「长度」的影响。如果先把两个向量都缩成长度 1（这叫 **L2 归一化**），$A$ 和 $B$ 都变成 $[0.6, 0.8]$，点积就是 $0.36+0.64=1$，正好等于余弦相似度。

**记住：两个向量都归一化以后，点积 = 余弦相似度；没归一化，两者一般不相等。**

现在回头看第三节。那 5 条模拟评论**没有归一化**，后面的评论数字更大、向量更长，点积就跟着变大。真算一下余弦相似度：

```python
norms = np.linalg.norm(reviews_embedding, axis=1) * np.linalg.norm(query)
cos = similarity_scores / norms

print(np.round(cos, 4))
print(np.argsort(cos)[::-1])
```

```text
[1.     0.9958 0.9883 0.9807 0.9737]
[0 1 2 3 4]
```

按余弦相似度，评论 0 是 1.0，排第一，顺序整个反了过来。

> 注意：这就是第 39 课生成向量时写 `normalize_embeddings=True` 的原因。没有归一化就直接拿点积排序，长的向量会占便宜，排序可能完全不对。

<details>
<summary>实测细节</summary>

我顺手查了第 39 课用的 `BAAI/bge-small-zh-v1.5`：它在 sentence-transformers 里的结构最后一层就是 `Normalize`，不写 `normalize_embeddings=True`，输出的向量长度也已经是 1（第 38 课那 4 句实测 0.99999994 到 1.0，差的只是浮点误差）。所以对这个模型，那个参数其实是重复的。但别的模型不一定自带归一化，写上它是个好习惯。

</details>

## 五、`np.dot` 能换成 `@` 吗

你最后问的。可以，这里两种写法完全等价：

```python
similarity_scores = np.dot(reviews_embedding, query)
similarity_scores = reviews_embedding @ query
```

两行都得到 `[0.91 1.12 1.33 1.54 1.75]`。以后遇到矩阵乘法，优先用 `@`，一眼就能看出是矩阵运算。

## 六、小测

**1.** `reviews_embedding.shape` 是什么？

- A. `(5, 6)`
- B. `(6, 5)`
- C. `(5,)`

**2.** `query_embedding[0].shape` 是什么？

- A. `(1, 6)`
- B. `(6,)`
- C. `(6, 1)`

**3.** `similarity_scores.shape` 是什么？

- A. `(5, 6)`
- B. `(6,)`
- C. `(5,)`

**4.** 想直接用点积当余弦相似度，需要满足什么条件？

- A. 两个向量都经过 L2 归一化
- B. 两个向量都必须是二维
- C. 两个向量的元素都大于 0

<details>
<summary>答案</summary>

1. A。
2. B。
3. C。
4. A。第四节的例子说明了，没归一化时连排序都会错。

</details>

## 讲评（11-24）

这一节你没有单独交答案，问了「`dot` 是不是也可以换成 `@`」，第五节就是回答。

接着你问：「现在是不是可以回到原始课程了，还有没有其他的 NumPy 要学习？」可以回去了。这 7 节已经覆盖了语义搜索要用的全部 NumPy：一维和二维、`shape` 和 `ndim`、索引和切片、`reshape`、`.T`、`*` / `np.dot` / `@`、形状规则、`argsort`。其他函数（`np.mean`、`np.where`、`np.save` 这些）等真正用到时再补。

下一课回到第 39 课，用 11987 条真实评论做语义搜索。
