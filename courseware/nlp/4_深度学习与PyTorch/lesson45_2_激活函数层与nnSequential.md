---
kind: lesson
outline: [2, 2]
time: 35 分钟
uses: [nn.ReLU, nn.Sequential, "model.parameters()"]
---

# 第 45 课（二）：激活函数层与 nn.Sequential

上一页用两个 `nn.Linear` 搭出了网络，前向传播是这样写的：

```python
y_hat = output(torch.relu(hidden(X)))
```

交给优化器的参数，要把两层拼起来：

```python
params = list(hidden.parameters()) + list(output.parameters())
```

只有两层还好。如果有五层，这两行就会很长，很容易写错顺序。

这一页学一个更方便的写法：**`nn.Sequential`**。

## 1. 先认识 nn.ReLU

`torch.relu` 是一个函数。PyTorch 还把 ReLU 做成了一个「层」，叫 **`nn.ReLU`**。

新建 `nlp/course45/course45_2.ipynb`：

```python
import torch
import torch.nn as nn

z = torch.tensor([-2.0, -0.5, 0.0, 1.5, 3.0])

relu = nn.ReLU()
print("nn.ReLU():", relu(z))
print("torch.relu:", torch.relu(z))
```

运行结果：

```text
nn.ReLU(): tensor([0.0000, 0.0000, 0.0000, 1.5000, 3.0000])
torch.relu: tensor([0.0000, 0.0000, 0.0000, 1.5000, 3.0000])
```

结果一样。区别是：

| 写法 | 是什么 | 用法 |
|---|---|---|
| `torch.relu(z)` | 函数 | 直接调用 |
| `nn.ReLU()` | 层 | 先创建，再像 `nn.Linear` 一样调用 |

为什么要做成层？因为这样它就能和 `nn.Linear` 一起，**排进一个队伍里**。

ReLU 没有要学的参数，所以 `nn.ReLU()` 括号里什么都不用填。

## 2. nn.Sequential：把层排成一队

`Sequential` 的意思是「按顺序的」。

**把几个层按顺序放进去，数据就会从第一个层开始，一层一层往下传。**

```python
model = nn.Sequential(
    nn.Linear(2, 2),
    nn.ReLU(),
    nn.Linear(2, 1),
)
print(model)
```

运行结果：

```text
Sequential(
  (0): Linear(in_features=2, out_features=2, bias=True)
  (1): ReLU()
  (2): Linear(in_features=2, out_features=1, bias=True)
)
```

这就是第 43 课的网络：

```text
输入 (2) → Linear(2, 2) → ReLU → Linear(2, 1) → 输出 (1)
```

括号里的 0、1、2 是编号，从 0 开始。用 `model[编号]` 可以取出某一层：

```python
print(model[0])
```

运行结果：

```text
Linear(in_features=2, out_features=2, bias=True)
```

## 3. 用 model(X) 做前向传播

还是先把权重换成我们熟悉的那组，方便对照：

```python
model[0].weight = nn.Parameter(torch.tensor([[2.0, -3.0], [1.0, 1.0]]))
model[0].bias = nn.Parameter(torch.tensor([0.5, 0.0]))
model[2].weight = nn.Parameter(torch.tensor([[1.0, -1.0]]))
model[2].bias = nn.Parameter(torch.tensor([0.5]))

X = torch.tensor([
    [1.0, 0.0],   # 很好吃
    [0.0, 1.0],   # 太慢了
    [1.0, 1.0],   # 好吃但是太慢
    [0.0, 0.0],   # 一般
])

print("model(X):")
print(model(X))
```

运行结果：

```text
model(X):
tensor([[ 2.0000],
        [-0.5000],
        [-1.5000],
        [ 1.0000]], grad_fn=<AddmmBackward0>)
```

和第 43 课手算的一样：「很好吃」2、「太慢了」-0.5、「好吃但是太慢」-1.5、「一般」1。

原来要写 `output(torch.relu(hidden(X)))`，现在只要写：

```python
model(X)
```

`model(X)` 会按顺序做：先 `model[0]`，结果交给 `model[1]`，再交给 `model[2]`。

`model[1]` 是 ReLU，没有参数，所以设置权重时跳过了它。

### 看看每一层之后的形状

```python
h = X
for i, layer in enumerate(model):
    h = layer(h)
    print(f"第 {i} 层 {layer.__class__.__name__} 之后:", h.shape)
```

这里：

- `for ... in model`：`Sequential` 可以像列表一样，一层一层拿出来
- `enumerate` 同时给出编号 `i` 和这一层 `layer`
- `layer.__class__.__name__` 是这一层的类名，比如 `Linear`

运行结果：

```text
第 0 层 Linear 之后: torch.Size([4, 2])
第 1 层 ReLU 之后: torch.Size([4, 2])
第 2 层 Linear 之后: torch.Size([4, 1])
```

可以看到：线性层会改变每行的数字个数，ReLU 不会。

## 4. model.parameters()：一次交出所有参数

```python
params = list(model.parameters())
print("Parameter 个数:", len(params))
print("数字总数:", sum(p.numel() for p in params))
```

运行结果：

```text
Parameter 个数: 4
数字总数: 9
```

`model.parameters()` 把**所有层**的参数一起交出来：2 个 Linear，各有权重和偏置，一共 4 个 Parameter，9 个数。正好是第 43 课数过的 9 个参数。

不用再自己拼列表了。

## 5. 训练

```python
y = torch.tensor([[1.0], [0.0], [0.0], [1.0]])

optimizer = torch.optim.SGD(model.parameters(), lr=0.05)

for step in range(201):
    optimizer.zero_grad()
    y_hat = model(X)
    loss = ((y_hat - y) ** 2).mean()
    loss.backward()
    optimizer.step()
    if step % 40 == 0:
        print(f"第 {step} 步  Loss = {loss.item():.4f}")
```

运行结果：

```text
第 0 步  Loss = 0.8750
第 40 步  Loss = 0.0397
第 80 步  Loss = 0.0313
第 120 步  Loss = 0.0268
第 160 步  Loss = 0.0231
第 200 步  Loss = 0.0199
```

又是同样的结果。

和上一页比：

| 上一页 | 这一页 |
|---|---|
| `output(torch.relu(hidden(X)))` | `model(X)` |
| `list(hidden.parameters()) + list(output.parameters())` | `model.parameters()` |

**网络搭好以后，训练循环里只有 `model(X)` 和 `model.parameters()`，网络长什么样都不影响这五行。**

## 6. 搭一个大一点的网络

改两个数字，就能搭出更大的网络：

```python
big = nn.Sequential(
    nn.Linear(3000, 64),
    nn.ReLU(),
    nn.Linear(64, 2),
)
print(big)
print(sum(p.numel() for p in big.parameters()))
print(big(torch.randn(5, 3000)).shape)
```

运行结果：

```text
Sequential(
  (0): Linear(in_features=3000, out_features=64, bias=True)
  (1): ReLU()
  (2): Linear(in_features=64, out_features=2, bias=True)
)
192194
torch.Size([5, 2])
```

这个网络有 19 万多个参数。输入 5 条数据，每条 3000 个数，输出 5 行、每行 2 个数。第 45 课（五）就会训练一个这样的网络。

注意相邻两层的数字要接得上：第一层输出 64 个数，第二层就要接收 64 个数。

## 7. 小测

**1.** `nn.ReLU()` 和 `torch.relu()` 有什么区别？

**2.** 下面这个网络，`model[2]` 是哪一层？

```python
model = nn.Sequential(
    nn.Linear(5, 8),
    nn.ReLU(),
    nn.Linear(8, 3),
)
```

**3.** 上面这个网络，输入形状 `(10, 5)`，输出形状是？

**4.** 上面这个网络，`model.parameters()` 交出几个 Parameter？一共多少个数？

**5.** 下面这样写，会出什么问题？

```python
model = nn.Sequential(
    nn.Linear(5, 8),
    nn.ReLU(),
    nn.Linear(6, 3),
)
```

<details>
<summary>答案</summary>

1. 算的东西一样。`torch.relu()` 是函数，直接调用；`nn.ReLU()` 是层，可以放进 `nn.Sequential` 里。
2. `nn.Linear(8, 3)`。编号从 0 开始：0 是第一个 Linear，1 是 ReLU，2 是第二个 Linear。
3. `(10, 3)`。
4. 4 个 Parameter：两个 Linear 各有一个权重、一个偏置。数字一共 75 个：

| 部分 | 个数 | 怎么来的 |
|---|---:|---|
| 第一个 Linear 的权重 | 40 | 8 个神经元，每个 5 个权重：$8\times5$ |
| 第一个 Linear 的偏置 | 8 | 8 个神经元，每个 1 个 |
| 第二个 Linear 的权重 | 24 | 3 个神经元，每个 8 个权重：$3\times8$ |
| 第二个 Linear 的偏置 | 3 | 3 个神经元，每个 1 个 |
5. 第一层输出 8 个数，第二个 Linear 却要求 6 个，接不上。运行 `model(X)` 时会报 `mat1 and mat2 shapes cannot be multiplied` 的错误。

</details>

## 8. 今天的作业

在 `nlp/course45/course45_2.ipynb` 里：

1. 跑通第 2～5 节的代码，确认 Loss 和上一页一样
2. 搭出小测第 2 题的网络，用 `torch.randn(10, 5)` 当输入，验证第 3、4 题的答案
3. 搭出小测第 5 题的网络，送入 `torch.randn(10, 5)`，看报什么错，读懂报错里的两组数字

做完把代码、输出和小测答案发给我。

<details>
<summary>参考答案（做完再看）</summary>

**第 1 题**

输出和正文一样。

**第 2 题**

```python
import torch
import torch.nn as nn

model = nn.Sequential(
    nn.Linear(5, 8),
    nn.ReLU(),
    nn.Linear(8, 3),
)

print(model(torch.randn(10, 5)).shape)
print(len(list(model.parameters())))
print(sum(p.numel() for p in model.parameters()))
```

运行结果：

```text
torch.Size([10, 3])
4
75
```

**第 3 题**

```python
bad = nn.Sequential(
    nn.Linear(5, 8),
    nn.ReLU(),
    nn.Linear(6, 3),
)
bad(torch.randn(10, 5))
```

运行结果：

```text
RuntimeError: addmm: mat1 and mat2 shapes cannot be multiplied (10x8 and 6x3)
```

`10x8` 是第一层（加 ReLU）的输出：10 条数据，每条 8 个数。`6x3` 是第二个 Linear 转置后的权重，它要求每条 6 个数。8 对不上 6。

</details>
