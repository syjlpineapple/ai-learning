---
kind: lesson
outline: [2, 2]
time: 45 分钟
uses: [nn.Module, "__init__ 与 forward", "super().__init__()", named_parameters]
---

# 第 45 课（三）：nn.Module

## 1. 算完分数，还要用到原始输入

上一页的评论模型用 `nn.Sequential` 把 `Linear → ReLU → Linear` 串起来，每条评论得到一个分数。现在给打分加一条规则：**评论里只要有「太慢」，就从原来的分数再扣 `0.5`。** 例如「太慢了」原来是 `-0.5`，加上规则后是 `-1.0`。没有「太慢」的评论保留原分。

扣分这一步需要同时拿到两个值：**原来算出的分数**和**原始输入里的「太慢」标记**。原来的 `nn.Sequential` 每一步只把输出交给下一步，最后传出来的是分数。直接在这串层的末尾接一步，接到的也是分数，所以还要有一处保留原始输入。

可以在模型外先算分再扣分，也可以把这两步写进普通函数。用普通函数时，训练代码要调用这个函数算预测，再从里面用到的模型取训练参数。我们希望整套打分流程由**同一个模型对象**负责，照样用 `model(X)` 得到最终分数，用 `model.parameters()` 取训练参数。

### nn.Module 是什么

**`nn.Module` 是 PyTorch 用来定义神经网络层和模型的基类。** `nn.Linear` 是一个线性层，`nn.ReLU` 是一个激活层，`nn.Sequential` 把多个模块串起来。它们都继承了 `nn.Module`，所以单独的一层和由多层组成的模型可以用同样的方式调用。

自己写模型时，`class PenalizedReviewNet(nn.Module)` 表示 `PenalizedReviewNet` 继承了这个基类。我们写两个方法，告诉 PyTorch 模型由什么组成、输入进来后怎么算。

- **`__init__` 准备模型要用的层。** 这里把已有的 `base` 模块存为 `self.base`。PyTorch 会登记赋给 `self.base` 的模块，所以 `model.parameters()` 能找到 `base` 里面的权重和偏置。
- **`forward` 写一次计算的步骤。** 这里先用 `base` 算分，再根据原始输入扣分。调用 `model(X)` 时，PyTorch 会把 `X` 交给 `forward`，返回算好的分数。

## 2. 把扣分规则写进模型

在 `nlp/course45/course45_3.ipynb` 中运行以下代码。先装好上一页的打分模型和四条评论，作为对照。

```python
import torch
import torch.nn as nn

hidden = nn.Linear(2, 2)
output = nn.Linear(2, 1)
hidden.weight = nn.Parameter(torch.tensor([[2.0, -3.0], [1.0, 1.0]]))
hidden.bias = nn.Parameter(torch.tensor([0.5, 0.0]))
output.weight = nn.Parameter(torch.tensor([[1.0, -1.0]]))
output.bias = nn.Parameter(torch.tensor([0.5]))
base = nn.Sequential(hidden, nn.ReLU(), output)

X = torch.tensor([
    [1.0, 0.0],  # 很好吃
    [0.0, 1.0],  # 太慢了
    [1.0, 1.0],  # 好吃但是太慢
    [0.0, 0.0],  # 一般
])
```

现在把 `base` 交给自己的模块，让它负责整套计算。

```python
class PenalizedReviewNet(nn.Module):
    def __init__(self, base):
        super().__init__()
        self.base = base

    def forward(self, x):
        scores = self.base(x)     # 先算原来的分数
        slow = x[:, 1:2]          # 从原始输入取出「太慢」这一列
        return scores - 0.5 * slow


model = PenalizedReviewNet(base)
print(base(X).flatten().tolist())
print(model(X).flatten().tolist())
```

```text
[2.0, -0.5, -1.5, 1.0]
[2.0, -1.0, -2.0, 1.0]
```

`x[:, 1:2]` 保留所有行和第二列，形状和 `scores` 都是 `(4, 1)`。这样每条评论的「太慢」标记都和自己的分数对齐，第二、三条评论就各扣 `0.5`。如果写成 `x[:, 1]`，标记的形状会变成 `(4,)`，相减时每个分数会和四个标记分别计算，结果变成 `(4, 4)`。

## 3. 参数怎么交给优化器

`super().__init__()` 先让 `nn.Module` 准备好登记子模块。给 `self.base` 赋值时，PyTorch 登记了原来的 `nn.Sequential`，也能找到它里面两个线性层的权重和偏置。

```python
for name, parameter in model.named_parameters():
    print(name, tuple(parameter.shape))
```

```text
base.0.weight (2, 2)
base.0.bias (2,)
base.2.weight (1, 2)
base.2.bias (1,)
```

`base.0` 和 `base.2` 是 `base` 里的两个线性层。训练时照旧用 `torch.optim.SGD(model.parameters(), lr=0.05)`。`self.base` 引用的是刚才创建的 `base`，所以优化器更新的是那两层原有的权重和偏置。每次调用 `model(X)` 都用当时的权重先算分，再按固定规则扣分。

## 4. 用同样的写法搭普通网络

还可以把两个 `nn.Linear` 直接保存在模型里。下面的 `ReviewNet` 实现原来的 `Linear → ReLU → Linear`，并允许指定输出几个分数。下一页会用它输出两类各自的分数。

```python
class ReviewNet(nn.Module):
    def __init__(self, n_input=2, n_hidden=2, n_output=1):
        super().__init__()
        self.hidden = nn.Linear(n_input, n_hidden)
        self.output = nn.Linear(n_hidden, n_output)

    def forward(self, x):
        z = self.hidden(x)
        h = torch.relu(z)
        return self.output(h)


one_score = ReviewNet(2, 2, 1)
two_scores = ReviewNet(2, 2, 2)
print(one_score(X).shape)   # torch.Size([4, 1])
print(two_scores(X).shape)  # torch.Size([4, 2])
```

`two_scores` 给每条评论两个分数。下一页会用这个 `ReviewNet`，把第一列作为差评分数，第二列作为好评分数，再用正确类别来算 Loss。

## 5. 两个常见错误

<details>
<summary>忘了先调用 super().__init__()</summary>

给 `self.hidden` 赋一个 `nn.Linear` 时，PyTorch 要登记这个子模块。`super().__init__()` 要在登记之前执行，否则会报 `AttributeError: cannot assign module before Module.__init__() call`。

</details>

<details>
<summary>把层藏在普通 Python 列表里</summary>

`self.layers = [nn.Linear(2, 2), nn.Linear(2, 1)]` 赋给 `self` 的是普通列表，列表中的两层不会自动登记。用 `self.hidden` 和 `self.output` 分别保存层，或把这些层放进一个挂在 `self` 上的 `nn.Sequential`，`parameters()` 就能找到它们。

</details>

## 6. 小测

1. 给评论扣分时，除了原模型的分数，还需要哪一个值？它从哪里来？
2. `PenalizedReviewNet` 里没有新建线性层，为什么 `model.parameters()` 还能拿到参数？
3. 给 `ReviewNet(5, 8, 3)` 输入形状为 `(10, 5)` 的张量，输出形状是多少？这个模型有几个 `Parameter`，里面共装了多少个数？

<details>
<summary>答案</summary>

1. 还需要「太慢」的标记。`forward` 从原始输入 `x` 的第二列取出它。
2. 原来的 `nn.Sequential` 保存在 `self.base` 上，PyTorch 会登记它并找到里面线性层的参数。
3. 输出形状为 `(10, 3)`。两层各有一个权重、一个偏置，共 4 个 `Parameter`。大小分别为 `8 × 5`、`8`、`3 × 8`、`3`，一共有 75 个数。

</details>

## 7. 今天的作业

在 `nlp/course45/course45_3.ipynb` 中跑通第 2～4 节。把扣分从 `0.5` 改成 `1.0`，重跑第 2 节的第二段代码，看看哪两条评论的分数会变。然后用 `example = ReviewNet(5, 8, 3)` 创建模型，用 `example(torch.randn(10, 5)).shape` 和 `sum(p.numel() for p in example.parameters())` 验证小测第 3 题。
