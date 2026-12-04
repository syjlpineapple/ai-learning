---
kind: lesson
outline: [2, 2]
time: 45 分钟
uses: [requires_grad, "backward()", ".grad", 自动求导]
---

# 第 44 课（二）：自动求导

上一页说，Tensor 比 NumPy 多了一个本事：**自动算梯度**。

在[反向传播](./lesson43_5_反向传播.md)那一页，你用链式法则，一步一步手算出了小网络 9 个参数的梯度。这一页让 PyTorch 自动算一遍，再和你的手算对照。

先从最简单的一个参数开始。

## 1. 先回到第 15 课

[第 15 课](../1_数学与文本向量化/lesson15_连续训练10次.md)的模型只有一个参数 $w$：

$$
\hat y=w\times x,\qquad L=(\hat y-y)^2
$$

$x=2$，真实答案 $y=6$，$w$ 从 1 开始。

那时梯度公式是你自己推出来的：

$$
\frac{\partial L}{\partial w}=2x(wx-y)=2\times2\times(1\times2-6)=-16
$$

现在让 PyTorch 来算。

## 2. 三步让 PyTorch 算梯度

新建 `nlp/course44/course44_2.ipynb`：

```python
import torch

x = torch.tensor(2.0)
y = torch.tensor(6.0)
w = torch.tensor(1.0, requires_grad=True)

y_pred = w * x
loss = (y_pred - y) ** 2

print("loss:", loss)

loss.backward()

print("w.grad:", w.grad)
```

运行结果：

```text
loss: tensor(16., grad_fn=<PowBackward0>)
w.grad: tensor(-16.)
```

`w.grad` 是 -16，和手推的一样。

整个过程只有三步：

| 步骤 | 代码 | 作用 |
|---|---|---|
| 1 | `requires_grad=True` | 告诉 PyTorch：`w` 是要学的参数，要算它的梯度 |
| 2 | `loss.backward()` | 从 Loss 开始，做一次反向传播 |
| 3 | `w.grad` | 取出算好的梯度 |

### 第 1 步：requires_grad=True

`requires_grad` 的意思是「需要梯度」。

加了它，PyTorch 就会把 `w` 参与的每一步计算都记下来，后面才能往回算梯度。

`x` 和 `y` 是数据，不是要学的参数，所以不加。

`loss` 后面多了 `grad_fn=<PowBackward0>`，就是 PyTorch 记下来的东西：这个数是通过「乘方」（Pow）算出来的。下一页细讲。

### 第 2 步：backward()

`backward` 的意思是「往回」。

`loss.backward()` 做的，就是你在反向传播那一页手算的那件事：从 Loss 开始，用链式法则一层一层往回算，算出每个参数的梯度。

### 第 3 步：.grad

算出的梯度，存在参数的 `.grad` 里。

再看看 `x` 和 `w` 本身：

```python
print("x.grad:", x.grad)
print("w:", w)
```

运行结果：

```text
x.grad: None
w: tensor(1., requires_grad=True)
```

- `x.grad` 是 `None`：`x` 没有加 `requires_grad`，PyTorch 不算它的梯度
- `w` 还是 1：`backward()` **只算梯度，不改参数**。改参数是第 44 课（四）的事

### 整数不能求梯度

```python
torch.tensor(1, requires_grad=True)
```

运行结果：

```text
RuntimeError: Only Tensors of floating point and complex dtype can require gradients
```

意思是：只有小数（floating point）才能求梯度。上一页说过，参数要写成小数，这里又是一个原因。

## 3. 换成第 43 课的网络

现在把第 43 课那个小网络搬过来：输入「好吃」「太慢」两个数，隐藏层 2 个神经元，输出层 1 个神经元，一共 9 个参数。全部加上 `requires_grad=True`：

```python
W1 = torch.tensor([[2.0, -3.0], [1.0, 1.0]], requires_grad=True)
b1 = torch.tensor([0.5, 0.0], requires_grad=True)
W2 = torch.tensor([[1.0, -1.0]], requires_grad=True)
b2 = torch.tensor([0.5], requires_grad=True)

x = torch.tensor([1.0, 0.0])   # 很好吃
y = torch.tensor([1.0])

z = x @ W1.T + b1
h = torch.relu(z)
y_hat = h @ W2.T + b2
loss = ((y_hat - y) ** 2).mean()

print("loss:", loss)

loss.backward()

print("W1.grad:")
print(W1.grad)
print("b1.grad:", b1.grad)
print("W2.grad:", W2.grad)
print("b2.grad:", b2.grad)
```

前向传播的部分，和上一页用 PyTorch 写的一样，只是这次只送一条评论。`.mean()` 是取平均，这里只有一条评论，平均就是它自己。

运行结果：

```text
loss: tensor(1., grad_fn=<MeanBackward0>)
W1.grad:
tensor([[ 2.,  0.],
        [-2., -0.]])
b1.grad: tensor([ 2., -2.])
W2.grad: tensor([[5., 2.]])
b2.grad: tensor([2.])
```

`W1.grad` 第二行的 `-0.` 就是 0，是计算时带上的负号，不影响结果。

## 4. 和手算对照

手算时，我们给 9 个参数起过名字：隐藏层神经元 1 的权重 $w_{11}, w_{12}$、偏置 $b_1$；神经元 2 的权重 $w_{21}, w_{22}$、偏置 $b_2$；输出层的权重 $v_1, v_2$、偏置 $c$。按这些名字一个一个对：

| 参数 | 代码里 | 手算 | PyTorch |
|---|---|---:|---:|
| $w_{11}$ | `W1.grad[0, 0]` | 2 | 2 |
| $w_{12}$ | `W1.grad[0, 1]` | 0 | 0 |
| $w_{21}$ | `W1.grad[1, 0]` | -2 | -2 |
| $w_{22}$ | `W1.grad[1, 1]` | 0 | 0 |
| $b_1$ | `b1.grad[0]` | 2 | 2 |
| $b_2$ | `b1.grad[1]` | -2 | -2 |
| $v_1$ | `W2.grad[0, 0]` | 5 | 5 |
| $v_2$ | `W2.grad[0, 1]` | 2 | 2 |
| $c$ | `b2.grad[0]` | 2 | 2 |

**9 个全部一样。**

你写满一页纸算出来的东西，PyTorch 用一行 `loss.backward()` 就算完了。

而且它算的方法，和你手算的完全一样：从 Loss 开始，用链式法则往回走。只是它不会算错，也不怕参数多。

还有一点：每个参数的 `.grad`，形状都和参数本身一样。`W1` 是 2 行 2 列，`W1.grad` 也是 2 行 2 列，每个位置就是那个参数的梯度。反向传播那一页最后更新参数时，你手动把梯度排成的 `dW1 = [[2, 0], [-2, 0]]`，就是这个样子。

## 5. 小测

**1.** 下面哪个 Tensor 应该加 `requires_grad=True`？

- A. 输入的评论 `x`
- B. 真实答案 `y`
- C. 隐藏层的权重 `W1`

**2.** `loss.backward()` 做了什么？算完以后，参数的值变了吗？

**3.** 算好的梯度存在哪里？

**4.** `w = torch.tensor(3.0, requires_grad=True)`，`L = (w * 2 - 4) ** 2`，调用 `L.backward()` 以后，`w.grad` 是多少？先手算，再说结果。

**5.** `W2` 的形状是 `(1, 2)`，`W2.grad` 的形状是多少？

<details>
<summary>答案</summary>

1. C。只有要学的参数才需要梯度，输入和答案是数据。
2. 从 Loss 开始做反向传播，算出每个参数的梯度。参数的值没变，`backward()` 只算梯度。
3. 参数的 `.grad` 里，比如 `w.grad`、`W1.grad`。
4. 8。$\frac{\partial L}{\partial w}=2\times(2w-4)\times2=2\times(6-4)\times2=8$。
5. `(1, 2)`。梯度的形状和参数一样。

</details>

## 6. 今天的作业

在 `nlp/course44/course44_2.ipynb` 里：

1. 跑通第 2、3 节的代码
2. 把第 3 节的评论换成「太慢了」：$x=[0,\ 1]$，$y=0$。运行，把 9 个梯度和你手算的对照（[反向传播](./lesson43_5_反向传播.md)那一页的作业，就是手算这条评论的梯度）
3. 用小测第 4 题的式子写代码，验证你算的 `w.grad`

做完把代码、输出和小测答案发给我。

<details>
<summary>参考答案（做完再看）</summary>

**第 1 题**

输出和正文一样。

**第 2 题**

只改 `x` 和 `y` 两行：

```python
import torch

W1 = torch.tensor([[2.0, -3.0], [1.0, 1.0]], requires_grad=True)
b1 = torch.tensor([0.5, 0.0], requires_grad=True)
W2 = torch.tensor([[1.0, -1.0]], requires_grad=True)
b2 = torch.tensor([0.5], requires_grad=True)

x = torch.tensor([0.0, 1.0])   # 太慢了
y = torch.tensor([0.0])

z = x @ W1.T + b1
h = torch.relu(z)
y_hat = h @ W2.T + b2
loss = ((y_hat - y) ** 2).mean()

print("loss:", loss)

loss.backward()

print("W1.grad:")
print(W1.grad)
print("b1.grad:", b1.grad)
print("W2.grad:", W2.grad)
print("b2.grad:", b2.grad)
```

运行结果：

```text
loss: tensor(0.2500, grad_fn=<MeanBackward0>)
W1.grad:
tensor([[0., 0.],
        [0., 1.]])
b1.grad: tensor([0., 1.])
W2.grad: tensor([[ 0., -1.]])
b2.grad: tensor([-1.])
```

和手算对照：

| 参数 | $w_{11}$ | $w_{12}$ | $b_1$ | $w_{21}$ | $w_{22}$ | $b_2$ | $v_1$ | $v_2$ | $c$ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 手算 | 0 | 0 | 0 | 0 | 1 | 1 | 0 | -1 | -1 |
| PyTorch | 0 | 0 | 0 | 0 | 1 | 1 | 0 | -1 | -1 |

全部一样。神经元 1 被 ReLU 关掉，`W1.grad` 第一行和 `b1.grad[0]` 都是 0，PyTorch 也算出来了。

注意：第 2 题要**重新运行**创建参数的那几行，不能接着用第 3 节那组参数直接再 `backward()`，否则新的梯度会加到旧的梯度上。为什么会这样，下一页《梯度会累加》讲。

**第 3 题**

```python
w = torch.tensor(3.0, requires_grad=True)
L = (w * 2 - 4) ** 2
L.backward()
print(w.grad)
```

运行结果：

```text
tensor(8.)
```

</details>
