---
kind: lesson
outline: [2, 2]
time: 40 分钟
uses: [nn.Linear, "weight 形状 (out, in)", nn.Parameter, "parameters()"]
---

# 第 45 课（一）：nn.Linear

第 44 课，网络的每个参数都是自己写的：

```python
W1 = torch.tensor([[2.0, -3.0], [1.0, 1.0]], requires_grad=True)
b1 = torch.tensor([0.5, 0.0], requires_grad=True)
W2 = torch.tensor([[1.0, -1.0]], requires_grad=True)
b2 = torch.tensor([0.5], requires_grad=True)
```

网络小的时候还行。可如果隐藏层有 64 个神经元，每条输入有 3000 个数，`W1` 就有 $64\times3000=192000$ 个数，不可能手写。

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

为了和第 43、44 课对照，把随机权重换成我们熟悉的那组：

```python
layer.weight = nn.Parameter(torch.tensor([[2.0, -3.0], [1.0, 1.0]]))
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

> 注意：手动设置权重，只是为了和前面的手算对照。真正训练时不用这么做，直接用随机的初始值就行。

### 送数据进去

```python
X = torch.tensor([
    [1.0, 0.0],   # 很好吃
    [0.0, 1.0],   # 太慢了
    [1.0, 1.0],   # 好吃但是太慢
])

print("layer(X):")
print(layer(X))
print("X @ W.T + b:")
print(X @ layer.weight.T + layer.bias)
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

两个结果一样，也和一层神经元那一页手算的一样：「很好吃」是 $[2.5,\ 1]$。

**`layer(X)` 做的，就是 `X @ W.T + b`。** 像调用函数一样调用这一层，就完成了一层的计算。

## 4. 用 nn.Linear 搭第 44 课的网络

隐藏层和输出层，各用一个 `nn.Linear`：

```python
hidden = nn.Linear(2, 2)
output = nn.Linear(2, 1)

hidden.weight = nn.Parameter(torch.tensor([[2.0, -3.0], [1.0, 1.0]]))
hidden.bias = nn.Parameter(torch.tensor([0.5, 0.0]))
output.weight = nn.Parameter(torch.tensor([[1.0, -1.0]]))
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

注意：它交出的是 **2 个 Parameter**，不是 6 个数。每个 Parameter 里面装着很多数，`step()` 会把里面的每一个数都更新。

### 训练

```python
X = torch.tensor([
    [1.0, 0.0],   # 很好吃
    [0.0, 1.0],   # 太慢了
    [1.0, 1.0],   # 好吃但是太慢
    [0.0, 0.0],   # 一般
])
y = torch.tensor([[1.0], [0.0], [0.0], [1.0]])

params = list(hidden.parameters()) + list(output.parameters())
optimizer = torch.optim.SGD(params, lr=0.05)

for step in range(201):
    optimizer.zero_grad()
    y_hat = output(torch.relu(hidden(X)))
    loss = ((y_hat - y) ** 2).mean()
    loss.backward()
    optimizer.step()
    if step % 40 == 0:
        print(f"第 {step} 步  Loss = {loss.item():.4f}")
```

这里：

- `list(...)` 把参数变成列表，两个列表用 `+` 连起来，一共 4 个参数，交给优化器
- 前向传播 `output(torch.relu(hidden(X)))`：从里往外读，先 `hidden`，再 ReLU，再 `output`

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

最后一个 `nn.Linear(3000, 2)`，第 45 课（五）会用到：每条评论 3000 个数，输出 2 个分数。手写的话，6002 个数，现在一行就搞定了。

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
2. [一层神经元](./lesson43_2_一层神经元.md)那一页的作业（「好吃」「太慢」「便宜」三个词、一层 3 个神经元），改用 `nn.Linear(3, 3)` 写：设好权重和偏置，算出 3 条评论的分数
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

layer3 = nn.Linear(3, 3)
layer3.weight = nn.Parameter(torch.tensor([[1.5, -2, 0.5], [0, 1, 1], [1, 0, -1]]))
layer3.bias = nn.Parameter(torch.tensor([-0.5, 0, 0]))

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

和之前用 NumPy、用 Tensor 算的结果都一样。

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
