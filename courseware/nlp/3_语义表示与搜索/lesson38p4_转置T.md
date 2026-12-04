---
kind: lesson
outline: [2, 2]
time: 15 分钟
uses: [转置, .T, 行向量与列向量]
record:
  - text: 当时的代码 course39/numpy_study_4.py
    link: https://github.com/syjlpineapple/ai-learning/blob/main/nlp/course39/numpy_study_4.py
---

# NumPy 补充第 4 课：转置 .T

你之前问过：语义搜索的代码里，NumPy 是不是「自动做了转置」？要回答这个问题，先得知道转置是什么。

## 一、什么是转置

转置就是**把矩阵的行和列交换**：第 1 行变成第 1 列，第 2 行变成第 2 列。

$$
A=
\begin{bmatrix}
1&2&3\\
4&5&6
\end{bmatrix}
\qquad
A^T=
\begin{bmatrix}
1&4\\
2&5\\
3&6
\end{bmatrix}
$$

原来 2 行 3 列，转置后 3 行 2 列。

## 二、用 Python 运行

```python
import numpy as np

A = np.array([
    [1, 2, 3],
    [4, 5, 6]
])

print(A.T)
print(A.T.shape)
```

```text
[[1 4]
 [2 5]
 [3 6]]
(3, 2)
```

`.T` 不是函数，后面不加括号，它是数组自带的一个属性。

## 三、回到 Embedding

查询向量 `query_embedding` 的形状是 `(1, 512)`，1 行 512 列。`query_embedding.T` 的形状就是 `(512, 1)`，512 行 1 列。

一行的叫**行向量**，一列的叫**列向量**。数学书上的矩阵乘法写成 $(5\times512)(512\times1)$，用的就是列向量。

## 四、一维数组转置，形状不变

```python
A = np.array([1, 2, 3, 4, 5, 6])
print(A.T.shape)

B = np.array([[1, 2, 3, 4, 5, 6]])
print(B.T.shape)
```

```text
(6,)
(6, 1)
```

一维数组没有行和列，没有东西可以交换，`.T` 对它不起作用。只有二维的 `(1, 6)` 转置后才真正变成 `(6, 1)`。

记住：**`.T` 不会把一维数组变成二维。** 想要列向量，用上一节的 `reshape(-1, 1)`。`(n,)` 和 `(n, 1)` 在运算里有什么不同，[预备课 2 第五节](../1_数学与文本向量化/lesson00_2_矩阵乘法.md)讲过。

## 五、动手练习

```python
import numpy as np

A = np.array([
    [1, 2, 3, 4],
    [5, 6, 7, 8]
])

B = np.array([1, 2, 3, 4])

C = np.array([
    [1, 2, 3, 4]
])

print("A.T:", A.T.shape)
print("B.T:", B.T.shape)
print("C.T:", C.T.shape)
```

```text
A.T: (4, 2)
B.T: (4,)
C.T: (4, 1)
```

## 六、小测

**1.** `A.shape = (2, 4)`，`A.T.shape` 是多少？

- A. `(2, 4)`
- B. `(4, 2)`
- C. `(4,)`

**2.** `B.shape = (6,)`，`B.T.shape` 是多少？

- A. `(1, 6)`
- B. `(6, 1)`
- C. `(6,)`

**3.** `C.shape = (1, 6)`，`C.T.shape` 是多少？

- A. `(6, 1)`
- B. `(1, 6)`
- C. `(6,)`

<details>
<summary>答案</summary>

1. B。二维数组转置，行数和列数交换。
2. C。一维数组没有行列之分，转置不改变形状。
3. A。1 行 6 列的行向量，转置后是 6 行 1 列的列向量。

</details>

## 讲评（11-24）

你交的是 1B、2C、3A，全对。第 2 题最容易错，很多人会以为一维转置后变成 `(6, 1)`，你没有掉进去。

`numpy_study_4.py` 里你专门写了一段注释：「一维数组转置不会改变形状」，还用 `B` 打印验证了 `(6,)` 和 `(6,)`。把容易错的结论亲手跑一遍，是对的。
