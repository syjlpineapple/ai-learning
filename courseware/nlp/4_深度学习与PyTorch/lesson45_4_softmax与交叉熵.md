---
kind: lesson
outline: [2, 2]
time: 50 分钟
uses: [logits, softmax, 交叉熵, nn.CrossEntropyLoss, argmax]
---

# 第 45 课（四）：softmax 与交叉熵

上一页最后运行 `ReviewNet(2, 2, 2)`，只看了输出形状 `(4, 2)`。这次把四行数字都打印出来：每行是一条评论，第一列是差评分数，第二列是好评分数。分数较高的那列就是预测类别。 [上一节的 ReviewNet](./lesson45_3_nnModule.md#_4-用同样的写法搭普通网络)

## 1. 模型开口就猜好评，怎么教它改？

### 先弄清输入、正确答案和模型分数

拿第一条「很好吃」看，同一条评论在代码里有三份数据。

| 变量 | 这一条对应的内容 |
|---|---|
| `X` | 模型的输入是 `[1.0, 0.0]`，表示有「好吃」，没有「太慢」。 |
| `labels` | 这一条的正确答案是好评，编号是 `1`。 |
| `initial_logits` | 模型训练前算出的两个分数，依次是差评分数、好评分数。 |

**`0` 代表差评、`1` 代表好评，是这门课约定的类别编号。** 也可以反过来约定，只要训练标签、模型输出列和预测结果的解读都用同一套编号。这里的标签 `1` 也就是好评分数的列下标，从 `0` 开始数。

模型直接输出的每个类别的原始分数叫 **logits**。`initial` 表示「初始」，所以 `initial_logits` 存的是模型**训练前**的原始分数，形状是 `(4, 2)`。一行对应一条评论，两列各对应一个类别。

### 为什么要先设置随机种子？

第 45 课（一）讲过，`nn.Linear` 在创建时会自动随机生成初始权重和偏置。这里第一次用 PyTorch 的 `torch.manual_seed(0)`，让大家从同一组初始参数出发，方便核对课文里的分数。 [nn.Linear 的初始值](./lesson45_1_nnLinear.md)

**随机种子**是随机数生成器的起点编号。每次在同样的环境里，先设同一个种子，再执行相同的建模代码，就能生成同一组初始参数。`0` 是这里选的种子编号，换成 `1` 会得到另一组初始参数。把 `torch.manual_seed(0)` 放在创建 `ReviewNet` 之前，因为模型一创建，里面的线性层就会初始化。

### 动手看训练前的预测

在 `nlp/course45/course45_4.ipynb` 中新建两个代码单元，按顺序运行。第一个单元准备上一页的 `ReviewNet` 和四条评论，第二个单元创建模型并打印训练前的分数。

<details>
<summary>第一个代码单元：准备模型结构和数据</summary>

```python
import torch
import torch.nn as nn


class ReviewNet(nn.Module):
    def __init__(self, n_input=2, n_hidden=2, n_output=1):
        super().__init__()
        self.hidden = nn.Linear(n_input, n_hidden)
        self.output = nn.Linear(n_hidden, n_output)

    def forward(self, x):
        z = self.hidden(x)
        h = torch.relu(z)
        return self.output(h)


X = torch.tensor([
    [1.0, 0.0],  # 很好吃
    [0.0, 1.0],  # 太慢了
    [1.0, 1.0],  # 好吃但是太慢
    [0.0, 0.0],  # 一般
])
labels = torch.tensor([1, 0, 0, 1])  # 四条评论的正确类别编号，按 X 的行顺序排列
```

</details>

第二个单元先创建模型，再用 `model(X)` 给四条评论算分。

```python
torch.manual_seed(0)  # 创建模型之前设种子，方便复现它的初始参数
model = ReviewNet(2, 2, 2)
initial_logits = model(X)  # 训练前的原始分数，4 行评论、2 列类别
print(initial_logits)
print("预测类别:", initial_logits.argmax(dim=1))  # 每行取分数最高的列下标
```

```text
tensor([[-0.2137, -0.1390],
        [-0.2152, -0.1457],
        [-0.2151, -0.1454],
        [-0.1074, -0.1035]], grad_fn=<AddmmBackward0>)
预测类别: tensor([1, 1, 1, 1])
```

对照 `labels` 看结果。四行都是下标为 `1` 的第二列分数较高，模型全猜成好评，所以只猜对两条。`grad_fn` 是第 44 课见过的计算图记录。 [梯度会累加](./lesson44_3_梯度会累加.md)

训练时，我们需要一个 Loss 来告诉模型还有多少改进空间。比如「很好吃」和「一般」都猜对了，但「一般」的两个分数几乎一样，模型只差一点就会猜成差评。**这两个预测虽然都是 `1`，训练时应该区分它们。** 可以先把每行分数换成概率，再看模型给正确类别分了多少概率。

## 2. 用 softmax 看每一类分到多少概率

看第一条「很好吃」的输出 `[-0.2137, -0.1390]`。这两个分数都是负数。**softmax** 先对每个分数取 $e$ 的次方，让结果变成正数，再各自除以这一行的总和。分数较大的类别分到的概率较大，两类概率加起来是 1。

$$
P(\text{差评})=\frac{e^{-0.2137}}{e^{-0.2137}+e^{-0.1390}}\approx 0.4813
$$

剩下的 $1-0.4813=0.5187$ 就是好评概率。同样的算法可以一次算完四条评论。

```python
initial_probs = torch.softmax(initial_logits, dim=1)
print(initial_probs)
```

```text
tensor([[0.4813, 0.5187],
        [0.4826, 0.5174],
        [0.4826, 0.5174],
        [0.4990, 0.5010]], grad_fn=<SoftmaxBackward0>)
```

`dim=1` 沿类别这一维计算，每一行用自己的两个分数做 softmax。「很好吃」的正确类别是好评，模型给它 `0.5187`；「一般」也标作好评，模型给它 `0.5010`，几乎和猜差评一样。

<details>
<summary>复习：二分类时的 softmax 和 Sigmoid</summary>

设 $z_0$ 是差评分数，$z_1$ 是好评分数。把分子、分母同时除以 $e^{z_1}$，就能看出好评概率只取决于两个分数的差。

$$
P(\text{好评})=\frac{e^{z_1}}{e^{z_0}+e^{z_1}}=\frac{1}{1+e^{-(z_1-z_0)}}
$$

右边是对分数差 $z_1-z_0$ 做 Sigmoid。第一条评论的两个分数相差约 `0.0747`，对这个差值做 Sigmoid，同样得到约 `0.5187`。 [第 43 课的 Sigmoid](./lesson43_1_从逻辑回归到神经元.md)

</details>

## 3. 用交叉熵把正确类别的概率变成 Loss

每条评论的标签告诉我们该取哪一列。比如「很好吃」的标签是 `1`，从第 0 行取第 1 列，得到 $p_{\mathrm{正确}}=0.5187$。我们希望这个概率越高，Loss 越小。分类常用的做法是取**负的自然对数**。

$$
\text{交叉熵 Loss}=-\log(p_{\mathrm{正确}})
$$

给正确类别的概率越接近 1，Loss 就越接近 0。把绝大部分概率给了错误类别时，正确类别的概率接近 0，Loss 就会很大。比如正确类别的概率是 `0.9`，Loss 约是 `0.105`；概率是 `0.1`，Loss 约是 `2.303`。

```python
first_loss = -torch.log(initial_probs[0, 1])  # 第 0 条评论，正确类别是 1
print(f"「很好吃」的 Loss: {first_loss.item():.4f}")
```

```text
「很好吃」的 Loss: 0.6565
```

| 评论 | 正确类别 | 模型给正确类别的概率 | 交叉熵 Loss |
|---|---|---:|---:|
| 很好吃 | 好评（1） | 0.5187 | 0.6565 |
| 太慢了 | 差评（0） | 0.4826 | 0.7285 |
| 好吃但是太慢 | 差评（0） | 0.4826 | 0.7286 |
| 一般 | 好评（1） | 0.5010 | 0.6912 |

「很好吃」和「一般」虽然都判对了，给正确类别更多概率的「很好吃」Loss 更小。把四条评论的 Loss 求平均，这一批的 Loss 约为 `0.7012`。表里显示的是四舍五入后的数值。

## 4. 在 PyTorch 里把分数和标签交给 Loss

`nn.CrossEntropyLoss()` 默认直接算一批的平均 Loss。交给它的是模型输出的 `initial_logits`，形状 `(4, 2)`，以及整数标签 `labels`，形状 `(4,)`。

```python
loss_fn = nn.CrossEntropyLoss()
print(f"训练前的平均 Loss: {loss_fn(initial_logits, labels).item():.4f}")
```

```text
训练前的平均 Loss: 0.7012
```

它算出的数值等同于刚才的步骤：把每行的分数换成概率，按标签取出正确类别，对这些概率算 `-log` 再求平均。现在可以把这一行放进训练循环。

<details>
<summary>检查输入时容易写错的两处</summary>

- **类别编号用整数。** 写 `torch.tensor([1, 0, 0, 1])`，让 `labels` 用 `torch.int64` 保存每条评论应该取的列号。
- **把模型的原始分数传给 Loss。** 如果传入 `initial_probs`，`loss_fn` 会把概率当成分数再换算一次，这一批的 Loss 会变成 `0.6971`。想看概率时，单独调用 `torch.softmax`。

</details>

## 5. 训练同一个模型，再看这四条评论

接着用第 1 节创建的 `model`，从刚才看到的初始权重开始训练。循环仍是前几页那五步，算 Loss 的一行改用 `loss_fn(logits, labels)`。如果想从初始状态重跑，先重跑第 1 节的第二个单元来重新创建模型。

```python
optimizer = torch.optim.SGD(model.parameters(), lr=0.5)

for step in range(201):
    optimizer.zero_grad()
    logits = model(X)
    loss = loss_fn(logits, labels)
    loss.backward()
    optimizer.step()
    if step % 40 == 0:
        print(f"第 {step} 步  Loss = {loss.item():.4f}")

final_logits = model(X)
print("训练后的概率:")
print(torch.softmax(final_logits, dim=1))
print("预测类别:", final_logits.argmax(dim=1))
```

```text
第 0 步  Loss = 0.7012
第 40 步  Loss = 0.0664
第 80 步  Loss = 0.0233
第 120 步  Loss = 0.0138
第 160 步  Loss = 0.0097
第 200 步  Loss = 0.0074
训练后的概率:
tensor([[0.0131, 0.9869],
        [0.9983, 0.0017],
        [0.9983, 0.0017],
        [0.0131, 0.9869]], grad_fn=<SoftmaxBackward0>)
预测类别: tensor([1, 0, 0, 1])
```

第 0 步的 `0.7012` 就是前面算出的平均 Loss。训练完成后，「太慢了」从猜好评变成猜差评，差评概率从 `0.4826` 升到 `0.9983`；一开始就猜对的「很好吃」，好评概率也从 `0.5187` 升到 `0.9869`。

这四条都是模型训练时见过的评论。下一页换成真实的外卖评论，用训练集更新参数，再用训练时没见过的测试集算准确率。 [第一个神经网络分类器](./lesson45_5_第一个神经网络分类器.md)

## 6. 小测

1. 模型输出形状是 `(4, 2)`，标签是 `[1, 0, 0, 1]`。要算「好吃但是太慢」的 Loss，该取概率表的哪一行、哪一列？
2. 两条评论都判对了，一条给正确类别的概率是 `0.8`，另一条是 `0.6`，哪条 Loss 更小？
3. 从 `final_logits` 出发，预测类别、查看概率、训练时算 Loss 分别怎么写？

<details>
<summary>答案</summary>

1. 第 2 行、第 0 列，从 0 开始数。第三条的正确类别是差评，编号是 `0`。
2. 给 `0.8` 的那条 Loss 更小，$-\log(0.8)\approx0.223$，$-\log(0.6)\approx0.511$。
3. 分别用 `final_logits.argmax(dim=1)`、`torch.softmax(final_logits, dim=1)` 和 `loss_fn(final_logits, labels)`。

</details>

## 7. 今天的作业

1. 按顺序运行第 1～5 节，确认训练前的平均 Loss 和训练第 0 步的 Loss 都是 `0.7012`。
2. 用训练后的概率表读出「好吃但是太慢」的差评概率，再用 `-torch.log` 算这条评论的 Loss，和训练前的 `0.7286` 对照。

<details>
<summary>第 2 题参考</summary>

```python
final_probs = torch.softmax(final_logits, dim=1)
p_correct = final_probs[2, 0]  # 第 3 条评论，正确类别是差评
print(f"差评概率: {p_correct.item():.4f}")
print(f"这条评论的 Loss: {-torch.log(p_correct).item():.4f}")
```

差评概率约为 `0.9983`，这一条的 Loss 约为 `0.0017`。

</details>
