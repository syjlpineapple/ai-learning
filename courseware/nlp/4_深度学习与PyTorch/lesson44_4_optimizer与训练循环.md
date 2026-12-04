---
kind: lesson
outline: [2, 2]
time: 50 分钟
uses: [optimizer, SGD, "step()", "zero_grad()", 训练循环]
---

# 第 44 课（四）：optimizer 与训练循环

这个阶段的第一页[这个阶段要做什么](./lesson42_1_这个阶段要做什么.md)讲过，训练的每一轮做五件事：

| 步骤 | 做什么 | 在 PyTorch 里怎么写 |
|---|---|---|
| ① | 前向传播，算出预测 | 用 Tensor 写 `X @ W1.T + b1` 这些，前两页已经会了 |
| ② | 算 Loss | `((y_hat - y) ** 2).mean()`，已经会了 |
| ③ | 反向传播，算出梯度 | `loss.backward()`，已经会了 |
| ④ | 用梯度更新参数 | **这一页** |
| ⑤ | 回到 ①，重复 | **这一页** |

还有上一页学的：梯度会累加，所以每一轮都要先**清零梯度**。

这一页补上最后两步，写出一个完整的训练循环。

## 1. optimizer 是什么？

更新参数的公式，你在第 8 课就学过：

$$
\text{新参数}=\text{旧参数}-\text{学习率}\times\text{梯度}
$$

一个参数，自己写一行就行。可第 43 课的网络有 9 个参数，真实的网络有几百万个，一个一个写太麻烦。

PyTorch 提供了一个工具，专门做这件事，叫 **optimizer（优化器）**。

**你把参数交给它，它负责两件事：按公式更新这些参数，以及把它们的梯度清零。**

## 2. 创建一个 optimizer

新建 `nlp/course44/course44_4.ipynb`，还是第 15 课的例子：模型 $\hat y=w\times x$，Loss $L=(\hat y-y)^2$，$x=2$，真实答案 $y=6$，$w$ 从 1 开始。正确的 $w$ 是 3，因为 $3\times2=6$。

```python
import torch

x = torch.tensor(2.0)                      # 数据
y = torch.tensor(6.0)                      # 真实答案
w = torch.tensor(1.0, requires_grad=True)  # 要学的参数

optimizer = torch.optim.SGD([w], lr=0.1)   # 交给优化器：管 w，学习率 0.1
```

这里：

- `torch.optim.SGD`：最基本的一种优化器，做的就是上面那个公式。SGD 是「随机梯度下降」的英文缩写，「随机」的意思第 46 课讲，现在把它当成**梯度下降**就行
- `[w]`：交给它管的参数，放在一个列表里
- `lr=0.1`：学习率（learning rate）

创建以后，它什么也没做，只是记住了：要管的是 `w`，学习率是 0.1。

## 3. step()：更新参数

先算出梯度，再让优化器更新：

```python
loss = (w * x - y) ** 2    # 前向传播，算 Loss
loss.backward()            # 反向传播，梯度存进 w.grad
print("更新前 w:", w.item(), "梯度:", w.grad.item())

optimizer.step()           # 用 w.grad 更新 w
print("更新后 w:", w.item())
```

运行结果：

```text
更新前 w: 1.0 梯度: -16.0
更新后 w: 2.5999999046325684
```

梯度 -16，和《自动求导》那一页算的一样：$2x(wx-y)=2\times2\times(1\times2-6)=-16$。

手算一下更新：

$$
1-0.1\times(-16)=2.6
$$

对上了。`2.5999999046325684` 就是 2.6，`float32` 存不下精确的 2.6，差在很后面的几位。

`step()` 的意思是「走一步」：它拿每个参数的 `.grad`，按公式把参数改一次。

**`step()` 只改参数，不算梯度。** 所以一定要先 `backward()`，再 `step()`。

## 4. zero_grad()：清零梯度

上一页是用 `w.grad.zero_()` 一个参数一个参数清零的。有了优化器，一次清掉它管的所有参数：

```python
optimizer.zero_grad()
print("zero_grad 后:", w.grad)
```

运行结果：

```text
zero_grad 后: None
```

是 `None`，不是 0。`None` 表示「现在没有梯度」。下次 `backward()` 时，梯度会从头开始存，效果和清成 0 一样。

现在优化器的两个方法：

| 方法 | 做什么 | 对应哪一步 |
|---|---|---|
| `optimizer.zero_grad()` | 清空所有参数的梯度 | 每一轮开头 |
| `optimizer.step()` | 用梯度更新所有参数 | ④ 更新参数 |

## 5. 写成训练循环

把五步放进一个循环，重做第 15 课的训练：

```python
w = torch.tensor(1.0, requires_grad=True)   # 重新创建 w，从 1 开始（上面已经把 w 改成 2.6 了）
optimizer = torch.optim.SGD([w], lr=0.1)    # 优化器要管新的 w，也重新创建

for step in range(10):
    optimizer.zero_grad()          # 1. 清空梯度
    y_pred = w * x                 # 2. 前向传播
    loss = (y_pred - y) ** 2       # 3. 算 Loss
    loss.backward()                # 4. 反向传播
    optimizer.step()               # 5. 更新参数
    print(f"第 {step + 1} 步  Loss = {loss.item():.4f}  更新后 w = {w.item():.4f}")
```

运行结果：

```text
第 1 步  Loss = 16.0000  更新后 w = 2.6000
第 2 步  Loss = 0.6400  更新后 w = 2.9200
第 3 步  Loss = 0.0256  更新后 w = 2.9840
第 4 步  Loss = 0.0010  更新后 w = 2.9968
第 5 步  Loss = 0.0000  更新后 w = 2.9994
第 6 步  Loss = 0.0000  更新后 w = 2.9999
第 7 步  Loss = 0.0000  更新后 w = 3.0000
第 8 步  Loss = 0.0000  更新后 w = 3.0000
第 9 步  Loss = 0.0000  更新后 w = 3.0000
第 10 步  Loss = 0.0000  更新后 w = 3.0000
```

注释里的 1～5，是循环里这几行的顺序：开头表里的 ①～④，前面再加一个「清空梯度」。表里的 ⑤「回到 ①，重复」，就是 `for` 循环本身。

和[第 15 课](../1_数学与文本向量化/lesson15_连续训练10次.md)你自己写的结果一样：$w$ 从 1 走到正确答案 3，Loss 从 16 降到接近 0。

两边比一比：

| 第 15 课 | 这一页 |
|---|---|
| `gradient = 2 * x * (w * x - y)`，自己推公式 | `loss.backward()` |
| `w = w - lr * gradient` | `optimizer.step()` |
| 没有这一步 | `optimizer.zero_grad()` |

**梯度公式不用自己推了，更新也不用自己写了。** 换成任何网络，这五行的写法都不变。

注意打印的顺序：`Loss` 是更新**前**的，`w` 是更新**后**的。第 15 课也是这样。

## 6. 训练第 43 课的网络

现在换成第 43 课的小网络：9 个参数，4 条评论。目的是看同样的五行循环，能不能把一个两层网络也训练出来：Loss 降下来，4 条评论的预测都靠近真实答案。

### 这个网络和数据

输入是一条评论的两个数：$x_1$ 是有没有「好吃」，$x_2$ 是有没有「太慢」。隐藏层 2 个神经元，算完过 ReLU；输出层 1 个神经元。下面是训练开始前的初始值：

| 层 | 神经元 | 权重 | 偏置 | 代码里 |
|---|---|---|---:|---|
| 隐藏层 | 神经元 1 | 「好吃」乘 2，「太慢」乘 -3 | 0.5 | `W1[0]`、`b1[0]` |
| 隐藏层 | 神经元 2 | 「好吃」乘 1，「太慢」乘 1 | 0 | `W1[1]`、`b1[1]` |
| 输出层 | 输出神经元 | $h_1$ 乘 1，$h_2$ 乘 -1 | 0.5 | `W2[0]`、`b2[0]` |

4 条评论，好评 $y=1$，差评 $y=0$：

| 评论 | $x_1$（好吃） | $x_2$（太慢） | 真实答案 $y$ |
|---|---:|---:|---:|
| 很好吃 | 1 | 0 | 1 |
| 太慢了 | 0 | 1 | 0 |
| 好吃但是太慢 | 1 | 1 | 0 |
| 一般 | 0 | 0 | 1 |

（就是《前向传播》那一页作业里的网络和 4 条评论，这里已经写全了。）

```python
# ---------- 9 个参数（初始值） ----------
W1 = torch.tensor([[2.0, -3.0], [1.0, 1.0]], requires_grad=True)   # 隐藏层权重
b1 = torch.tensor([0.5, 0.0], requires_grad=True)                  # 隐藏层偏置
W2 = torch.tensor([[1.0, -1.0]], requires_grad=True)               # 输出层权重
b2 = torch.tensor([0.5], requires_grad=True)                       # 输出层偏置

# ---------- 4 条评论和真实答案 ----------
X = torch.tensor([
    [1.0, 0.0],   # 很好吃
    [0.0, 1.0],   # 太慢了
    [1.0, 1.0],   # 好吃但是太慢
    [0.0, 0.0],   # 一般
])
y = torch.tensor([[1.0], [0.0], [0.0], [1.0]])   # 4 行 1 列，和 y_hat 一样

# 4 个 Tensor 一起交给优化器，它管的就是这 9 个数
optimizer = torch.optim.SGD([W1, b1, W2, b2], lr=0.05)

for step in range(201):                      # step 从 0 到 200，一共 201 轮
    optimizer.zero_grad()                    # 1. 清空梯度
    H = torch.relu(X @ W1.T + b1)            # 2. 前向传播
    y_hat = H @ W2.T + b2
    loss = ((y_hat - y) ** 2).mean()         # 3. 算 Loss
    loss.backward()                          # 4. 反向传播
    optimizer.step()                         # 5. 更新参数
    if step % 40 == 0:
        print(f"第 {step} 步  Loss = {loss.item():.4f}")

print("最后一步的预测:")
print(y_hat)
```

和第 5 节比，只改了三处：

- 交给优化器的参数，从 `[w]` 变成了 `[W1, b1, W2, b2]`
- 前向传播换成了第 43 课的网络：`X @ W1.T + b1` 是隐藏层，`torch.relu` 是 ReLU，`H @ W2.T + b2` 是输出层，和《Tensor》那一页第 4 节一样
- `if step % 40 == 0`：每 40 步打印一次，不然 200 行太多了。`%` 是取余数，`step` 是 0、40、80…… 时余数为 0。写 `range(201)` 而不是 `range(200)`，是为了让最后一个 `step` 是 200，正好打印出来

循环结束后打印的 `y_hat`，是第 200 步前向传播算出的预测。

运行结果：

```text
第 0 步  Loss = 0.8750
第 40 步  Loss = 0.0397
第 80 步  Loss = 0.0313
第 120 步  Loss = 0.0268
第 160 步  Loss = 0.0231
第 200 步  Loss = 0.0199
最后一步的预测:
tensor([[ 1.0371],
        [ 0.2101],
        [-0.1354],
        [ 0.8742]], grad_fn=<AddBackward0>)
```

第 0 步还没更新过参数，用的是初始值，所以 Loss 是 0.875，就是你在[前向传播](./lesson43_4_前向传播.md)那一页的作业里，用这 4 条评论手算出的平均 Loss：4 条的预测是 2、-0.5、-1.5、1，Loss 是 1、0.25、2.25、0，平均 $(1+0.25+2.25+0)\div4=0.875$。训练 200 步以后，降到了 0.0199。

| 评论 | 真实答案 | 训练前的预测 | 训练后的预测 |
|---|---:|---:|---:|
| 很好吃 | 1 | 2 | 1.037 |
| 太慢了 | 0 | -0.5 | 0.210 |
| 好吃但是太慢 | 0 | -1.5 | -0.135 |
| 一般 | 1 | 1 | 0.874 |

四条都向真实答案靠近了。**这个小网络被训练出来了。**

### 看看参数变成了什么

```python
print(W1)
print(b1)
print(W2)
print(b2)
```

运行结果：

```text
tensor([[ 1.7453, -3.0000],
        [ 0.6348,  0.9434]], requires_grad=True)
tensor([0.5233, 0.0009], requires_grad=True)
tensor([[ 0.2908, -0.5433]], requires_grad=True)
tensor([0.7229], requires_grad=True)
```

9 个参数里，有 8 个都变了。只有 $w_{12}$（`W1` 第 1 行第 2 个）还是 -3，一步都没动。

为什么？$w_{12}$ 是神经元 1 对「太慢」的权重：

- 没有「太慢」的评论（「很好吃」「一般」），$x_2=0$，$w_{12}$ 乘的是 0，怎么变都不影响结果，梯度是 0。你在反向传播那一页手算「很好吃」时见过
- 有「太慢」的评论（「太慢了」「好吃但是太慢」），神经元 1 的 $z_1$ 是负数：一开始分别是 $-3+0.5=-2.5$ 和 $2-3+0.5=-0.5$，被 ReLU 关掉了，梯度也是 0。你在反向传播那一页的作业里手算「太慢了」时见过。训练过程中这两个 $z_1$ 一直是负数，训练完「好吃但是太慢」是 $1.7453-3+0.5233\approx-0.73$

两种情况梯度都是 0，所以它从来没被更新过。你在第 43 课手算发现的规律，在真实训练里出现了。

## 7. 忘了清零会怎样？

把第 6 节循环里的 `optimizer.zero_grad()` 删掉，其他不变，重新创建参数再训练（完整代码在第 10 节作业第 3 题的参考答案里）：

```text
第 0 步  Loss = 0.8750
第 40 步  Loss = 0.2529
第 80 步  Loss = 0.2546
第 120 步  Loss = 0.2564
第 160 步  Loss = 0.2582
第 200 步  Loss = 0.2599
```

Loss 停在 0.25 左右，后来还**越来越大**。

因为梯度一直在累加（上一页《梯度会累加》讲过：`backward()` 不会覆盖 `.grad`，而是把新梯度加上去），每一步用的都是前面所有步的梯度之和，越加越大，参数被推得来回乱跳。

**训练循环的第一行，永远是 `optimizer.zero_grad()`。**

## 8. 第 44 课小结

第 43 课你用纸笔做的每一件事，PyTorch 里都有对应的写法：

| 第 43 课（手算） | 第 44 课（PyTorch） |
|---|---|
| NumPy 数组 | Tensor（`torch.tensor`） |
| 前向传播：`X @ W1.T + b1`、`np.maximum` | 一样的写法，`torch.relu` |
| 标出要学的参数 | `requires_grad=True` |
| 反向传播：链式法则一步步算 | `loss.backward()` |
| 梯度 | `.grad` |
| 新参数 = 旧参数 - 学习率 × 梯度 | `optimizer.step()` |
| 每次重新算 | `optimizer.zero_grad()` |

训练循环固定是这五行：

```python
optimizer.zero_grad()    # 1. 清空梯度
...                      # 2. 前向传播
loss = ...               # 3. 算 Loss
loss.backward()          # 4. 反向传播
optimizer.step()         # 5. 更新参数
```

以后不管网络多大，都是这五行。

下一课，用 PyTorch 提供的现成「层」来搭网络，就不用自己一个一个写 `W1`、`b1` 了。

## 9. 小测

**1.** `optimizer.step()` 做了什么？它会算梯度吗？

**2.** 参数 $w=2$，梯度是 4，学习率 0.1。`step()` 以后 $w$ 是多少？

**3.** 训练循环里，`loss.backward()` 和 `optimizer.step()` 能不能调换顺序？为什么？

**4.** 第 6 节里，为什么 $w_{12}$ 训练了 200 步都没变？

**5.** 循环里忘了写 `optimizer.zero_grad()`，会发生什么？

<details>
<summary>答案</summary>

1. 用每个参数的 `.grad`，按「新参数 = 旧参数 - 学习率 × 梯度」更新一次。不会算梯度，梯度是 `backward()` 算的。
2. $2-0.1\times4=1.6$。
3. 不能。`step()` 要用 `.grad` 里的梯度，必须先 `backward()` 把梯度算出来。
4. 它的梯度一直是 0：没有「太慢」时 $x_2=0$；有「太慢」时神经元 1 被 ReLU 关掉。
5. 梯度会一直累加，每一步用的都不是这一步的梯度，训练会出问题。第 7 节里 Loss 停在 0.25 左右，还越来越大。

</details>

## 10. 今天的作业

在 `nlp/course44/course44_4.ipynb` 里：

1. 跑通第 5、6 节的代码
2. 第 6 节的学习率分别改成 0.01 和 0.5，其他不变，各训练一次。和 0.05 比，第 40 步和第 200 步的 Loss 各是多少？哪个最好？
3. 删掉 `optimizer.zero_grad()`，验证第 7 节的结果

做完把代码、输出和小测答案发给我。

<details>
<summary>参考答案（做完再看）</summary>

**第 1 题**

输出和正文一样。

**第 2 题**

把第 6 节的代码放进一个循环，每次换一个学习率。注意每次都要**重新创建参数**，不然第二次会接着第一次训练好的参数继续训练：

```python
import torch

X = torch.tensor([
    [1.0, 0.0],   # 很好吃
    [0.0, 1.0],   # 太慢了
    [1.0, 1.0],   # 好吃但是太慢
    [0.0, 0.0],   # 一般
])
y = torch.tensor([[1.0], [0.0], [0.0], [1.0]])

for lr in (0.01, 0.5):
    # 每换一个学习率，都从同样的初始值重新开始
    W1 = torch.tensor([[2.0, -3.0], [1.0, 1.0]], requires_grad=True)
    b1 = torch.tensor([0.5, 0.0], requires_grad=True)
    W2 = torch.tensor([[1.0, -1.0]], requires_grad=True)
    b2 = torch.tensor([0.5], requires_grad=True)
    optimizer = torch.optim.SGD([W1, b1, W2, b2], lr=lr)   # 只有这里的 lr 和第 6 节不一样

    for step in range(201):                                 # 循环里和第 6 节一样
        optimizer.zero_grad()
        H = torch.relu(X @ W1.T + b1)
        y_hat = H @ W2.T + b2
        loss = ((y_hat - y) ** 2).mean()
        loss.backward()
        optimizer.step()
        if step % 40 == 0:
            print(f"lr={lr} 第 {step} 步  Loss = {loss.item():.4f}")
```

运行结果：

```text
lr=0.01 第 0 步  Loss = 0.8750
lr=0.01 第 40 步  Loss = 0.1681
lr=0.01 第 80 步  Loss = 0.0742
lr=0.01 第 120 步  Loss = 0.0513
lr=0.01 第 160 步  Loss = 0.0435
lr=0.01 第 200 步  Loss = 0.0396
lr=0.5 第 0 步  Loss = 0.8750
lr=0.5 第 40 步  Loss = 0.0978
lr=0.5 第 80 步  Loss = 0.0462
lr=0.5 第 120 步  Loss = 0.0392
lr=0.5 第 160 步  Loss = 0.0369
lr=0.5 第 200 步  Loss = 0.0350
```

| 学习率 | 第 40 步 | 第 200 步 |
|---:|---:|---:|
| 0.01 | 0.1681 | 0.0396 |
| 0.05 | 0.0397 | 0.0199 |
| 0.5 | 0.0978 | 0.0350 |

0.05 最好。0.01 步子太小，降得慢；0.5 步子太大，前 40 步就不如 0.05。和第 9 课学的一样：学习率不是越大越好，也不是越小越好。

**第 3 题**

接着第 2 题的格子运行：`X`、`y` 用的是第 2 题里定义的那 4 条评论。参数重新创建，回到初始值：

```python
W1 = torch.tensor([[2.0, -3.0], [1.0, 1.0]], requires_grad=True)
b1 = torch.tensor([0.5, 0.0], requires_grad=True)
W2 = torch.tensor([[1.0, -1.0]], requires_grad=True)
b2 = torch.tensor([0.5], requires_grad=True)
optimizer = torch.optim.SGD([W1, b1, W2, b2], lr=0.05)

for step in range(201):
    # 这里本来是 optimizer.zero_grad()，删掉了
    H = torch.relu(X @ W1.T + b1)
    y_hat = H @ W2.T + b2
    loss = ((y_hat - y) ** 2).mean()
    loss.backward()
    optimizer.step()
    if step % 40 == 0:
        print(f"第 {step} 步  Loss = {loss.item():.4f}")
```

运行结果和第 7 节一样：

```text
第 0 步  Loss = 0.8750
第 40 步  Loss = 0.2529
第 80 步  Loss = 0.2546
第 120 步  Loss = 0.2564
第 160 步  Loss = 0.2582
第 200 步  Loss = 0.2599
```

</details>
