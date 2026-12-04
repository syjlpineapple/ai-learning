---
kind: lesson
outline: [2, 2]
time: 15 分钟
uses: [reshape, "-1 自动推算", 元素总数不变]
record:
  - text: 当时的代码 course39/numpy_study_3.py
    link: https://github.com/syjlpineapple/ai-learning/blob/main/nlp/course39/numpy_study_3.py
---

# NumPy 补充第 3 课：reshape() 改变数组形状

上一节学了「取一行会少一维」。反过来，想把一维数组变成二维，或者把一个形状换成另一个形状，就用 `reshape()`。它在 NLP 和深度学习里很常见。

## 一、把一维变成二维

```python
import numpy as np

A = np.array([1, 2, 3, 4, 5, 6])
print(A.shape)

B = A.reshape(2, 3)
print(B)
print(B.shape)
```

```text
(6,)
[[1 2 3]
 [4 5 6]]
(2, 3)
```

6 个数字一个没变，只是按顺序重新排成了 2 行 3 列。

## 二、规则：元素总数不能变

```python
A.reshape(2, 3)   # 可以，2×3=6
A.reshape(3, 2)   # 可以，3×2=6
A.reshape(6, 1)   # 可以，6×1=6
A.reshape(2, 4)   # 不行
```

最后一行报错：

```text
ValueError: cannot reshape array of size 6 into shape (2,4)
```

原来只有 6 个元素，2 行 4 列需要 8 个，凑不出来。

## 三、`-1`：让 NumPy 自己算

```python
print(A.reshape(2, -1).shape)
print(A.reshape(3, -1).shape)
```

```text
(2, 3)
(3, 2)
```

`-1` 的意思是：这一维有多长，你按总数帮我算。6 个元素分 2 行，每行自然是 3 个。

两个最常用的写法，正好接上第 1 节的 `(6,)`、`(1, 6)`、`(6, 1)`：

```python
print(A.reshape(1, -1).shape)   # 变成 1 行
print(A.reshape(-1, 1).shape)   # 变成 1 列
```

```text
(1, 6)
(6, 1)
```

第 41 课会碰到一个报错：模型返回了一维的 `(512,)`，而 FAISS 要二维的 `(1, 512)`。`reshape(1, -1)` 就是解法之一。

## 四、动手练习

```python
import numpy as np

A = np.array([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12])

B = A.reshape(3, 4)
print(B)
print(B.shape)

C = A.reshape(4, -1)
print(C.shape)
```

```text
[[ 1  2  3  4]
 [ 5  6  7  8]
 [ 9 10 11 12]]
(3, 4)
(4, 3)
```

## 五、小测

**1.** `A` 有 12 个元素，`A.reshape(3, 4)` 的形状是什么？

- A. `(3, 4)`
- B. `(4, 3)`
- C. `(3, 12)`

**2.** `A` 有 12 个元素，`A.reshape(2, -1)` 的形状是什么？

- A. `(2, 4)`
- B. `(2, 6)`
- C. `(2, 12)`

**3.** `A` 有 12 个元素，`A.reshape(5, 3)` 行不行？

- A. 可以
- B. 不可以

<details>
<summary>答案</summary>

1. A。3 行 4 列，正好 12 个。
2. B。$12\div2=6$。
3. B。$5\times3=15$，和 12 对不上，会报 `ValueError: cannot reshape array of size 12 into shape (5,3)`。

</details>

## 讲评（11-24）

你交的是 1A、2B、3B，全对，`reshape` 最要紧的两条规则（元素总数不变、`-1` 自动推算）都掌握了。

`numpy_study_3.py` 里你把四种 `reshape` 写进了注释，最后一行 `A.reshape(2, -1)` 没有 `print`，所以运行时看不到它的结果。想看就包一层 `print(...)`。
