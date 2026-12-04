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

上一页的 `loss` 后面跟着一个 `grad_fn=<PowBackward0>`。我们把第 15 课的计算拆开，每一步都看一看：

新建 `nlp/course44/course44_3.ipynb`：

```python
import torch

x = torch.tensor(2.0)
y = torch.tensor(6.0)
w = torch.tensor(1.0, requires_grad=True)

y_pred = w * x
diff = y_pred - y
loss = diff ** 2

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

这和你在[反向传播](./lesson43_5_反向传播.md)那一页手算时的思路一样：先画出每个参数是怎么一步步影响 Loss 的，再从 Loss 往回算。只不过这次这张图是 PyTorch 在你写代码的时候，自动画出来的。

## 2. 同一个 Loss，不能 backward 两次

接着上面的代码：

```python
loss.backward()
loss.backward()
```

第二次会报错：

```text
RuntimeError: Trying to backward through the graph a second time (or directly access saved tensors after they have already been freed)
```

意思是：计算图在第一次 `backward()` 以后就被释放了，没法再往回走第二次。

所以，**每次要算梯度，都要重新做一次前向传播，生成一张新的计算图。** 训练时每一轮都是这样做的。

## 3. 梯度会累加

现在每次都重新做前向传播，连续 3 次 `backward()`：

```python
w = torch.tensor(1.0, requires_grad=True)

for i in range(3):
    loss = (w * x - y) ** 2
    loss.backward()
    print(f"第 {i + 1} 次 backward 后，w.grad =", w.grad)
```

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

用这样的梯度去更新参数，就错了。第 44 课（四）会亲眼看到后果。

## 4. 清零：grad.zero_()

解决办法：每次 `backward()` 之前（或者用完梯度以后），把 `.grad` 清成 0。

```python
w = torch.tensor(1.0, requires_grad=True)

for i in range(3):
    loss = (w * x - y) ** 2
    loss.backward()
    print(f"第 {i + 1} 次 backward 后，w.grad =", w.grad)
    w.grad.zero_()
```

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

比如用第 43 课的网络，先算「很好吃」的梯度，再算「太慢了」的梯度，不清零：

```python
W1 = torch.tensor([[2.0, -3.0], [1.0, 1.0]], requires_grad=True)
b1 = torch.tensor([0.5, 0.0], requires_grad=True)
W2 = torch.tensor([[1.0, -1.0]], requires_grad=True)
b2 = torch.tensor([0.5], requires_grad=True)


def loss_of(x, y):
    z = x @ W1.T + b1
    h = torch.relu(z)
    y_hat = h @ W2.T + b2
    return ((y_hat - y) ** 2).mean()


loss1 = loss_of(torch.tensor([1.0, 0.0]), torch.tensor([1.0]))   # 很好吃
loss1.backward()
print("只算「很好吃」后 W1.grad:")
print(W1.grad)

loss2 = loss_of(torch.tensor([0.0, 1.0]), torch.tensor([0.0]))   # 太慢了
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

对照上一页，两条评论各自的梯度：

| 参数 | 「很好吃」 | 「太慢了」 | 加起来 | PyTorch |
|---|---:|---:|---:|---:|
| $w_{11}$ | 2 | 0 | 2 | 2 |
| $w_{22}$ | 0 | 1 | 1 | 1 |
| $b_2$ | -2 | 1 | -1 | -1 |
| $v_2$ | 2 | -1 | 1 | 1 |
| $c$ | 2 | -1 | 1 | 1 |

（只列了几个，其他的你可以自己对。）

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
