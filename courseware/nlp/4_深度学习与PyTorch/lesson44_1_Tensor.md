---
kind: lesson
outline: [2, 2]
time: 40 分钟
uses: [Tensor, dtype, float32, ".item()", NumPy 与 Tensor 互转]
---

# 第 44 课（一）：Tensor

第 43 课，你用纸笔和 NumPy 搞懂了神经网络怎么算：前向传播算出 Loss，反向传播算出每个参数的梯度。

但在[反向传播](./lesson43_5_反向传播.md)那一页你也看到了：只有 9 个参数，手算梯度就要写满一页纸。真实的网络有几百万个参数，不可能手算。

从这一课开始，用 **PyTorch** 来做这些事。它最重要的本事是：**自动算梯度**。

这一页先学 PyTorch 存数据用的东西：**Tensor**。

## 1. Tensor 是什么？

Tensor（张量）是 PyTorch 里存数据的格式。

你可以先把它理解成：**和 NumPy 数组几乎一样的东西，多了自动求导的本事。**

项目的 `.venv` 里已经装好了 PyTorch，不用再装。新建 `nlp/course44/course44_1.ipynb`：

```python
import numpy as np
import torch

a = np.array([1, 0])
t = torch.tensor([1, 0])

print("NumPy:", a)
print("PyTorch:", t)
```

运行结果：

```text
NumPy: [1 0]
PyTorch: tensor([1, 0])
```

写法几乎一样：

| NumPy | PyTorch |
|---|---|
| `import numpy as np` | `import torch` |
| `np.array([1, 0])` | `torch.tensor([1, 0])` |

## 2. 形状和取值

和 NumPy 一样，用 `.shape` 看形状，用 `.ndim` 看维度，用下标取值：

```python
W1 = torch.tensor([[2.0, -3.0], [1.0, 1.0]])

print("shape:", W1.shape)
print("ndim:", W1.ndim)
print("第 1 行:", W1[0])
print("第 1 行第 2 个:", W1[0, 1])
print(".item():", W1[0, 1].item())
```

运行结果：

```text
shape: torch.Size([2, 2])
ndim: 2
第 1 行: tensor([ 2., -3.])
第 1 行第 2 个: tensor(-3.)
.item(): -3.0
```

这里：

- `torch.Size([2, 2])` 就是 PyTorch 写形状的方式，意思和 NumPy 的 `(2, 2)` 一样
- `W1[0, 1]` 取出来的还是一个 Tensor，只是里面只有一个数
- `.item()` 把这个只有一个数的 Tensor，变成普通的 Python 数字。反向传播那一页用 NumPy 算 Loss 时也用过

这个 `W1`，就是第 43 课隐藏层的权重。

## 3. 数据类型：整数和小数

这是 PyTorch 和 NumPy 用起来最不一样的地方，也是最容易报错的地方。

```python
t1 = torch.tensor([1, 0])
t2 = torch.tensor([1.0, 0.0])

print("t1:", t1, t1.dtype)
print("t2:", t2, t2.dtype)
```

运行结果：

```text
t1: tensor([1, 0]) torch.int64
t2: tensor([1., 0.]) torch.float32
```

`.dtype` 是数据类型：

| 写法 | 数据类型 | 意思 |
|---|---|---|
| `[1, 0]` | `torch.int64` | 整数 |
| `[1.0, 0.0]` | `torch.float32` | 小数 |

只差一个小数点，类型就不一样了。

### 类型不一样，就不能相乘

把整数的输入，和小数的权重相乘：

```python
torch.tensor([1, 0]) @ W1.T
```

运行结果：

```text
RuntimeError: expected m1 and m2 to have the same dtype, but got: __int64 != float
```

意思是：两个矩阵的类型要一样，可一个是整数（int64），一个是小数（float）。

NumPy 会自动帮你转换，PyTorch 不会。

**记住：在 PyTorch 里，输入和参数都写成小数，比如 `1.0`、`0.0`。** 神经网络里的参数要一点一点地调整，本来就必须是小数。

## 4. 用 Tensor 做一次前向传播

[前向传播](./lesson43_4_前向传播.md)那一页，你用 NumPy 把 3 条评论送进小网络，算出了平均 Loss 1.167。现在用 PyTorch 再写一遍：

```python
W1 = torch.tensor([[2.0, -3.0], [1.0, 1.0]])
b1 = torch.tensor([0.5, 0.0])
W2 = torch.tensor([[1.0, -1.0]])
b2 = torch.tensor([0.5])

X = torch.tensor([
    [1.0, 0.0],   # 很好吃
    [0.0, 1.0],   # 太慢了
    [1.0, 1.0],   # 好吃但是太慢
])
y = torch.tensor([[1.0], [0.0], [0.0]])

Z1 = X @ W1.T + b1
H = torch.relu(Z1)
y_hat = H @ W2.T + b2
losses = (y_hat - y) ** 2

print("Z1:")
print(Z1)
print("H:")
print(H)
print("y_hat:")
print(y_hat)
print("平均 Loss:", losses.mean())
print("平均 Loss（数字）:", losses.mean().item())
```

运行结果：

```text
Z1:
tensor([[ 2.5000,  1.0000],
        [-2.5000,  1.0000],
        [-0.5000,  2.0000]])
H:
tensor([[2.5000, 1.0000],
        [0.0000, 1.0000],
        [0.0000, 2.0000]])
y_hat:
tensor([[ 2.0000],
        [-0.5000],
        [-1.5000]])
平均 Loss: tensor(1.1667)
平均 Loss（数字）: 1.1666666269302368
```

和当时用 NumPy 算的一模一样。

和 NumPy 版比，只改了两处：

| NumPy | PyTorch |
|---|---|
| `np.array(...)` | `torch.tensor(...)` |
| `np.maximum(0, Z1)` | `torch.relu(Z1)` |

`@`、`.T`、`+`、`**`、`.mean()` 的用法完全一样。

最后一行是 `1.1666666269302368`，而 NumPy 是 `1.1666666666666667`。差在最后几位，是因为 PyTorch 默认用 `float32`，比 NumPy 默认的 `float64` 存的位数少。对神经网络来说，这点误差没有影响。

## 5. 和 NumPy 互相转换

有时候数据是 NumPy 数组（比如第 39 课 bge 算出的向量），要转成 Tensor；有时候要反过来。

```python
arr = np.array([[1.0, 2.0], [3.0, 4.0]])

t = torch.tensor(arr)
print(t, t.dtype)

back = t.numpy()
print(back, type(back))

t32 = torch.tensor(arr, dtype=torch.float32)
print(t32.dtype)
```

运行结果：

```text
tensor([[1., 2.],
        [3., 4.]], dtype=torch.float64) torch.float64
[[1. 2.]
 [3. 4.]] <class 'numpy.ndarray'>
torch.float32
```

这里：

- `torch.tensor(数组)`：NumPy 数组变成 Tensor
- `.numpy()`：Tensor 变回 NumPy 数组
- NumPy 的小数默认是 `float64`，转过来也是 `float64`。神经网络一般用 `float32`，可以加上 `dtype=torch.float32`

## 6. 那 Tensor 比 NumPy 多了什么？

| | NumPy 数组 | PyTorch Tensor |
|---|---|---|
| 存数据、做矩阵运算 | 可以 | 可以 |
| 自动算梯度 | 不行 | **可以** |
| 用显卡（GPU）加速 | 不行 | 可以 |

第一行它们一样，所以这一页的内容你学起来应该很熟悉。

真正的区别在第二行：**自动算梯度**。这是下一页的内容。

## 7. 小测

**1.** `torch.tensor([[1, 2, 3], [4, 5, 6]])` 的 `shape` 和 `ndim` 是多少？

**2.** `torch.tensor([3, 4])` 和 `torch.tensor([3.0, 4])` 的 `dtype` 分别是什么？

**3.** 看到报错 `expected m1 and m2 to have the same dtype`，最可能的原因是什么？怎么改？

**4.** `torch.relu(torch.tensor([-1.0, 2.0, 0.0]))` 的结果是什么？

**5.** `t = torch.tensor(5.0)`，怎么把它变成普通的 Python 数字 `5.0`？

<details>
<summary>答案</summary>

1. `torch.Size([2, 3])`，`ndim` 是 2。
2. `torch.int64` 和 `torch.float32`。只要有一个是小数，整个 Tensor 就是小数类型。
3. 两个相乘的 Tensor，一个是整数、一个是小数。把整数的那个写成小数，比如 `[1, 0]` 改成 `[1.0, 0.0]`。
4. `tensor([0., 2., 0.])`。
5. `t.item()`。

</details>

## 8. 今天的作业

在 `nlp/course44/course44_1.ipynb` 里：

1. 跑通第 2～5 节的代码
2. [一层神经元](./lesson43_2_一层神经元.md)那一页的作业：看「好吃」「太慢」「便宜」三个词、一层 3 个神经元，算 3 条评论的分数。改用 PyTorch 写一遍
3. [前向传播](./lesson43_4_前向传播.md)那一页的作业：小网络加上「一般」这条评论，一共 4 条，算平均 Loss。改用 PyTorch 写一遍

做完把代码、输出和小测答案发给我。

<details>
<summary>参考答案（做完再看）</summary>

**第 1 题**

输出和正文一样。

**第 2 题**

```python
import torch

W = torch.tensor([
    [1.5, -2, 0.5],   # 神经元 1
    [0, 1, 1],        # 神经元 2
    [1, 0, -1],       # 神经元 3
])
b = torch.tensor([-0.5, 0, 0])

X = torch.tensor([
    [1.0, 0, 0],   # 好吃
    [1, 1, 1],     # 好吃又便宜，就是太慢
    [0, 0, 1],     # 便宜
])

print(W.dtype, X.dtype)
print(X @ W.T + b)
```

运行结果：

```text
torch.float32 torch.float32
tensor([[ 1.0000,  0.0000,  1.0000],
        [-0.5000,  2.0000,  0.0000],
        [ 0.0000,  1.0000, -1.0000]])
```

和当时用 NumPy 算的一样。

注意 `X` 的第一个数写成了 `1.0`：只要有一个小数，整个 Tensor 就是 `float32`，不会报类型错误。`W` 里有 `1.5`，`b` 里有 `-0.5`，所以本来就是小数。

**第 3 题**

```python
import torch

W1 = torch.tensor([[2.0, -3.0], [1.0, 1.0]])
b1 = torch.tensor([0.5, 0.0])
W2 = torch.tensor([[1.0, -1.0]])
b2 = torch.tensor([0.5])

X = torch.tensor([
    [1.0, 0.0],   # 很好吃
    [0.0, 1.0],   # 太慢了
    [1.0, 1.0],   # 好吃但是太慢
    [0.0, 0.0],   # 一般
])
y = torch.tensor([[1.0], [0.0], [0.0], [1.0]])

y_hat = torch.relu(X @ W1.T + b1) @ W2.T + b2
print(y_hat)
print(((y_hat - y) ** 2).mean().item())
```

运行结果：

```text
tensor([[ 2.0000],
        [-0.5000],
        [-1.5000],
        [ 1.0000]])
0.875
```

和当时用 NumPy 算的一样，平均 Loss 都是 0.875。

</details>
