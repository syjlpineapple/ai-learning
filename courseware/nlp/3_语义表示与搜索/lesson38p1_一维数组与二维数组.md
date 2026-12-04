---
kind: lesson
outline: [2, 2]
time: 15 分钟
uses: [一维数组, 二维数组, shape, ndim]
record:
  - text: 当时的代码 course39/numpy_study_1.py
    link: https://github.com/syjlpineapple/ai-learning/blob/main/nlp/course39/numpy_study_1.py
---

# NumPy 补充第 1 课：一维数组与二维数组

第 39 课写语义搜索代码时，你连着问了好几个形状问题，最后一个是「为什么 `query_embedding[0]` 是 `(6,)`，不是 `(,6)`」。接着你说：以前只学了数学里的矩阵乘法，到这里就有点理解不了。所以第 39 课先停一下，插进来 7 节很短的 NumPy 补充课，学完再回去。

今天的目标：**看到一个 NumPy 数组，能说出它有几维、每一维有多长。**

## 一、一维数组

```python
import numpy as np

A = np.array([1, 2, 3, 4, 5, 6])

print(A)
print(A.shape)
print(A.ndim)
```

```text
[1 2 3 4 5 6]
(6,)
1
```

- `shape`：数组的形状，每一维有多长
- `ndim`：数组有几维

`(6,)` 的意思是：一维数组，里面 6 个元素。它**不是 6 行，也不是 6 列**，一维数组根本没有行和列。

## 二、二维数组

把同样 6 个数字放进两层方括号：

```python
B = np.array([
    [1, 2, 3, 4, 5, 6]
])

print(B)
print(B.shape)
print(B.ndim)
```

```text
[[1 2 3 4 5 6]]
(1, 6)
2
```

形状变成了 `(1, 6)`：第一维 1 行，第二维 6 列。为什么是二维？因为有两层方括号：外层一维，内层一维。

```python
C = np.array([
    [1, 2, 3],
    [4, 5, 6]
])

print(C.shape, C.ndim)
```

```text
(2, 3) 2
```

这是一个 2 行 3 列的矩阵。三个数组放在一起：

| 数组 | shape | 意思 |
|---|---|---|
| `A` | `(6,)` | 一维，6 个元素 |
| `B` | `(1, 6)` | 二维，1 行 6 列 |
| `C` | `(2, 3)` | 二维，2 行 3 列 |

`A` 和 `B` 装的数字完全一样，数据结构却不同。这件事你在[预备课 2 第六节](../1_数学与文本向量化/lesson00_2_矩阵乘法.md)用 `(3,)`、`(1, 3)`、`(3, 1)` 比过一次，规则不变：数方括号有几层，最可靠的是直接查 `shape`。

## 三、为什么是 `(6,)`，不是 `(,6)`

`shape` 是一个 Python **元组**，每个位置记录一维的长度。`(1, 6)` 有两个位置，就是两维；`(6,)` 只有一个位置，就是一维。

那个逗号是 Python 的规定：只有一个元素的元组必须写成 `(6,)`。不写逗号，`(6)` 只是带括号的数字 6。`(,6)` 在 Python 里根本不合法，写出来直接报 `SyntaxError: invalid syntax`。

## 四、这和 NLP 有什么关系

第 39 课里，哪怕只编码一条查询，模型返回的也是二维数组：

```python
query_embedding = model.encode(
    ["送餐速度太慢了"],
    normalize_embeddings=True
)
print(query_embedding.shape)      # (1, 512)
print(query_embedding[0].shape)   # (512,)
```

`(1, 512)`：1 条文本，每条 512 个数字。`query_embedding[0]` 取出这一条，就成了一维的 `(512,)`。为什么取一下就少了一维，是下一节的内容。

## 五、动手练习

新建一个文件，运行：

```python
import numpy as np

A = np.array([10, 20, 30, 40])

B = np.array([
    [10, 20, 30, 40]
])

C = np.array([
    [10, 20],
    [30, 40]
])

print("A:", A.shape, A.ndim)
print("B:", B.shape, B.ndim)
print("C:", C.shape, C.ndim)
```

```text
A: (4,) 1
B: (1, 4) 2
C: (2, 2) 2
```

## 六、小测

**1.** `A = np.array([1, 2, 3])`，`A.shape` 是什么？

- A. `(1, 3)`
- B. `(3,)`
- C. `(3, 1)`

**2.** `B = np.array([[1, 2, 3]])`，`B.ndim` 是多少？

- A. 1
- B. 2
- C. 3

**3.** `C.shape = (5, 512)` 代表什么？

- A. 5 行 512 列
- B. 512 行 5 列
- C. 5 个数字

<details>
<summary>答案</summary>

1. B。一维数组只有一个维度，长度 3。
2. B。外层和内层两层方括号，两个维度。
3. A。在 NLP 里通常是 5 条文本，每条 512 维。

</details>

## 讲评（11-24）

你交的答案 1B、2B、3A，全对。`numpy_study_1.py` 里你把 A、B、C 三个例子都敲了一遍。

你那句「以前只学了数学中的矩阵的乘法，就有点理解不了」说到了点子上：**数学上会矩阵乘法，不等于会用 NumPy 的数组。** NumPy 多出了一维数组、索引会降维这些数学课里没有的东西，中间确实缺了一块。后面 6 节就把它补齐。
