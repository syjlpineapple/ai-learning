---
kind: lesson
outline: [2, 2]
time: 40 分钟
uses: [nn.Linear, "weight 形状 (out, in)", nn.Parameter, "parameters()"]
---

# 第 45 课（一）：nn.Linear

第 44 课（[optimizer 与训练循环](./lesson44_4_optimizer与训练循环.md)那一页），网络的每个参数都是自己写的：

```python
# 隐藏层的权重：2 个神经元，一行一个；每行 2 个数，是对「好吃」「太慢」的权重
W1 = torch.tensor([[2.0, -3.0], [1.0, 1.0]], requires_grad=True)
# 隐藏层的偏置：每个神经元 1 个
b1 = torch.tensor([0.5, 0.0], requires_grad=True)
# 输出层的权重：1 个神经元，对隐藏层两个输出的权重
W2 = torch.tensor([[1.0, -1.0]], requires_grad=True)
# 输出层的偏置
b2 = torch.tensor([0.5], requires_grad=True)
```

这是第 43 课一直用的小网络：输入 2 个数，隐藏层 2 个神经元，再接 1 个神经元的输出层。第 4 节会把它完整写一遍。

网络小的时候还行。可如果隐藏层有 64 个神经元，每条输入有 3000 个数（比如把评论变成 3000 个词的 TF-IDF，本课最后一页就会这样做），`W1` 就有 $64\times3000=192000$ 个数，不可能手写。

PyTorch 把「一层神经元」做成了现成的工具。这一课学怎么用这些现成的工具搭网络。

先学最常用的一个：**`nn.Linear`**。

## 1. nn.Linear 是什么？

[一层神经元](./lesson43_2_一层神经元.md)那一页学过：好几个神经元排成一层，把每个神经元的权重当成一行叠成矩阵 $W$，就能一次算完：

$$
Z=XW^T+b
$$

这种层叫**线性层**，也叫**全连接层**。

`nn.Linear` 就是 PyTorch 做好的线性层：**它自己准备好权重 $W$ 和偏置 $b$，你只管把数据送进去。**

新建 `nlp/course45/course45_1.ipynb`：

```python
import torch
import torch.nn as nn

layer = nn.Linear(2, 2)
print(layer)
```

运行结果：

```text
Linear(in_features=2, out_features=2, bias=True)
```

这里：

- `import torch.nn as nn`：`nn` 是 neural network（神经网络）的缩写，PyTorch 的各种层都在里面
- `nn.Linear(2, 2)`：第一个数是**每条输入有几个数**（`in_features`），第二个数是**这一层有几个神经元**（`out_features`）

这一层，就是第 43 课的隐藏层：输入 2 个数（好吃、太慢），2 个神经元。

## 2. 它里面的权重和偏置

```python
print("weight:", layer.weight)
print("bias:", layer.bias)
print("weight.shape:", layer.weight.shape)
print("bias.shape:", layer.bias.shape)
```

运行结果（权重是随机生成的，你的数字会不一样）：

```text
weight: Parameter containing:
tensor([[-0.0053,  0.3793],
        [-0.5820, -0.5204]], requires_grad=True)
bias: Parameter containing:
tensor([-0.2723,  0.1896], requires_grad=True)
weight.shape: torch.Size([2, 2])
bias.shape: torch.Size([2])
```

可以看到三件事：

**1. 权重和偏置已经准备好了，是随机数。**

训练开始前，权重总要有个起点，叫「初始值」。第 43 课的初始值是我们自己设的，`nn.Linear` 则自动给了一组随机的初始值。

**2. 已经带着 `requires_grad=True`。**

不用自己加，它知道这是要学的参数。

**3. 权重的形状是 `(神经元个数, 输入个数)`。**

和你自己叠权重矩阵时一样：一行一个神经元。`nn.Linear(3, 5)` 有 5 个神经元、每个 3 个权重，所以权重是 `(5, 3)`，不是 `(3, 5)`。

前面的 `Parameter containing:` 表示这是一个 **Parameter（参数）**。Parameter 就是「打上了『这是参数』标记的 Tensor」，用起来和 Tensor 一样。

## 3. 换成我们的权重，验证一下

为了和第 43、44 课对照，把随机权重换成第 43 课隐藏层的那组。这一层 2 个神经元，输入 $x_1$ 是有没有「好吃」，$x_2$ 是有没有「太慢」，有记 1，没有记 0：

| 神经元 | 对「好吃」的权重 | 对「太慢」的权重 | 偏置 | 算出来的分数 |
|---|---:|---:|---:|---|
| 神经元 1 | 2 | -3 | 0.5 | $z_1=2x_1-3x_2+0.5$ |
| 神经元 2 | 1 | 1 | 0 | $z_2=x_1+x_2$ |

（就是[一层神经元](./lesson43_2_一层神经元.md)那一页用的两个神经元，这里已经写全了，不用回去看。）

```python
# 权重：一行一个神经元。第 1 行是神经元 1 的 [2, -3]，第 2 行是神经元 2 的 [1, 1]
layer.weight = nn.Parameter(torch.tensor([[2.0, -3.0], [1.0, 1.0]]))
# 偏置：神经元 1 是 0.5，神经元 2 是 0
layer.bias = nn.Parameter(torch.tensor([0.5, 0.0]))

print("weight:", layer.weight)
print("requires_grad:", layer.weight.requires_grad)
```

运行结果：

```text
weight: Parameter containing:
tensor([[ 2., -3.],
        [ 1.,  1.]], requires_grad=True)
requires_grad: True
```

`nn.Parameter(...)` 把一个普通的 Tensor 包成参数，它会自动带上 `requires_grad=True`。

为什么要包这一层？`layer.weight` 这个位置只收 Parameter。直接写 `layer.weight = torch.tensor(...)` 会报错：`TypeError: cannot assign 'torch.FloatTensor' as parameter 'weight' (torch.nn.Parameter or None expected)`。

> 注意：手动设置权重，只是为了和前面的手算对照。真正训练时不用这么做，直接用随机的初始值就行。

### 送数据进去

想验证的是：`layer(X)` 算的，就是 `X @ W.T + b`。办法是同样 3 条评论，用两种写法各算一次，结果一样就对了。最后再拿一条和手算对照。

```python
X = torch.tensor([
    [1.0, 0.0],   # 很好吃：有「好吃」，没有「太慢」
    [0.0, 1.0],   # 太慢了：没有「好吃」，有「太慢」
    [1.0, 1.0],   # 好吃但是太慢：两个都有
])

print("layer(X):")
print(layer(X))                            # 写法 1：直接调用这一层
print("X @ W.T + b:")
print(X @ layer.weight.T + layer.bias)     # 写法 2：按公式自己算，用的是这一层里的同一组权重和偏置
```

运行结果：

```text
layer(X):
tensor([[ 2.5000,  1.0000],
        [-2.5000,  1.0000],
        [-0.5000,  2.0000]], grad_fn=<AddmmBackward0>)
X @ W.T + b:
tensor([[ 2.5000,  1.0000],
        [-2.5000,  1.0000],
        [-0.5000,  2.0000]], grad_fn=<AddBackward0>)
```

两个结果一样。输出是 3 行 2 列：3 条评论，每条得到 2 个神经元的分数。

拿第 1 行「很好吃」$x=[1,\ 0]$ 和手算对照：

- 神经元 1：$z_1=2\times1+(-3)\times0+0.5=2.5$
- 神经元 2：$z_2=1\times1+1\times0+0=1$

正好是第 1 行的 $[2.5,\ 1]$。

两个结果后面的 `grad_fn` 名字不一样：`AddmmBackward0` 表示乘法和加法在一步里做完（addmm 就是 add 加 matrix multiply），`AddBackward0` 表示最后一步是加法。只是 PyTorch 记下的算法不同，算出来的数一样。

**`layer(X)` 做的，就是 `X @ W.T + b`。** 像调用函数一样调用这一层，就完成了一层的计算。

## 4. 用 nn.Linear 搭第 44 课的网络

第 44 课训练的，就是第 43 课一直用的那个两层小网络：

```text
输入 (2 个数) → 隐藏层 (2 个神经元) → ReLU → 输出层 (1 个神经元) → 1 个分数
```

隐藏层就是第 3 节那一层。它的两个分数 $z_1$、$z_2$ 过一次 ReLU（小于 0 的变成 0），得到 $h_1$、$h_2$，再交给输出层：

| 神经元 | 对 $h_1$ 的权重 | 对 $h_2$ 的权重 | 偏置 | 算出来的分数 |
|---|---:|---:|---:|---|
| 输出层的神经元 | 1 | -1 | 0.5 | $\hat y=1\times h_1+(-1)\times h_2+0.5$ |

一共 9 个参数：隐藏层 4 个权重、2 个偏置，输出层 2 个权重、1 个偏置。

隐藏层和输出层，各用一个 `nn.Linear`：

```python
hidden = nn.Linear(2, 2)   # 隐藏层：每条输入 2 个数，2 个神经元
output = nn.Linear(2, 1)   # 输出层：接收隐藏层的 2 个数，1 个神经元

# 初始值设成和第 44 课一样（就是上面两张表）
hidden.weight = nn.Parameter(torch.tensor([[2.0, -3.0], [1.0, 1.0]]))
hidden.bias = nn.Parameter(torch.tensor([0.5, 0.0]))
output.weight = nn.Parameter(torch.tensor([[1.0, -1.0]]))   # 1 个神经元，所以是 1 行
output.bias = nn.Parameter(torch.tensor([0.5]))
```

### 参数怎么交给优化器？

第 44 课是自己把 `[W1, b1, W2, b2]` 列出来。现在参数在层里面，用 **`parameters()`** 拿出来：

```python
print("hidden 的参数个数:", len(list(hidden.parameters())))
for p in hidden.parameters():
    print(p.shape)
```

运行结果：

```text
hidden 的参数个数: 2
torch.Size([2, 2])
torch.Size([2])
```

`hidden.parameters()` 交出了这一层的 2 个参数：权重和偏置。

`parameters()` 交出来的东西只能一个一个往外拿（比如用 `for`），不能直接用 `len` 数个数，所以先用 `list(...)` 变成列表再数。

注意：它交出的是 **2 个 Parameter**，不是 6 个数（权重 $2\times2=4$ 个数，加偏置 2 个数，一共 6 个）。每个 Parameter 里面装着很多数，`step()` 会把里面的每一个数都更新。

### 训练

想验证的是：用 `nn.Linear` 搭的网络，和[optimizer 与训练循环](./lesson44_4_optimizer与训练循环.md)那一页自己写 `W1`、`b1` 的网络，是同一个。办法是用同样的初始值、同样的 4 条评论、同样的学习率 0.05，训练 200 步，看每一步的 Loss 是不是一样。那一页的结果是：第 0、40、80、120、160、200 步的 Loss 分别是 0.8750、0.0397、0.0313、0.0268、0.0231、0.0199。

4 条评论和真实答案（好评 1，差评 0）：

| 评论 | $x_1$（好吃） | $x_2$（太慢） | 真实答案 $y$ |
|---|---:|---:|---:|
| 很好吃 | 1 | 0 | 1 |
| 太慢了 | 0 | 1 | 0 |
| 好吃但是太慢 | 1 | 1 | 0 |
| 一般 | 0 | 0 | 1 |

「一般」算好评，是[前向传播](./lesson43_4_前向传播.md)那一页作业里的假设。

```python
X = torch.tensor([
    [1.0, 0.0],   # 很好吃
    [0.0, 1.0],   # 太慢了
    [1.0, 1.0],   # 好吃但是太慢
    [0.0, 0.0],   # 一般：两个词都没有
])
# 真实答案，顺序和 X 一样。写成 4 行 1 列，和预测 y_hat 的形状 (4, 1) 一样
y = torch.tensor([[1.0], [0.0], [0.0], [1.0]])

# 两层的参数拼成一个列表，交给优化器
params = list(hidden.parameters()) + list(output.parameters())
optimizer = torch.optim.SGD(params, lr=0.05)

for step in range(201):                        # step 从 0 到 200
    optimizer.zero_grad()                      # 1. 清空梯度
    y_hat = output(torch.relu(hidden(X)))      # 2. 前向传播
    loss = ((y_hat - y) ** 2).mean()           # 3. 算 Loss：4 条评论平方误差的平均
    loss.backward()                            # 4. 反向传播
    optimizer.step()                           # 5. 更新参数
    if step % 40 == 0:                         # 每 40 步打印一次
        print(f"第 {step} 步  Loss = {loss.item():.4f}")
```

这里：

- `list(...)` 把参数变成列表，两个列表用 `+` 连起来，一共 4 个参数，交给优化器
- 前向传播 `output(torch.relu(hidden(X)))`：从里往外读，先 `hidden`，再 ReLU，再 `output`
- 形状的变化：`hidden(X)` 是 `(4, 2)`，4 条评论、每条 2 个分数；ReLU 不改形状；`output(...)` 是 `(4, 1)`，每条评论 1 个分数

运行结果：

```text
第 0 步  Loss = 0.8750
第 40 步  Loss = 0.0397
第 80 步  Loss = 0.0313
第 120 步  Loss = 0.0268
第 160 步  Loss = 0.0231
第 200 步  Loss = 0.0199
```

和 [optimizer 与训练循环](./lesson44_4_optimizer与训练循环.md)那一页自己写 `W1`、`b1` 训练的结果一模一样：从 0.875 降到 0.0199。

第 0 步的 0.875 可以手算出来。第 0 步时参数还没更新，4 条评论按上面两张表算：

| 评论 | 隐藏层 $[z_1,\ z_2]$ | ReLU 后 $[h_1,\ h_2]$ | 预测 $\hat y=h_1-h_2+0.5$ | 真实答案 |
|---|---|---|---:|---:|
| 很好吃 | $[2.5,\ 1]$ | $[2.5,\ 1]$ | 2 | 1 |
| 太慢了 | $[-2.5,\ 1]$ | $[0,\ 1]$ | -0.5 | 0 |
| 好吃但是太慢 | $[-0.5,\ 2]$ | $[0,\ 2]$ | -1.5 | 0 |
| 一般 | $[0.5,\ 0]$ | $[0.5,\ 0]$ | 1 | 1 |

平均 Loss：$[(2-1)^2+(-0.5-0)^2+(-1.5-0)^2+(1-1)^2]\div4=(1+0.25+2.25+0)\div4=0.875$。

为什么后面每一步也都一样？`hidden(X)` 算的就是 `X @ W1.T + b1`（第 3 节验证过），初始值、数据、学习率又都一样，所以每一步的梯度、更新后的参数都一样。

**同一个网络、同一组初始值，用 `nn.Linear` 写，结果完全一样。** 只是不用自己写 `W1`、`b1` 了。

## 5. 一层有多少个参数？

`nn.Linear(in, out)`：权重 $\text{out}\times\text{in}$ 个，偏置 $\text{out}$ 个。

```python
for i, o in [(2, 2), (2, 1), (3000, 2)]:
    l = nn.Linear(i, o)
    print(f"nn.Linear({i}, {o}):", sum(p.numel() for p in l.parameters()))
```

运行结果：

```text
nn.Linear(2, 2): 6
nn.Linear(2, 1): 3
nn.Linear(3000, 2): 6002
```

这里 `p.numel()` 是一个 Parameter 里有几个数，`sum(...)` 把它们加起来。

按公式验算：

| 层 | 权重 | 偏置 | 合计 |
|---|---|---:|---:|
| `nn.Linear(2, 2)` | $2\times2=4$ | 2 | 6 |
| `nn.Linear(2, 1)` | $1\times2=2$ | 1 | 3 |
| `nn.Linear(3000, 2)` | $2\times3000=6000$ | 2 | 6002 |

最后一个 `nn.Linear(3000, 2)`，本课最后一页[第一个神经网络分类器](./lesson45_5_第一个神经网络分类器.md)会用到：每条评论用 3000 个词的 TF-IDF 表示，就是 3000 个数，输出 2 个分数（差评、好评）。手写的话，6002 个数，现在一行就搞定了。

## 6. 小测

**1.** `nn.Linear(10, 4)` 的权重形状是？

- A. `(10, 4)`
- B. `(4, 10)`
- C. `(4,)`

**2.** `nn.Linear(10, 4)` 一共有多少个参数（数字）？`parameters()` 交出几个 Parameter？

**3.** `nn.Linear(10, 4)` 输入形状 `(5, 3)` 的数据，会怎样？

**4.** `nn.Linear` 创建出来的权重，要不要自己加 `requires_grad=True`？

**5.** `layer(X)` 和 `X @ layer.weight.T + layer.bias` 有什么关系？

<details>
<summary>答案</summary>

1. B。一行一个神经元，4 个神经元就是 4 行，每行 10 个权重。
2. $4\times10+4=44$ 个数。交出 2 个 Parameter：权重和偏置。
3. 报错。每条输入有 3 个数，但这一层要求 10 个：

```text
RuntimeError: addmm: mat1 and mat2 shapes cannot be multiplied (5x3 and 10x4)
```

4. 不用，它自动带着 `requires_grad=True`。
5. 结果一样，`layer(X)` 做的就是这个计算。

</details>

## 7. 今天的作业

在 `nlp/course45/course45_1.ipynb` 里：

1. 跑通第 3、4 节的代码，确认 Loss 是从 0.875 降到 0.0199
2. [一层神经元](./lesson43_2_一层神经元.md)那一页的作业，改用 `nn.Linear(3, 3)` 写：设好权重和偏置，算出 3 条评论的分数。题目在这里写全，不用回去看。输入是三个词：「好吃」「太慢」「便宜」，有记 1，没有记 0。一层 3 个神经元：

   | 神经元 | 对「好吃」 | 对「太慢」 | 对「便宜」 | 偏置 |
   |---|---:|---:|---:|---:|
   | 神经元 1 | 1.5 | -2 | 0.5 | -0.5 |
   | 神经元 2 | 0 | 1 | 1 | 0 |
   | 神经元 3 | 1 | 0 | -1 | 0 |

   3 条评论：「好吃」$[1, 0, 0]$、「好吃又便宜，就是太慢」$[1, 1, 1]$、「便宜」$[0, 0, 1]$

3. 验证小测第 1、3 题：打印 `nn.Linear(10, 4)` 的权重形状；再给它送一个 `torch.randn(5, 3)`，看报什么错

`torch.randn(5, 3)` 是生成一个 5 行 3 列的随机数 Tensor，用来测试形状很方便。

做完把代码、输出和小测答案发给我。

<details>
<summary>参考答案（做完再看）</summary>

**第 1 题**

输出和正文一样。

**第 2 题**

```python
import torch
import torch.nn as nn

layer3 = nn.Linear(3, 3)   # 每条输入 3 个数（好吃、太慢、便宜），3 个神经元
# 一行一个神经元，就是题目表格的三行
layer3.weight = nn.Parameter(torch.tensor([[1.5, -2, 0.5], [0, 1, 1], [1, 0, -1]]))
layer3.bias = nn.Parameter(torch.tensor([-0.5, 0, 0]))   # 三个神经元的偏置

X3 = torch.tensor([
    [1.0, 0, 0],   # 好吃
    [1, 1, 1],     # 好吃又便宜，就是太慢
    [0, 0, 1],     # 便宜
])
print(layer3(X3))
```

运行结果：

```text
tensor([[ 1.0000,  0.0000,  1.0000],
        [-0.5000,  2.0000,  0.0000],
        [ 0.0000,  1.0000, -1.0000]], grad_fn=<AddmmBackward0>)
```

和之前用 NumPy、用 Tensor 算的结果都一样。拿第 2 行「好吃又便宜，就是太慢」$[1, 1, 1]$ 手算对照：

- 神经元 1：$1.5\times1+(-2)\times1+0.5\times1-0.5=-0.5$
- 神经元 2：$0\times1+1\times1+1\times1+0=2$
- 神经元 3：$1\times1+0\times1+(-1)\times1+0=0$

正好是第 2 行的 $[-0.5,\ 2,\ 0]$。

**第 3 题**

```python
print(nn.Linear(10, 4).weight.shape)
nn.Linear(10, 4)(torch.randn(5, 3))
```

运行结果：

```text
torch.Size([4, 10])
RuntimeError: addmm: mat1 and mat2 shapes cannot be multiplied (5x3 and 10x4)
```

报错里的 `5x3` 是输入，`10x4` 是转置后的权重。3 对不上 10，乘不了。

</details>
