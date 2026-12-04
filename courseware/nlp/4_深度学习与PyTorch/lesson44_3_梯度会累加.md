---
kind: lesson
outline: [2, 2]
time: 40 分钟
uses: [计算图, grad_fn, 梯度累加, "grad.zero_()"]
---

# 第 44 课（三）：梯度会累加

上一页，`loss.backward()` 一行就算出了 9 个梯度。

这一页解决两个问题：

- PyTorch 是怎么知道要往回算哪些东西的？
- `backward()` 调用好几次，会发生什么？

第二个问题，是用 PyTorch 训练时**最容易犯的错**。

## 1. PyTorch 记下了什么？

上一页的 `loss` 后面跟着一个 `grad_fn=<PowBackward0>`。它到底记了什么？

还用第 15 课那个只有一个参数的模型：$\hat y=w\times x$，$L=(\hat y-y)^2$，$x=2$，$y=6$，$w$ 从 1 开始。上一页把 Loss 写成一行，这次拆成三步，每一步存一个变量，挨个看它们的 `grad_fn`：

新建 `nlp/course44/course44_3.ipynb`：

```python
import torch

x = torch.tensor(2.0)                      # 数据
y = torch.tensor(6.0)                      # 数据
w = torch.tensor(1.0, requires_grad=True)  # 参数

y_pred = w * x       # 第 1 步：乘法，1 × 2 = 2
diff = y_pred - y    # 第 2 步：减法，2 - 6 = -4
loss = diff ** 2     # 第 3 步：乘方，(-4)² = 16

print("w.grad_fn:", w.grad_fn)
print("y_pred.grad_fn:", y_pred.grad_fn)
print("diff.grad_fn:", diff.grad_fn)
print("loss.grad_fn:", loss.grad_fn)
print("x.grad_fn:", x.grad_fn)
```

运行结果：

```text
w.grad_fn: None
y_pred.grad_fn: <MulBackward0 object at 0x000002079BF00820>
diff.grad_fn: <SubBackward0 object at 0x00000207FB776B00>
loss.grad_fn: <PowBackward0 object at 0x00000207FB776BC0>
x.grad_fn: None
```

`0x...` 是内存地址，每次运行都不一样，不用管。看前面的名字：

| 变量 | 怎么算出来的 | `grad_fn` |
|---|---|---|
| `w` | 自己创建的 | `None` |
| `y_pred` | `w * x`，乘法 | `MulBackward0`（Mul = 乘） |
| `diff` | `y_pred - y`，减法 | `SubBackward0`（Sub = 减） |
| `loss` | `diff ** 2`，乘方 | `PowBackward0`（Pow = 乘方） |
| `x` | 自己创建的 | `None` |

每个算出来的 Tensor，都记着**它是怎么算出来的**。

把它们连起来，就是一张图：

![计算图：w 和 x 相乘得到 y_pred，y_pred 减 y 得到 diff，diff 乘方得到 loss；backward 从 loss 往回走到 w](./img/lesson44_3_graph.svg)

这张图叫**计算图**。

`loss.backward()` 就是从 `loss` 出发，沿着这张图往回走，每经过一步，就乘上这一步的变化率（链式法则），一直走到 `w`。

用这次的数走一遍：

| 往回走的一步 | 这一步是什么运算 | 变化率 | 乘到现在 |
|---|---|---:|---:|
| `loss` ← `diff` | `loss = diff ** 2` | $2\times\text{diff}=2\times(-4)=-8$ | -8 |
| `diff` ← `y_pred` | `diff = y_pred - y` | 1 | $-8\times1=-8$ |
| `y_pred` ← `w` | `y_pred = w * x` | $x=2$ | $-8\times2=-16$ |

走到 `w`，乘出来是 -16，就是上一页 `w.grad` 的 -16。每一步该乘什么，PyTorch 就是看 `grad_fn` 知道的：`PowBackward0` 知道乘方怎么求变化率，`MulBackward0` 知道乘法怎么求。

这和你在[反向传播](./lesson43_5_反向传播.md)那一页手算时的思路一样：先画出每个参数是怎么一步步影响 Loss 的，再从 Loss 往回算。只不过这次这张图是 PyTorch 在你写代码的时候，自动画出来的。

## 2. 同一个 Loss，不能 backward 两次

接着上面的代码：

```python
loss.backward()   # 第 1 次：正常
loss.backward()   # 第 2 次：同一个 loss 再来一次
```

第二次会报错：

```text
RuntimeError: Trying to backward through the graph a second time (or directly access saved tensors after they have already been freed)
```

意思是：计算图在第一次 `backward()` 以后就被释放了，没法再往回走第二次。

所以，**每次要算梯度，都要重新做一次前向传播，生成一张新的计算图。** 训练时每一轮都是这样做的。

## 3. 梯度会累加

现在每次都重新做前向传播，连续 3 次 `backward()`。`w` 一直不改，所以 3 次的 Loss 一样，梯度也应该一样，都是 -16。看看 `w.grad` 是不是这样：

```python
w = torch.tensor(1.0, requires_grad=True)   # 重新创建 w，让 .grad 从空的开始

for i in range(3):
    loss = (w * x - y) ** 2   # 每次重新前向传播，生成新的计算图（x、y 还是第 1 节的 2 和 6）
    loss.backward()           # 算梯度
    print(f"第 {i + 1} 次 backward 后，w.grad =", w.grad)
```

重新创建 `w`，是因为第 1、2 节的 `w` 已经 `backward()` 过一次，`.grad` 里存着 -16。

运行结果：

```text
第 1 次 backward 后，w.grad = tensor(-16.)
第 2 次 backward 后，w.grad = tensor(-32.)
第 3 次 backward 后，w.grad = tensor(-48.)
```

`w` 没变，`loss` 也没变，每次算出来的梯度都应该是 -16。

可 `w.grad` 却变成了 -16、-32、-48。

原因是：**`backward()` 不会覆盖 `.grad`，而是把新算出的梯度，加到原来的 `.grad` 上。**

| 第几次 | 这次算出的梯度 | `.grad` 里原来的值 | 加起来 |
|---:|---:|---:|---:|
| 1 | -16 | 没有 | -16 |
| 2 | -16 | -16 | -32 |
| 3 | -16 | -32 | -48 |

这叫**梯度累加**。

### 这会造成什么问题？

训练时每一轮都要 `backward()`。如果梯度一直累加，`.grad` 里就是**前面所有轮的梯度加在一起**，而不是这一轮的梯度。

用这样的梯度去更新参数，就错了。[optimizer 与训练循环](./lesson44_4_optimizer与训练循环.md)那一页会亲眼看到后果：忘了清零，Loss 降不下去。

## 4. 清零：grad.zero_()

解决办法：每次 `backward()` 之前（或者用完梯度以后），把 `.grad` 清成 0。

```python
w = torch.tensor(1.0, requires_grad=True)

for i in range(3):
    loss = (w * x - y) ** 2
    loss.backward()
    print(f"第 {i + 1} 次 backward 后，w.grad =", w.grad)
    w.grad.zero_()            # 用完梯度，清成 0，下一次 backward 从 0 开始加
```

和第 3 节的代码比，只多了最后一行。

运行结果：

```text
第 1 次 backward 后，w.grad = tensor(-16.)
第 2 次 backward 后，w.grad = tensor(-16.)
第 3 次 backward 后，w.grad = tensor(-16.)
```

每次都是 -16，对了。

`zero_()` 后面的下划线，在 PyTorch 里表示「**直接改这个 Tensor 本身**」，不生成新的。

**记住：每一轮训练，都要先清零梯度，再 backward。**

## 5. 为什么 PyTorch 要这样设计？

既然累加这么容易出错，为什么不直接覆盖？

因为有时候，你**就是想**把几次的梯度加起来。

比如用第 43 课的小网络，先算「很好吃」的梯度，再算「太慢了」的梯度，中间不清零。想验证的是：累加以后的 `.grad`，是不是正好等于两条评论各自的梯度相加。

网络和上一页《自动求导》第 3 节一样：

| 层 | 神经元 | 权重 | 偏置 | 代码里 |
|---|---|---|---:|---|
| 隐藏层 | 神经元 1 | 「好吃」乘 2，「太慢」乘 -3 | 0.5 | `W1[0]`、`b1[0]` |
| 隐藏层 | 神经元 2 | 「好吃」乘 1，「太慢」乘 1 | 0 | `W1[1]`、`b1[1]` |
| 输出层 | 输出神经元 | $h_1$ 乘 1，$h_2$ 乘 -1 | 0.5 | `W2[0]`、`b2[0]` |

隐藏层算完过 ReLU。两条评论：「很好吃」$x=[1,\ 0]$，$y=1$；「太慢了」$x=[0,\ 1]$，$y=0$。

```python
# ---------- 9 个参数 ----------
W1 = torch.tensor([[2.0, -3.0], [1.0, 1.0]], requires_grad=True)
b1 = torch.tensor([0.5, 0.0], requires_grad=True)
W2 = torch.tensor([[1.0, -1.0]], requires_grad=True)
b2 = torch.tensor([0.5], requires_grad=True)


# 前向传播：输入一条评论 x 和真实答案 y，返回这条评论的 Loss
def loss_of(x, y):
    z = x @ W1.T + b1
    h = torch.relu(z)
    y_hat = h @ W2.T + b2
    return ((y_hat - y) ** 2).mean()


# 第 1 条：很好吃，x=[1, 0]，y=1
loss1 = loss_of(torch.tensor([1.0, 0.0]), torch.tensor([1.0]))
loss1.backward()
print("只算「很好吃」后 W1.grad:")
print(W1.grad)

# 第 2 条：太慢了，x=[0, 1]，y=0。没有清零，新梯度会加到上面的梯度上
loss2 = loss_of(torch.tensor([0.0, 1.0]), torch.tensor([0.0]))
loss2.backward()
print("再算「太慢了」后 W1.grad:")
print(W1.grad)
print("b1.grad:", b1.grad)
print("W2.grad:", W2.grad)
print("b2.grad:", b2.grad)
```

这里把前向传播写成了一个函数 `loss_of`，输入一条评论，返回它的 Loss，免得写两遍。

运行结果：

```text
只算「很好吃」后 W1.grad:
tensor([[ 2.,  0.],
        [-2., -0.]])
再算「太慢了」后 W1.grad:
tensor([[ 2.,  0.],
        [-2.,  1.]])
b1.grad: tensor([ 2., -1.])
W2.grad: tensor([[5., 1.]])
b2.grad: tensor([1.])
```

两条评论各自的梯度，上一页《自动求导》都单独算过：「很好吃」是第 3 节的结果，「太慢了」是作业第 2 题的结果。抄在下面，和累加后的 `.grad` 对照（参数名和上一页一样：手算的 $b_1$、$b_2$ 是代码里的 `b1[0]`、`b1[1]`，$c$ 是代码里的 `b2`）：

| 参数 | 代码里 | 「很好吃」 | 「太慢了」 | 加起来 | PyTorch |
|---|---|---:|---:|---:|---:|
| $w_{11}$ | `W1.grad[0, 0]` | 2 | 0 | 2 | 2 |
| $w_{12}$ | `W1.grad[0, 1]` | 0 | 0 | 0 | 0 |
| $w_{21}$ | `W1.grad[1, 0]` | -2 | 0 | -2 | -2 |
| $w_{22}$ | `W1.grad[1, 1]` | 0 | 1 | 1 | 1 |
| $b_1$ | `b1.grad[0]` | 2 | 0 | 2 | 2 |
| $b_2$ | `b1.grad[1]` | -2 | 1 | -1 | -1 |
| $v_1$ | `W2.grad[0, 0]` | 5 | 0 | 5 | 5 |
| $v_2$ | `W2.grad[0, 1]` | 2 | -1 | 1 | 1 |
| $c$ | `b2.grad[0]` | 2 | -1 | 1 | 1 |

9 个全部对上。

累加以后，`.grad` 就是**两条评论的梯度之和**。一次照顾到两条评论，往对两条都好的方向调。

现在你只需要知道有这个用法。我们自己训练时，会像 [Tensor](./lesson44_1_Tensor.md) 那一页做前向传播时那样，把所有评论叠成一个矩阵 `X` 一起送进去，用 `.mean()` 算平均 Loss，一次 `backward()` 就照顾到了所有评论，用不着手动累加。所以**每一轮都清零**就行。

## 6. 小测

**1.** `a = torch.tensor(2.0, requires_grad=True)`，`b = a * 3`，`c = b + 1`。`b.grad_fn` 和 `c.grad_fn` 的名字分别是什么？`a.grad_fn` 是什么？

**2.** 什么叫计算图？`backward()` 和它是什么关系？

**3.** 同一个 `loss`，连续调用两次 `backward()` 会怎样？

**4.** 不清零，用同一个 `w` 重新算了 2 次 Loss、`backward()` 2 次，每次的梯度都是 -16。`w.grad` 是多少？

**5.** `zero_()` 后面的下划线表示什么？

<details>
<summary>答案</summary>

1. `MulBackward0` 和 `AddBackward0`。`a` 是自己创建的，`a.grad_fn` 是 `None`。
2. PyTorch 在计算时，把每一步「谁和谁、做了什么运算」记下来，连成的图就是计算图。`backward()` 沿着这张图从 Loss 往回走，用链式法则算梯度。
3. 第二次报错：计算图在第一次 `backward()` 后已经释放了。
4. -32。两次的梯度加在一起。
5. 直接修改这个 Tensor 本身。

</details>

## 7. 今天的作业

在 `nlp/course44/course44_3.ipynb` 里：

1. 跑通第 1、3、4 节的代码
2. 验证小测第 4 题：不清零，重新前向传播 2 次、`backward()` 2 次，打印 `w.grad`
3. 验证小测第 1 题：打印 `a.grad_fn`、`b.grad_fn`、`c.grad_fn`

做完把代码、输出和小测答案发给我。

<details>
<summary>参考答案（做完再看）</summary>

**第 1 题**

输出和正文一样（`grad_fn` 后面的内存地址会不一样）。

**第 2 题**

```python
import torch

x = torch.tensor(2.0)
y = torch.tensor(6.0)
w = torch.tensor(1.0, requires_grad=True)

for i in range(2):
    loss = (w * x - y) ** 2
    loss.backward()

print(w.grad)
```

运行结果：

```text
tensor(-32.)
```

**第 3 题**

```python
a = torch.tensor(2.0, requires_grad=True)
b = a * 3
c = b + 1

print("a.grad_fn:", a.grad_fn)
print("b.grad_fn:", b.grad_fn)
print("c.grad_fn:", c.grad_fn)
```

运行结果（内存地址每次不一样）：

```text
a.grad_fn: None
b.grad_fn: <MulBackward0 object at 0x...>
c.grad_fn: <AddBackward0 object at 0x...>
```

</details>
