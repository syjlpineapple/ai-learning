---
kind: lesson
outline: [2, 2]
time: 50 分钟
uses: [logits, softmax, 交叉熵, nn.CrossEntropyLoss, argmax]
---

# 第 45 课（四）：softmax 与交叉熵

到现在为止，我们的网络输出**一个分数**，Loss 用**平方误差**。

这个网络一直是同一个：输入 2 个数（$x_1$ 有没有「好吃」，$x_2$ 有没有「太慢」，有记 1，没有记 0），隐藏层 2 个神经元，接 ReLU，输出层 1 个神经元，给出一个分数 $\hat y$。好评的答案记 $y=1$，差评记 $y=0$，Loss 是 $(\hat y-y)^2$。

[前向传播](./lesson43_4_前向传播.md)那一页说过：分类问题有更合适的 Loss，到时候再学。这一页就来学它。学完以后，我们的网络就是一个真正的分类模型了。

## 1. 平方误差有什么问题？

看前向传播那一页手算过的「很好吃」：

| 评论 | 真实答案 | 预测 $\hat y$ | Loss $(\hat y-y)^2$ |
|---|---:|---:|---:|
| 很好吃 | 1（好评） | 2 | 1 |

这两个数是这样来的（那一页设好的权重，这里写全了，不用回去看）：

- 输入 $x=[1,\ 0]$
- 隐藏层：神经元 1 是 $2\times1+(-3)\times0+0.5=2.5$，神经元 2 是 $1\times1+1\times0+0=1$
- ReLU：两个数都大于 0，不变，还是 $[2.5,\ 1]$
- 输出层：$\hat y=1\times2.5+(-1)\times1+0.5=2$
- Loss：$(2-1)^2=1$

预测是 2，比 1 还大，说明模型**非常确定**这是好评。它判断对了。

可平方误差还是给了 1 的 Loss，要它把 2 往回拉到 1。

问题在于：**平方误差只会让预测去「凑」1 和 0 这两个数。** 可我们其实不关心分数是不是正好等于 1，只关心它判断得对不对、有多大把握。

分类问题要换一种思路：

1. 让模型输出**每一类的分数**
2. 把分数变成**每一类的概率**
3. 看**正确那一类的概率**有多大，越大越好

这三步，分别对应下面的 logits、softmax 和交叉熵。

## 2. 每一类一个分数：logits

好评差评是两类，我们约定：

| 类别编号 | 意思 |
|---:|---|
| 0 | 差评 |
| 1 | 好评 |

网络的输出层改成 **2 个神经元**：第 1 个输出差评的分数，第 2 个输出好评的分数。

比如某条评论，网络输出：

$$
[2.0,\ 0.5]
$$

差评分数 2.0，好评分数 0.5。差评的分数更高，判为差评。

这种还没变成概率的分数，叫 **logits**。它可以是任何数，正的、负的都行。

## 3. 分数变概率：softmax

分数只能比大小，看不出「有多大把握」。要把它变成概率，用 **softmax**：

$$
P(\text{第 }i\text{ 类})=\frac{e^{z_i}}{e^{z_1}+e^{z_2}+\cdots}
$$

这里 $z_1,\ z_2,\ \ldots$ 是每一类的分数（logits），$z_i$ 是第 $i$ 类的分数，$e\approx2.718$。

意思是：每个分数先取 $e$ 的次方，再除以它们的总和。

### 手算一次

分数是 $[2.0,\ 0.5]$：

**第一步：取 $e$ 的次方**

$$
e^{2.0}\approx7.389,\qquad e^{0.5}\approx1.649
$$

**第二步：加起来**

$$
7.389+1.649=9.038
$$

**第三步：各自除以总和**

$$
P(\text{差评})=\frac{7.389}{9.038}\approx0.818,\qquad P(\text{好评})=\frac{1.649}{9.038}\approx0.182
$$

### 用 PyTorch 算

新建 `nlp/course45/course45_4.ipynb`：

```python
import torch
import torch.nn as nn

logits = torch.tensor([2.0, 0.5])         # 差评分数 2.0，好评分数 0.5
probs = torch.softmax(logits, dim=0)      # 手算的三步（取 e 的次方、求和、各自相除）一次做完

print("probs:", probs)
print("和:", probs.sum())                 # 检查两个概率加起来是不是 1
```

运行结果：

```text
probs: tensor([0.8176, 0.1824])
和: tensor(1.0000)
```

和手算一样。`dim=0` 表示沿着第 0 维算，这里只有一维，现在先照着写，第 5 节再解释。

softmax 的三个特点：

- 每个概率都在 0 到 1 之间
- **所有概率加起来等于 1**
- 分数越高，概率越大

### 它和 Sigmoid 是什么关系？

两类的时候，softmax 和 Sigmoid 其实是一回事。

在[从逻辑回归到神经元](./lesson43_1_从逻辑回归到神经元.md)那一页，只有一个神经元，它给「很好吃」算出一个分数 $z=2\times1+(-3)\times0+0.5=2.5$，再用 Sigmoid $\dfrac{1}{1+e^{-z}}$ 变成好评概率 0.924。那时只有**一个**分数，代表好评。

现在要两个分数。想比较两种算法，就让 softmax 的情况和那时一样：差评分数定成 0（相当于没有），好评分数还是 2.5。按 softmax 公式算好评的概率：

**第一步：代入公式**

$$
P(\text{好评})=\frac{e^{2.5}}{e^{0}+e^{2.5}}=\frac{e^{2.5}}{1+e^{2.5}}
$$

（$e^0=1$，任何数的 0 次方都是 1。）

**第二步：分子分母同时除以 $e^{2.5}$**

$$
P(\text{好评})=\frac{1}{e^{-2.5}+1}=\frac{1}{1+e^{-2.5}}
$$

（$1\div e^{2.5}=e^{-2.5}$。）

这正好是 Sigmoid 的公式，$z=2.5$。所以两种算法应该得到同一个数。用代码对一下：

```python
print(torch.softmax(torch.tensor([0.0, 2.5]), dim=0))   # 两个分数：差评 0，好评 2.5
print(torch.sigmoid(torch.tensor(2.5)))                 # 一个分数 2.5，直接用 Sigmoid
```

运行结果：

```text
tensor([0.0759, 0.9241])
tensor(0.9241)
```

好评概率都是 0.924。

区别是：Sigmoid 只能处理两类，softmax 可以处理任意多类。以后做多分类（比如判断评论说的是口味、速度还是价格），用的都是 softmax。

## 4. 衡量对错：交叉熵

有了概率，Loss 怎么算？**看正确那一类的概率。**

$$
L=-\log(\text{正确类别的概率})
$$

$\log$ 是对数（这里是以 $e$ 为底的自然对数）。你不用会算对数，只需要知道 $-\log(p)$ 长什么样：

| 正确类别的概率 $p$ | 交叉熵 $-\log(p)$ | 对比：平方误差 $(1-p)^2$ |
|---:|---:|---:|
| 0.9 | 0.105 | 0.01 |
| 0.5 | 0.693 | 0.25 |
| 0.1 | 2.303 | 0.81 |
| 0.01 | 4.605 | 0.98 |

拿第一行看怎么算：正确类别的概率 $p=0.9$，交叉熵是 $-\log(0.9)\approx-(-0.105)=0.105$；平方误差是拿概率去凑 1，$(1-0.9)^2=0.01$。对数的值可以用 `math.log(0.9)` 算出来。

规律：

- $p$ 接近 1（判断对了、很有把握），Loss 接近 0
- $p$ 越小，Loss 越大
- **$p$ 很小的时候（很有把握地判断错了），交叉熵的惩罚特别重**：$p=0.01$ 时是 4.6，而平方误差最多只有 1

所以交叉熵会逼着模型「对就要对得有把握，错了要付出很大代价」。这个 Loss 叫**交叉熵**（Cross Entropy）。

你在[第一个文本分类模型](../2_传统机器学习/lesson28_第一个文本分类模型.md)里用过 sklearn 的 `LogisticRegression`，它在内部用的也是这个 Loss，再加上[正则化](../2_传统机器学习/lesson31_正则化.md)那一页学的惩罚项（权重越大，罚得越多，用来防止过拟合）。

## 5. 一次算一批

3 条评论，网络输出 3 行、每行 2 个分数：

```python
logits = torch.tensor([
    [2.0, 0.5],    # 第 1 条
    [0.0, 1.0],    # 第 2 条
    [1.0, 3.0],    # 第 3 条
])
labels = torch.tensor([0, 1, 0])   # 每条的正确类别：差评、好评、差评

probs = torch.softmax(logits, dim=1)   # 每一行各自做 softmax，形状还是 3 行 2 列
print("probs:")
print(probs)
```

这里：

- `labels` 是每条的**正确类别编号**：第 1 条差评（0），第 2 条好评（1），第 3 条差评（0）
- `dim=1` 表示沿着第 1 维算，也就是**每一行各算各的 softmax**。每一行是一条评论，所以每条评论的两个概率加起来是 1

运行结果：

```text
probs:
tensor([[0.8176, 0.1824],
        [0.2689, 0.7311],
        [0.1192, 0.8808]])
```

取出每条评论**正确类别**的概率，算交叉熵：

```python
# probs[行, 列]：第几条评论、第几类的概率
# 第 1 条正确类别是 0 → probs[0, 0]；第 2 条是 1 → probs[1, 1]；第 3 条是 0 → probs[2, 0]
p_correct = torch.tensor([probs[0, 0], probs[1, 1], probs[2, 0]])
print("正确类别的概率:", p_correct)

manual = -torch.log(p_correct)    # 每个概率各自算 -log，得到每条的 Loss
print("每条的 Loss:", manual)
print("手算平均:", manual.mean())  # 3 条的 Loss 取平均
```

这里：

- `probs[0, 0]`：逗号前是行号，逗号后是列号，都从 0 开始数。行是第几条评论，列是第几类。每条评论要取哪一列，看 `labels` 里它的正确类别编号：`labels` 是 `[0, 1, 0]`，所以三条分别取第 0、1、0 列
- `torch.log`：对每个数取自然对数，前面加负号就是交叉熵 $-\log(p)$。比如第 1 条：$-\log(0.8176)\approx0.2014$
- `manual.mean()`：3 条的平均，$(0.2014+0.3133+2.1269)\div3\approx0.8805$

运行结果：

```text
正确类别的概率: tensor([0.8176, 0.7311, 0.1192])
每条的 Loss: tensor([0.2014, 0.3133, 2.1269])
手算平均: tensor(0.8805)
```

| 评论 | 正确类别 | 正确类别的概率 | Loss | 说明 |
|---|---:|---:|---:|---|
| 第 1 条 | 0 | 0.818 | 0.201 | 判对了 |
| 第 2 条 | 1 | 0.731 | 0.313 | 判对了，把握小一点 |
| 第 3 条 | 0 | 0.119 | 2.127 | 判错了，Loss 很大 |

### 用 nn.CrossEntropyLoss

PyTorch 把上面这些步骤做成了一个现成的 Loss：

```python
loss_fn = nn.CrossEntropyLoss()                     # 先创建 Loss，后面像函数一样调用
print("CrossEntropyLoss:", loss_fn(logits, labels))  # 交给它的是 softmax 之前的 logits
```

运行结果：

```text
CrossEntropyLoss: tensor(0.8805)
```

和手算的平均一样。

**`nn.CrossEntropyLoss` 一步做了三件事：softmax、取出正确类别的概率、算 $-\log$ 再求平均。** 你只要把 logits 和正确类别编号交给它。

### 怎么得到预测的类别？

每一行，哪个分数大，就是哪一类：

```python
print("预测类别:", logits.argmax(dim=1))
```

运行结果：

```text
预测类别: tensor([0, 1, 1])
```

`argmax` 是「最大值在第几个」。`dim=1` 还是每一行各算各的。第 3 条预测成了 1（好评），而正确答案是 0，这就是它 Loss 很大的原因。

## 6. 两个常见错误

### 错误 1：类别编号写成小数

```python
loss_fn(logits, torch.tensor([0.0, 1.0, 0.0]))
```

运行结果：

```text
RuntimeError: expected target dtype to be Long or Byte, but got Float
```

正确类别必须是**整数**（Long 就是 `int64`）。写成 `torch.tensor([0, 1, 0])` 就对了。

这和 [Tensor](./lesson44_1_Tensor.md) 那一页说的正好相反：那一页说输入和参数都要写成小数（`1.0`、`0.0`），因为参数要一点一点地调；而**类别编号是用来「取第几列」的，所以要写整数**。

### 错误 2：自己先做了 softmax

```python
print(loss_fn(torch.softmax(logits, dim=1), labels))
```

运行结果：

```text
tensor(0.6862)
```

不报错，但结果是 0.6862，不是正确的 0.8805。

因为 `nn.CrossEntropyLoss` 里面**已经做了一次 softmax**，你再做一次，就做了两次，结果就错了。

拿第 1 条看：第一次 softmax 得到 $[0.8176,\ 0.1824]$。`nn.CrossEntropyLoss` 把它当成分数，再做一次 softmax，变成大约 $[0.6537,\ 0.3463]$。正确类别的概率从 0.818 被压成了 0.654，Loss 也就不对了。

**记住：交给 `nn.CrossEntropyLoss` 的，是模型直接输出的 logits，不要自己先 softmax。** softmax 只在你想看概率的时候用。

## 7. 用交叉熵训练我们的网络

把开头说的那个网络改成输出 2 个分数，用交叉熵训练。隐藏层用 4 个神经元，权重用随机的初始值。

数据还是那 4 条评论：

| 评论 | $x_1$（好吃） | $x_2$（太慢） | 正确类别 |
|---|---:|---:|---:|
| 很好吃 | 1 | 0 | 1（好评） |
| 太慢了 | 0 | 1 | 0（差评） |
| 好吃但是太慢 | 1 | 1 | 0（差评） |
| 一般 | 0 | 0 | 1（好评） |

「一般」算好评，是前向传播那一页作业里定的，后面几页一直沿用。

`ReviewNet` 就是 [nn.Module](./lesson45_3_nnModule.md) 那一页写的、可以设置大小的版本（三个参数：输入几个数、隐藏层几个神经元、输出几个分数），这里原样写全了：

```python
# ---------- 模型：和 nn.Module 那一页的 ReviewNet 一样 ----------
class ReviewNet(nn.Module):
    def __init__(self, n_input, n_hidden, n_output):
        super().__init__()
        self.hidden = nn.Linear(n_input, n_hidden)    # 隐藏层：n_input 个数进，n_hidden 个数出
        self.output = nn.Linear(n_hidden, n_output)   # 输出层：n_hidden 个数进，n_output 个分数出

    def forward(self, x):
        h = torch.relu(self.hidden(x))                # 隐藏层算完，过 ReLU
        return self.output(h)                         # 输出层给出每一类的分数（logits）


# ---------- 数据：4 条评论 ----------
X = torch.tensor([
    [1.0, 0.0],   # 很好吃
    [0.0, 1.0],   # 太慢了
    [1.0, 1.0],   # 好吃但是太慢
    [0.0, 0.0],   # 一般
])
labels = torch.tensor([1, 0, 0, 1])   # 正确类别编号，整数：好评、差评、差评、好评

# ---------- 准备训练 ----------
torch.manual_seed(0)                  # 固定随机数，初始权重每次都一样
model = ReviewNet(2, 4, 2)            # 2 个输入，隐藏层 4 个神经元，2 个分数（差评、好评）
optimizer = torch.optim.SGD(model.parameters(), lr=0.5)
loss_fn = nn.CrossEntropyLoss()

# ---------- 训练循环：固定的五行 ----------
for step in range(201):
    optimizer.zero_grad()             # 清空上一步的梯度
    logits = model(X)                 # 前向传播：4 行 2 列的分数
    loss = loss_fn(logits, labels)    # 交叉熵，直接交 logits，不先 softmax
    loss.backward()                   # 反向传播，算出每个参数的梯度
    optimizer.step()                  # 更新参数
    if step % 40 == 0:
        print(f"第 {step} 步  Loss = {loss.item():.4f}")

# ---------- 训练完，看结果 ----------
logits = model(X)
print("概率:")
print(torch.softmax(logits, dim=1))   # 想看概率，才自己做 softmax
print("预测:", logits.argmax(dim=1))  # 每行分数大的那一类
```

和上一页 [nn.Module](./lesson45_3_nnModule.md) 的训练比，最主要的是这三处：

| 上一页 | 这一页 |
|---|---|
| `ReviewNet(2, 2, 1)`，2 个输入、2 个隐藏神经元，输出 1 个分数 | `ReviewNet(2, 4, 2)`，输出 2 个分数 |
| 答案 `y = [[1.0], [0.0], [0.0], [1.0]]` | 类别编号 `labels = [1, 0, 0, 1]`，整数 |
| `((y_hat - y) ** 2).mean()` | `loss_fn(logits, labels)` |

另外两处小的不同：上一页把权重手动设成了前向传播那一页的那组数，这一页用随机初始值；学习率从 0.05 改成了 0.5。

`torch.manual_seed(0)` 是固定随机数，让你运行的结果和这里一样。

运行结果：

```text
第 0 步  Loss = 0.7200
第 40 步  Loss = 0.0231
第 80 步  Loss = 0.0074
第 120 步  Loss = 0.0041
第 160 步  Loss = 0.0027
第 200 步  Loss = 0.0020
概率:
tensor([[0.0025, 0.9975],
        [0.9988, 0.0012],
        [0.9986, 0.0014],
        [0.0030, 0.9970]], grad_fn=<SoftmaxBackward0>)
预测: tensor([1, 0, 0, 1])
```

四条全部判对，而且每条正确类别的概率都在 0.99 以上。比如第 1 条「很好吃」正确类别是 1（好评），看第一行的第二个数：0.9975。

概率后面的 `grad_fn=<SoftmaxBackward0>` 是 PyTorch 记下的「这个结果最后一步是 softmax」，就是[梯度会累加](./lesson44_3_梯度会累加.md)那一页讲的计算图里的记录，不影响看数。

## 8. 小测

**1.** logits 是什么？

**2.** `torch.softmax(torch.tensor([1.0, 1.0]), dim=0)` 的结果是多少？为什么？

**3.** 分数 `[3.0, 1.0]` 和 `[12.0, 10.0]`，softmax 以后的概率一样吗？

**4.** 正确类别的概率是 0.8，交叉熵 Loss 大约是多少？

- A. 0.22
- B. 0.8
- C. 1.6

**5.** `logits` 是 `[[0.2, 1.5], [3.0, -1.0], [0.0, 0.1]]`，`logits.argmax(dim=1)` 是什么？

**6.** 交给 `nn.CrossEntropyLoss` 的类别编号，为什么写 `[1, 0, 0, 1]` 而不是 `[1.0, 0.0, 0.0, 1.0]`？

<details>
<summary>答案</summary>

1. 模型输出的每一类的分数，还没变成概率，可以是任何数。
2. `[0.5, 0.5]`。两个分数一样，概率也一样，加起来是 1。
3. 一样，都是 `[0.8808, 0.1192]`。softmax 只看分数之间**差多少**，两组都差 2。
4. A。$-\log(0.8)\approx0.223$。
5. `tensor([1, 0, 1])`。每一行最大的数在第几个：第 1 行 1.5 最大（第 1 个），第 2 行 3.0 最大（第 0 个），第 3 行 0.1 最大（第 1 个）。
6. 类别编号必须是整数（Long），写成小数会报 `expected target dtype to be Long or Byte, but got Float`。

</details>

## 9. 今天的作业

在 `nlp/course45/course45_4.ipynb` 里：

1. 跑通第 3、5 节的代码，**先手算** `[2.0, 0.5]` 的 softmax，再和运行结果对照
2. 验证小测第 2、3、5 题
3. 跑通第 7 节的训练

做完把代码、手算过程、输出和小测答案发给我。

<details>
<summary>参考答案（做完再看）</summary>

**第 1 题**

手算见第 3 节：$e^{2.0}\approx7.389$，$e^{0.5}\approx1.649$，总和 9.038，概率 0.818 和 0.182。运行结果和正文一样。

**第 2 题**

```python
print(torch.softmax(torch.tensor([1.0, 1.0]), dim=0))
print(torch.softmax(torch.tensor([3.0, 1.0]), dim=0), torch.softmax(torch.tensor([12.0, 10.0]), dim=0))
print(torch.tensor([[0.2, 1.5], [3.0, -1.0], [0.0, 0.1]]).argmax(dim=1))
```

运行结果：

```text
tensor([0.5000, 0.5000])
tensor([0.8808, 0.1192]) tensor([0.8808, 0.1192])
tensor([1, 0, 1])
```

**第 3 题**

输出和正文第 7 节一样。

</details>
