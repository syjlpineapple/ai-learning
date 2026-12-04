---
kind: lesson
outline: [2, 2]
time: 45 分钟
uses: [nn.Module, "__init__ 与 forward", "super().__init__()", named_parameters]
---

# 第 45 课（三）：nn.Module

上一页的 `nn.Sequential` 很方便，但它只能做一件事：**一层接一层，按顺序往下传。**

第 46 课要做的评论分类模型，中间有一步是：把一句话里每个字的向量，**求平均**，变成一个向量。这一步不是现成的层，放不进 `nn.Sequential`。

这时候，就要**自己写一个模型**。PyTorch 里自己写模型的方法，就是写一个类，继承 **`nn.Module`**。

## 1. nn.Module 是什么？

`nn.Module` 是 PyTorch 里**所有层和模型的「父类」**。

你用过的 `nn.Linear`、`nn.ReLU`、`nn.Sequential`，都是继承 `nn.Module` 写出来的。所以它们都能：

- 像函数一样调用：`layer(X)`
- 交出参数：`layer.parameters()`

你自己写的模型继承了 `nn.Module`，也就自动有了这些本事。

继承你在 AI 课里写过：[Day 14](../../ai/1_Python基础/day14_错误语义与异常继承.md) 写的异常类，就是 `class 名字(父类):`。

## 2. 写第一个模型

把第 43 课的网络写成一个类：

新建 `nlp/course45/course45_3.ipynb`：

```python
import torch
import torch.nn as nn


class ReviewNet(nn.Module):
    def __init__(self):
        super().__init__()
        self.hidden = nn.Linear(2, 2)
        self.output = nn.Linear(2, 1)

    def forward(self, x):
        h = torch.relu(self.hidden(x))
        return self.output(h)
```

一行一行看：

| 代码 | 作用 |
|---|---|
| `class ReviewNet(nn.Module):` | 定义一个模型，继承 `nn.Module` |
| `def __init__(self):` | 准备模型要用的层 |
| `super().__init__()` | 先让 `nn.Module` 做好它自己的准备 |
| `self.hidden = nn.Linear(2, 2)` | 隐藏层，挂在 `self` 上 |
| `self.output = nn.Linear(2, 1)` | 输出层，挂在 `self` 上 |
| `def forward(self, x):` | 写数据怎么一步步算出结果 |

可以这样记：

- **`__init__`：准备零件**
- **`forward`：把零件用起来**

`forward` 的意思是「向前」，写的就是前向传播。这里的 `forward` 和上一页 `output(torch.relu(hidden(X)))` 做的是同一件事。

`__init__` 你在 [AI 课 Day 20](../../ai/2_网络请求与配置/day20_APIClient与分层.md) 写 `APIClient` 时用过：在 `__init__` 里把 `Session` 建好，以后每次调用都用它。这里也一样：层在 `__init__` 里建好一次，以后每次 `forward` 都用它。

### super().__init__() 是做什么的？

`nn.Module` 在初始化时，会准备一个「登记簿」。

之后每写一句 `self.hidden = nn.Linear(...)`，它就把这一层记到登记簿上。`parameters()` 就是照着登记簿，把所有层的参数找出来的。

所以 `super().__init__()` **必须写，而且必须写在最前面**。第 5 节会看到不写的后果。

## 3. 创建模型，看看里面有什么

```python
model = ReviewNet()
print(model)

for name, p in model.named_parameters():
    print(name, p.shape)
```

运行结果：

```text
ReviewNet(
  (hidden): Linear(in_features=2, out_features=2, bias=True)
  (output): Linear(in_features=2, out_features=1, bias=True)
)
hidden.weight torch.Size([2, 2])
hidden.bias torch.Size([2])
output.weight torch.Size([1, 2])
output.bias torch.Size([1])
```

这里：

- `print(model)` 显示的 `hidden`、`output`，就是你在 `__init__` 里起的名字
- `named_parameters()` 和 `parameters()` 一样交出参数，但每个参数**带着名字**：「层的名字.参数的名字」

### 调用模型

把权重换成熟悉的那组，再调用：

```python
model.hidden.weight = nn.Parameter(torch.tensor([[2.0, -3.0], [1.0, 1.0]]))
model.hidden.bias = nn.Parameter(torch.tensor([0.5, 0.0]))
model.output.weight = nn.Parameter(torch.tensor([[1.0, -1.0]]))
model.output.bias = nn.Parameter(torch.tensor([0.5]))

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

注意：我们写的方法叫 `forward`，可调用时写的是 `model(X)`，不是 `model.forward(X)`。

`model(X)` 会自动去调用 `forward`，同时还会做一些 PyTorch 内部需要的事情。所以**永远写 `model(X)`**。

### 训练

训练循环和上一页一个字都不用改：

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

还是同样的结果。到这里一共有三种写法，算的都是同一个网络：

| 写法 | 在哪一页 |
|---|---|
| 自己写 `W1`、`b1`、`W2`、`b2` | optimizer 与训练循环 |
| 用 `nn.Linear`、`nn.Sequential` | 前两页 |
| 自己写一个继承 `nn.Module` 的类 | 这一页 |

## 4. 让模型的大小可以设置

现在 `ReviewNet` 只能是「2 个输入、2 个神经元、1 个输出」。给 `__init__` 加几个参数，就能搭不同大小的网络：

```python
class ReviewNet(nn.Module):
    def __init__(self, n_input, n_hidden, n_output):
        super().__init__()
        self.hidden = nn.Linear(n_input, n_hidden)
        self.output = nn.Linear(n_hidden, n_output)

    def forward(self, x):
        h = torch.relu(self.hidden(x))
        return self.output(h)


small = ReviewNet(2, 2, 1)
big = ReviewNet(3000, 64, 2)
print(small)
print(big)
print(sum(p.numel() for p in small.parameters()), sum(p.numel() for p in big.parameters()))
```

运行结果：

```text
ReviewNet(
  (hidden): Linear(in_features=2, out_features=2, bias=True)
  (output): Linear(in_features=2, out_features=1, bias=True)
)
ReviewNet(
  (hidden): Linear(in_features=3000, out_features=64, bias=True)
  (output): Linear(in_features=64, out_features=2, bias=True)
)
9 192194
```

同一个类，`small` 有 9 个参数，`big` 有 19 万多个。第 45 课（五）就用这个类。

## 5. 两个常见错误

### 错误 1：忘了写 super().__init__()

```python
class Broken(nn.Module):
    def __init__(self):
        self.hidden = nn.Linear(2, 2)


Broken()
```

运行结果：

```text
AttributeError: cannot assign module before Module.__init__() call
```

意思是：登记簿还没准备好（没调用 `Module.__init__()`），就往上面挂层了。

### 错误 2：把层放进普通的列表

```python
class ListNet(nn.Module):
    def __init__(self):
        super().__init__()
        self.layers = [nn.Linear(2, 2), nn.Linear(2, 1)]

    def forward(self, x):
        return self.layers[1](torch.relu(self.layers[0](x)))


m = ListNet()
print("Parameter 个数:", len(list(m.parameters())))
torch.optim.SGD(m.parameters(), lr=0.05)
```

运行结果：

```text
Parameter 个数: 0
ValueError: optimizer got an empty parameter list
```

`nn.Module` 只登记**直接挂在 `self` 上的层**，看不到普通列表里面的东西。`parameters()` 一个都找不到，优化器就报错了：参数列表是空的。

**记住：每一层都单独挂在 `self` 上，比如 `self.hidden = ...`。**

## 6. 小测

**1.** 自己写的模型，要继承哪个类？

**2.** `__init__` 和 `forward` 里分别写什么？

**3.** 调用模型应该写 `model(X)` 还是 `model.forward(X)`？

**4.** `ReviewNet(5, 8, 3)` 一共有多少个参数（数字）？`parameters()` 交出几个 Parameter？输入形状 `(10, 5)`，输出形状是多少？

**5.** 下面的代码会出什么问题？

```python
class MyNet(nn.Module):
    def __init__(self):
        self.layer = nn.Linear(3, 1)
        super().__init__()
```

<details>
<summary>答案</summary>

1. `nn.Module`。
2. `__init__` 里建好要用的层，挂到 `self` 上；`forward` 里写数据怎么一步步算出结果。
3. `model(X)`。
4. 75 个数。隐藏层 `nn.Linear(5, 8)`：权重 $8\times5=40$ 个、偏置 8 个；输出层 `nn.Linear(8, 3)`：权重 $3\times8=24$ 个、偏置 3 个；$40+8+24+3=75$。Parameter 是 4 个（两层各一个权重、一个偏置）。输出 `(10, 3)`。
5. `super().__init__()` 写在了挂层的后面。执行到 `self.layer = ...` 时，登记簿还没准备好，会报 `AttributeError: cannot assign module before Module.__init__() call`。

</details>

## 7. 今天的作业

在 `nlp/course45/course45_3.ipynb` 里：

1. 跑通第 2、3 节的代码，确认 Loss 和上一页一样
2. 用第 4 节的 `ReviewNet` 创建 `ReviewNet(5, 8, 3)`，验证小测第 4 题
3. 写出小测第 5 题的代码，运行，看是不是你说的错误

做完把代码、输出和小测答案发给我。

<details>
<summary>参考答案（做完再看）</summary>

**第 1 题**

输出和正文一样。

**第 2 题**

`ReviewNet` 的定义用第 4 节那个（带三个参数的）：

```python
q = ReviewNet(5, 8, 3)
print(sum(p.numel() for p in q.parameters()), len(list(q.parameters())))
print(q(torch.randn(10, 5)).shape)
```

运行结果：

```text
75 4
torch.Size([10, 3])
```

**第 3 题**

```python
class MyNet(nn.Module):
    def __init__(self):
        self.layer = nn.Linear(3, 1)
        super().__init__()


MyNet()
```

运行结果：

```text
AttributeError: cannot assign module before Module.__init__() call
```

</details>
