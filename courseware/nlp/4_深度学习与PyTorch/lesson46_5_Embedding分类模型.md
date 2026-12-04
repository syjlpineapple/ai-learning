---
kind: lesson
outline: [2, 2]
time: 60 分钟
uses: [Embedding 分类模型, 小批量训练, 字向量往哪边推, 平均池化丢掉了顺序]
---

# 第 46 课（五）：Embedding 分类模型

这一课前四页，分别学了四块：

- **Embedding**：每个字一个向量，是一张要学的表
- **文本变张量**：建词表，截断、补齐，每条评论变成一行编号
- **Dataset 与 DataLoader**：一批一批地取数据，每轮打乱
- **带 mask 的平均池化**：一条评论所有字的向量，平均成一个向量，补的空位不算

这一页把它们拼起来，在 11987 条外卖评论上训练，和上一课的 TF-IDF 模型比一比。

这一页代码多，建议分两次学：第 1～5 节一次，第 6～9 节一次。

## 1. 整个模型长什么样

```text
评论文字
  ↓  建好的词表，截断、补齐到 50 个字
编号  (64, 50)                  每批 64 条，每条 50 个编号
  ↓  nn.Embedding(1937, 32)
字向量  (64, 50, 32)             每个字 32 个数
  ↓  带 mask 的平均池化
句子向量  (64, 32)               每条评论 32 个数
  ↓  nn.Linear(32, 2)
两个分数  (64, 2)                差评分数、好评分数
  ↓  nn.CrossEntropyLoss
Loss
```

上一课[《第一个神经网络分类器》](./lesson45_5_第一个神经网络分类器.md)的做法是：先用 TF-IDF 把每条评论变成 3000 个数（每个词占一个位置，怎么算是人定的规则），再交给 `nn.Linear(3000, 2)` 算出两个分数，用交叉熵算 Loss。

和它比，**只有最前面换了**：原来是人定规则的 TF-IDF，现在是模型自己学的 Embedding。后面的线性层和交叉熵都一样。

## 2. 准备数据

新建 `nlp/course46/course46_5.ipynb`。

### 读数据、划分

数据还是那 11987 条外卖评论：`review` 列是评论原文，`label` 列 1 是好评、0 是差评。划分的参数和上一课完全相同，分出来的训练集（9589 条）、测试集（2398 条）也完全相同，比较才公平：

```python
from collections import Counter

import pandas as pd
import torch
import torch.nn as nn
from sklearn.model_selection import train_test_split
from torch.utils.data import DataLoader, Dataset

df = pd.read_csv("../data/waimai_10k.csv")

texts_train, texts_test, y_train, y_test = train_test_split(
    df["review"],          # 评论文字
    df["label"],           # 标签：1 好评，0 差评
    test_size=0.2,         # 20% 做测试集
    random_state=42,       # 固定随机数，每次分出来的都一样
    stratify=df["label"]   # 按标签分层：训练集、测试集里好评差评的比例和原数据一样
)
```

### 建词表

建法和[《文本变张量》](./lesson46_2_文本变张量.md)那一页一样：先数出每个字出现了几次，再按次数从多到少编号，0 和 1 留给 `[PAD]`（补齐的空位）和 `[UNK]`（词表里没有的字）。只多了一个条件：只留出现 2 次以上的字。只见过一次的字，模型学不出它的意思。

只用训练集建，测试集是用来考试的，不能偷看：

```python
counter = Counter()
for text in texts_train:
    counter.update(text)                 # 把这条评论的每个字都数一遍，加到总数上

vocab = {"[PAD]": 0, "[UNK]": 1}         # 编号 0、1 留给两个特殊符号
for ch, count in counter.most_common():  # 按次数从多到少，一个一个给出「字、次数」
    if count >= 2:                       # 只留出现 2 次以上的字
        vocab[ch] = len(vocab)           # 字典里已经有几个，新来的字编号就是几

print("词表大小:", len(vocab))
```

运行结果：

```text
词表大小: 1937
```

1935 个出现 2 次以上的字，加上 `[PAD]` 和 `[UNK]`，一共 1937 个。只出现过 1 次的字，都会变成 `[UNK]`。

### 文字变编号

和《文本变张量》那一页的 `encode` 一样，截断长度用 50。那一页统计过：训练集里 90% 的评论不超过 50 个字。

```python
def encode(text, max_len=50):
    ids = [vocab.get(ch, 1) for ch in text[:max_len]]   # 只取前 50 个字，每个字查编号，查不到给 1（[UNK]）
    ids = ids + [0] * (max_len - len(ids))              # 不够 50 个，后面补 0（[PAD]）
    return ids
```

`max_len=50` 是默认值：调用时不写第二个参数，就用 50。

### Dataset

[《Dataset 与 DataLoader》](./lesson46_3_Dataset与DataLoader.md)那一页说过，一个 Dataset 只要回答两个问题：`__len__` 一共几条，`__getitem__` 第 `i` 条是什么。那一页传进去的已经是编号，这里传进去的是文字，所以在 `__init__` 里多做一步：把文字转成编号。

```python
class ReviewDataset(Dataset):
    def __init__(self, texts, labels):
        self.input_ids = torch.tensor([encode(t) for t in texts])   # 每条评论变成 50 个编号，叠成 (条数, 50)
        self.labels = torch.tensor(list(labels))                    # 标签是 pandas 的一列，先变成普通列表，再变成 Tensor

    def __len__(self):
        return len(self.labels)                      # 一共几条

    def __getitem__(self, i):
        return self.input_ids[i], self.labels[i]     # 第 i 条的编号和标签


train_data = ReviewDataset(texts_train, y_train)
test_data = ReviewDataset(texts_test, y_test)
print("训练集:", train_data.input_ids.shape, "测试集:", test_data.input_ids.shape)
```

运行结果：

```text
训练集: torch.Size([9589, 50]) 测试集: torch.Size([2398, 50])
```

## 3. 模型

用 `nn.Module` 写，`forward` 里就是第 1 节那张图：

```python
class EmbeddingClassifier(nn.Module):
    def __init__(self, vocab_size, embed_dim):
        super().__init__()
        self.embedding = nn.Embedding(vocab_size, embed_dim, padding_idx=0)   # 每个字一行，编号 0 那行一直是 0
        self.output = nn.Linear(embed_dim, 2)                                 # 句子向量 -> [差评分数, 好评分数]

    def forward(self, input_ids):
        vectors = self.embedding(input_ids)                       # (batch, 50, 32)
        mask = (input_ids != 0).float().unsqueeze(-1)             # (batch, 50, 1)
        sentence = (vectors * mask).sum(dim=1) / mask.sum(dim=1)  # (batch, 32)
        return self.output(sentence)                              # (batch, 2)
```

这里：

- `padding_idx=0`：编号 0（`[PAD]`）那一行一开始是全 0，训练时也不给它算梯度，所以一直是 0
- `vectors = ...`：查表，每个编号换成 32 个数
- `mask = ...`：真的字是 1、补的 0 是 0，再在最后加一维，`(batch, 50)` 变成 `(batch, 50, 1)`，才能和 `(batch, 50, 32)` 相乘
- `sentence = ...`：乘上 mask，补的位置变成 0；`sum(dim=1)` 把 50 个位置加起来；再除以 `mask.sum(dim=1)`，也就是每条评论真的字数

`mask`、`sentence` 这两行，就是上一页[《带 mask 的平均池化》](./lesson46_4_带mask的平均池化.md)写的 `mean_pool` 函数，这里已经写全了，不用回去看。

> 注意：如果一条评论全是 `[PAD]`，`mask.sum(dim=1)` 会是 0，除以 0 就出错了。这份数据最短的评论也有 5 个字（我检查过），不会出现这种情况。

```python
torch.manual_seed(0)
model = EmbeddingClassifier(len(vocab), 32)
print("参数个数:", sum(p.numel() for p in model.parameters()))
```

运行结果：

```text
参数个数: 62050
```

Embedding 表 1937 行、每行 32 个数，$1937\times32=61984$ 个。线性层 2 个神经元（差评、好评），每个 32 个权重、1 个偏置，$2\times32+2=66$ 个。加起来 62050 个。

## 4. 训练

```python
def accuracy(model, data):
    predictions = model(data.input_ids).argmax(dim=1)           # 每条评论，哪个分数大就预测哪一类
    return (predictions == data.labels).float().mean().item()   # 对的记 1、错的记 0，求平均


train_loader = DataLoader(train_data, batch_size=64, shuffle=True)   # 每批 64 条，每轮打乱
optimizer = torch.optim.SGD(model.parameters(), lr=2.0)
loss_fn = nn.CrossEntropyLoss()

for epoch in range(1, 31):                       # 外层：第 1 到 30 轮
    for input_ids, labels in train_loader:       # 内层：每次拿一批
        optimizer.zero_grad()                    # 1. 清空梯度
        logits = model(input_ids)                # 2. 前向传播（只算这一批）
        loss = loss_fn(logits, labels)           # 3. 算这一批的 Loss
        loss.backward()                          # 4. 反向传播
        optimizer.step()                         # 5. 更新参数

    if epoch % 5 == 0:                           # 每 5 轮看一次准确率
        print(f"第 {epoch} 轮  训练集准确率 = {accuracy(model, train_data):.4f}  "
              f"测试集准确率 = {accuracy(model, test_data):.4f}")
```

这里：

- `accuracy` 和上一课的写法一样：`argmax(dim=1)` 取每条评论分数大的那一类，和标签逐条比较，`True` 变 1、`False` 变 0，平均值就是准确率。只是数据从 `data.input_ids`、`data.labels` 里拿
- 训练循环是《Dataset 与 DataLoader》那一页讲的两层循环：外层是轮，内层是批，里面还是那固定的五行。9589 条每批 64 条，一共 150 批（最后一批 53 条），所以一轮参数更新 150 次
- `range(1, 31)` 是 1 到 30，一共 30 轮
- 学习率 2.0 是试出来的，作业第 3 题会换成 0.5 比一比

运行结果（在我的电脑上大约 8 秒）：

```text
第 5 轮  训练集准确率 = 0.8767  测试集准确率 = 0.8653
第 10 轮  训练集准确率 = 0.8855  测试集准确率 = 0.8749
第 15 轮  训练集准确率 = 0.8978  测试集准确率 = 0.8745
第 20 轮  训练集准确率 = 0.9004  测试集准确率 = 0.8732
第 25 轮  训练集准确率 = 0.9054  测试集准确率 = 0.8716
第 30 轮  训练集准确率 = 0.9086  测试集准确率 = 0.8786
```

只训练了 5 轮，测试集就到了 0.865。上一课的 TF-IDF 模型 `nn.Linear(3000, 2)` 是整批训练：每一轮把 9589 条全部送进去，只更新一次参数，到第 200 轮测试集才 0.878。这里 5 轮就更新了 $5\times150=750$ 次。分小批、每批更新一次，学得快得多。

## 5. 和上一课比一比

前三行是上一课《第一个神经网络分类器》对比表里的数，这里抄过来了，三个模型的输入都是 TF-IDF：

- sklearn 逻辑回归：第 37 课直接用 sklearn 现成的逻辑回归训练的
- 模型一：只有一层 `nn.Linear(3000, 2)`，和逻辑回归是同一种模型
- 模型二：中间多了一个 64 个神经元的隐藏层，加 ReLU

| 模型 | 文字怎么变数字 | 参数个数 | 测试集准确率 |
|---|---|---:|---:|
| sklearn 逻辑回归 | TF-IDF（人定的规则） | | 0.8803 |
| 上一课模型一：`nn.Linear(3000, 2)` | TF-IDF | 6002 | 0.8862 |
| 上一课模型二：隐藏层 64 | TF-IDF | 192194 | 0.8803 |
| **这一页：Embedding** | **模型自己学的字向量** | 62050 | 0.8786 |

结果差不多，还略低一点。

这不是失败。这个模型**没有用任何人定的规则**：没有分词，没有 TF-IDF 公式，每个字的向量一开始都是随机数，全靠这 9589 条评论自己学出来，就达到了差不多的水平。

为什么没有超过 TF-IDF，第 8 节再说。先看看它到底学到了什么。

## 6. 模型学到了什么？

每个字都有一个 32 维的向量。直接看 32 个数，看不出什么。但可以换个问法：**每个字，会把评论往好评推，还是往差评推？**

### 先想清楚：看哪个数？

模型最后给出两个分数：差评分数 $z_0$、好评分数 $z_1$。softmax 把它们变成概率，好评的概率是：

$$
p_{\text{好评}}=\frac{e^{z_1}}{e^{z_0}+e^{z_1}}
$$

分子分母同时除以 $e^{z_1}$（$e^{z_0}\div e^{z_1}=e^{z_0-z_1}$）：

$$
p_{\text{好评}}=\frac{1}{e^{z_0-z_1}+1}=\frac{1}{1+e^{-(z_1-z_0)}}
$$

这就是[《从逻辑回归到神经元》](./lesson43_1_从逻辑回归到神经元.md)里的 Sigmoid $\frac{1}{1+e^{-z}}$，只是 $z$ 换成了 $z_1-z_0$。所以只有两类时，概率只由 **好评分数减差评分数** 这一个数决定：

- $z_1-z_0>0$，好评概率大于 0.5，判成好评
- $z_1-z_0$ 越大，越像好评；越小（越负），越像差评

下面一步一步推，看这个数和每个字有什么关系。

### 一步一步推

先把要用的东西写清楚。一条评论有 $n$ 个真的字（补的 `[PAD]` 不算）：

| 记号 | 是什么 | 有几个数 |
|---|---|---:|
| $e_1,\ e_2,\ \dots,\ e_n$ | 每个字的向量，就是 Embedding 表里那个字的一行 | 各 32 个 |
| $s$ | 句子向量，带 mask 的平均：$s=\dfrac{e_1+e_2+\cdots+e_n}{n}$ | 32 个 |
| $w_0$、$b_0$ | 线性层第 0 个神经元的权重和偏置，算差评分数 | 32 个、1 个 |
| $w_1$、$b_1$ | 线性层第 1 个神经元的权重和偏置，算好评分数 | 32 个、1 个 |

**第一步：写出两个分数**

每个神经元，都是权重和输入做点积，再加偏置：

$$
z_0=w_0\cdot s+b_0,\qquad z_1=w_1\cdot s+b_1
$$

**第二步：相减**

$$
z_1-z_0=w_1\cdot s-w_0\cdot s+(b_1-b_0)
$$

两个点积相减，可以合成一个。点积是「对应位置相乘，再加起来」，用 2 个数的向量看就清楚：

$$
(a_1s_1+a_2s_2)-(c_1s_1+c_2s_2)=(a_1-c_1)s_1+(a_2-c_2)s_2
$$

也就是先把两个权重对应位置相减，再和 $s$ 做点积。32 个数也一样：

$$
w_1\cdot s-w_0\cdot s=(w_1-w_0)\cdot s
$$

把 $w_1-w_0$（好评那行权重减差评那行权重）记作 $d$，它也是 32 个数：

$$
z_1-z_0=d\cdot s+(b_1-b_0)
$$

**第三步：把 $s$ 代进去**

$$
d\cdot s=d\cdot\frac{e_1+e_2+\cdots+e_n}{n}=\frac{d\cdot e_1+d\cdot e_2+\cdots+d\cdot e_n}{n}
$$

道理和第二步一样：「先把几个向量加起来再点积」，等于「先各自点积，再加起来」。还是用 2 个数的向量看，$d=[d_1,\ d_2]$，两个字的向量 $p=[p_1,\ p_2]$、$q=[q_1,\ q_2]$：

$$
d_1(p_1+q_1)+d_2(p_2+q_2)=(d_1p_1+d_2p_2)+(d_1q_1+d_2q_2)
$$

左边是 $d\cdot(p+q)$，右边是 $d\cdot p+d\cdot q$，只是把括号乘开、换了个顺序加。除以 $n$ 是每个数都乘 $\frac{1}{n}$，也可以放到最外面。

**合起来**

$$
z_1-z_0=\frac{d\cdot e_1+d\cdot e_2+\cdots+d\cdot e_n}{n}+(b_1-b_0)
$$

看这个式子：

- $d\cdot e_1$ 只和第 1 个字的向量有关，和这条评论里还有什么别的字无关。它就是**这个字的贡献**
- 整条评论的 $z_1-z_0$，就是**所有字的贡献求平均**，再加一个常数 $b_1-b_0$。常数对每条评论都一样
- 一个字的贡献是正的，会把平均往上拉，也就是把评论往好评推；负的，往差评推

所以每个字的贡献，只要用它在表里的那一行算一次：

$$
\text{这个字的贡献}=\text{这个字的向量}\cdot(\text{好评那行权重}-\text{差评那行权重})
$$

### 用代码算出每个字的贡献

推导里的每个记号，在代码里对应：

| 推导里 | 代码里 |
|---|---|
| $w_0$、$w_1$ | `model.output.weight[0]`、`model.output.weight[1]`（`model.output.weight` 形状是 `(2, 32)`） |
| $d=w_1-w_0$ | `direction` |
| 每个字的 $d\cdot e$ | `scores`：表里 1937 个字，每个字一个数 |
| $b_1-b_0$ | `model.output.bias[1] - model.output.bias[0]`（下面验证时用） |

```python
direction = model.output.weight[1] - model.output.weight[0]   # d：好评那行权重 - 差评那行权重，32 个数
scores = model.embedding.weight @ direction                    # 每个字的向量和 d 点积，得到 1937 个数
id_to_char = {i: ch for ch, i in vocab.items()}                # 把词表反过来：编号 -> 字

common = [i for ch, i in vocab.items() if counter[ch] >= 30]   # 训练集里出现 30 次以上的字的编号
common.sort(key=lambda i: scores[i].item())                    # 按贡献从小到大排
print("最往差评推的字:", [id_to_char[i] for i in common[:15]])          # 最小的 15 个
print("最往好评推的字:", [id_to_char[i] for i in common[-15:][::-1]])   # 最大的 15 个，从大到小

for ch in ["慢", "凉", "难", "好", "香", "快", "的", "了"]:
    print(ch, round(scores[vocab[ch]].item(), 3))              # 查这个字的贡献，保留 3 位小数
```

这里：

- `model.embedding.weight @ direction`：`(1937, 32)` 的表乘 32 个数的 `direction`，是二维乘一维，表的每一行（一个字的向量）和 `direction` 做一次点积，得到 1937 个数。和[《激活函数》](./lesson43_3_激活函数.md)那一页的 `X @ W_new` 是同一种乘法
- `id_to_char`：`vocab` 是「字 → 编号」，这里反过来，从编号查字
- `common`：只看训练集里出现 30 次以上的字，太少见的字学得不准
- `sort(key=lambda i: scores[i].item())`：`lambda i: ...` 是一个没有名字的小函数，给每个编号 `i` 算出它的贡献；`sort` 按这个数从小到大排
- `common[-15:][::-1]`：`[-15:]` 取最后 15 个（贡献最大的），`[::-1]` 把顺序倒过来，最大的排第一

运行结果：

```text
最往差评推的字: ['差', '难', '长', '6', '线', '奶', '冰', '般', '先', '劲', '迟', '失', '条', '半', '明']
最往好评推的字: ['赞', '棒', '错', '辛', '哥', '谢', '手', '及', '哈', '脆', '足', '帮', '茶', '尝', '神']
慢 -13.195
凉 -16.019
难 -41.864
好 13.308
香 12.179
快 15.948
的 0.909
了 -2.723
```

这些数是贡献，不是概率。一条评论的 $z_1-z_0$ 是它所有字贡献的**平均**，所以单个字的数大一些（比如「难」是 -41.864）也没关系。

### 验证：两种算法，结果一样吗？

推导说：好评分数减差评分数，等于每个字的贡献求平均，再加常数 $b_1-b_0$。拿一条评论「味道很好」，**分别用两种算法算**：

- **算法 A**：整条评论送进模型，拿到两个分数，相减
- **算法 B**：不经过模型，只从上面算好的 `scores` 里取出这 4 个字的贡献，求平均，再加常数

如果两个结果一样，就说明推导是对的，上面按 `scores` 看每个字往哪边推，是有道理的。

接着上面的代码写，`scores`、`id_to_char` 是上面定义的：

```python
ids = torch.tensor([encode("味道很好")])               # 1 条评论，形状 (1, 50)：4 个编号，后面 46 个 0

# ---------- 算法 A：整个模型算一遍，两个分数相减 ----------
logits = model(ids)[0]                                # 这条评论的 [z0, z1]
print("算法 A:", round((logits[1] - logits[0]).item(), 3))

# ---------- 算法 B：每个字的贡献求平均，再加常数 ----------
real = ids[0][ids[0] != 0]                            # 去掉补的 0，只留 4 个真的字的编号
print("每个字的贡献:", [(id_to_char[i.item()], round(scores[i].item(), 3)) for i in real])
const = model.output.bias[1] - model.output.bias[0]   # 常数 b1 - b0
print("常数:", round(const.item(), 3))
print("算法 B:", round((scores[real].mean() + const).item(), 3))

print("好评概率:", round(torch.softmax(logits, dim=0)[1].item(), 3))
```

运行结果：

```text
算法 A: 4.25
每个字的贡献: [('味', -7.197), ('道', 11.577), ('很', 7.021), ('好', 13.308)]
常数: -1.927
算法 B: 4.25
好评概率: 0.986
```

一行一行看：

- `model(ids)[0]`：模型输出形状是 `(1, 2)`，`[0]` 取出唯一的这一条，就是 $[z_0,\ z_1]$
- `ids[0][ids[0] != 0]`：`ids[0]` 是这条评论的 50 个编号，`ids[0] != 0` 标出哪些不是补的 0，拿它当下标，只留下 `True` 的位置。和平均池化里的 mask 一个意思：补的空位不算
- `scores[real].mean()`：一次取出这 4 个字的贡献，求平均
- `torch.softmax(logits, dim=0)[1]`：两个分数变成概率，取第 1 个，也就是好评的概率

拿数字验算算法 B：$(-7.197+11.577+7.021+13.308)\div4=24.709\div4\approx6.177$，再加常数 $-1.927$，得 $4.250$，和算法 A 一样。

再验算「先想清楚：看哪个数？」里推出的 Sigmoid：$\frac{1}{1+e^{-4.25}}\approx\frac{1}{1+0.014}\approx0.986$，和 softmax 算出的好评概率一样。

「味」的贡献是负的，「道」「很」「好」是正的，平均下来是正的，所以这条判成好评。

### 看看这些字

**意思很直白的：**「差」「难」往差评推，「赞」「棒」往好评推。「慢」「凉」是负的，「快」「香」「好」是正的。「的」是 0.9，「了」是 -2.7，比起「难」的 -41.9、「好」的 13.3 小得多：它们好评差评里都常见，不怎么偏向哪边。

**单看一个字奇怪，放进常见说法里就明白了**（我在训练集里统计过）：

| 字 | 常见说法 | 统计 |
|---|---|---|
| 错 | 不错 | 含「错」的 1178 条评论里，990 条是「不错」 |
| 辛 | 辛苦 | 201 条里 198 条是「辛苦」 |
| 哥 | 小哥 | 295 条里 233 条是「小哥」（送餐小哥） |
| 般 | 一般 | 488 条全是「一般」 |
| 半 | 一个半小时、半个小时 | 含「半」的评论，差评有 518 条，好评只有 32 条 |
| 长 | 时间长 | 差评里出现 150 条，好评里只有 17 条 |

模型没学过「不错」是一个词，但它发现：「错」出现的评论，多半是好评。这就是「从数据里自己学」。

也有说不清的，比如「手」，看例子也找不到明显的规律。模型学到的是统计规律，不一定每一个都能解释。

**这些向量，没有一个是人告诉模型的。** 每个字一开始都是随机的 32 个数，是训练把它们推到了现在的位置。

## 7. 预测新评论

```python
new_reviews = [
    "送餐太慢了，菜都凉了",
    "味道很好，下次还点",
    "包装很精致，但是味道一般",
    "等了一个半小时",
]
ids = torch.tensor([encode(t) for t in new_reviews])   # 4 条评论变成编号，形状 (4, 50)
probs = torch.softmax(model(ids), dim=1)              # 每一行的两个分数变成概率，形状 (4, 2)
for text, p in zip(new_reviews, probs):               # 一条评论配一行概率
    print(f"{text}  差评 {p[0].item():.3f}  好评 {p[1].item():.3f}")
```

`torch.softmax(..., dim=1)`：沿第 1 维做 softmax，每一行（一条评论）的两个分数，各自变成加起来是 1 的两个概率。想看概率才用 softmax，训练时交给交叉熵的是分数。

运行结果：

```text
送餐太慢了，菜都凉了  差评 0.999  好评 0.001
味道很好，下次还点  差评 0.022  好评 0.978
包装很精致，但是味道一般  差评 0.902  好评 0.098
等了一个半小时  差评 0.999  好评 0.001
```

四条都判对了。「等了一个半小时」没有一个情感词，模型还是判成了差评。第 6 节看到，「半」是很往差评推的字之一：训练集里含「半」的评论，差评有 518 条，好评只有 32 条。

## 8. 为什么没有超过 TF-IDF？

### 原因一：平均把顺序丢掉了

试两组字完全一样、顺序不同的评论：

```python
for pair in (["不好吃", "好吃不"], ["好吃，就是太慢", "太慢，就是好吃"]):   # 两组，每组两条
    ids = torch.tensor([encode(t) for t in pair])     # 这一组的 2 条变成编号，形状 (2, 50)
    p = torch.softmax(model(ids), dim=1)              # 2 条各自的 [差评概率, 好评概率]
    for t, q in zip(pair, p):                         # 一条评论配一行概率
        print(f"{t}  差评 {q[0].item():.4f}  好评 {q[1].item():.4f}")
```

运行结果：

```text
不好吃  差评 0.9006  好评 0.0994
好吃不  差评 0.9006  好评 0.0994
好吃，就是太慢  差评 0.1217  好评 0.8783
太慢，就是好吃  差评 0.1217  好评 0.8783
```

每组两条的结果**一模一样**。

因为平均池化只是把字的向量加起来再除，**先加谁后加谁，结果都一样**。用第 6 节推出的式子看更直接：好评分数减差评分数，是每个字贡献的平均加常数。两条评论的字一样，每个字的贡献也一样，怎么排，平均都相同。「好吃，就是太慢」重点在后半句，人读起来是差评；模型却判成了好评，因为它分不出哪个字在前、哪个在后。

TF-IDF 也有同样的问题：它也只看每个词出现了几次，不看顺序。我用上一课的 TF-IDF 模型试过，「不好吃」和「好吃不」的结果也完全一样。

### 原因二：按字切，词被拆开了

「不错」被拆成「不」和「错」两个字。「不」在「不好吃」里是差评，在「不错」里是好评；模型只能给「不」一个固定的向量，表达不了这种变化。

### 原因三：数据太少

模型只看了 9589 条评论，要从零学出 1937 个字的意思。第 38 课用过的 bge（输入一句话，给出一个 512 维向量的那个模型）也是学出来的向量，但它是在海量的文字上训练出来的。

## 9. 接下来怎么办？

这三个问题，后面的课一个一个解决：

| 问题 | 在哪一课解决 |
|---|---|
| 平均丢掉了顺序 | 第 48 课：RNN、LSTM，按顺序一个字一个字地读 |
| 按字切，词被拆开了 | 第 5 阶段：Tokenizer 那一课会学「子词」切分，介于字和词之间；BERT 这类模型读一个字时会看它前后的字，「不」在「不错」里和在「不好吃」里能得到不同的向量 |
| 数据太少，从零学太难 | 第 5 阶段：用在海量文字上训练好的模型（BERT），再拿我们的数据微调 |

另外还有一个现象：训练集准确率 0.909，测试集 0.879，差了 3 个点，而且越训练差距越大。这是过拟合的迹象：模型在见过的训练数据上越来越好，在没见过的测试数据上却没有跟着变好。下一课先学怎么发现和处理它。

## 10. 第 46 课小结

| 学了什么 | 一句话 |
|---|---|
| Embedding | 一张表，每个字一行，输入编号取出那一行；它是要学的参数 |
| 文本变张量 | 建词表，`[PAD]` 补齐、`[UNK]` 代替没见过的字，截断到固定长度 |
| Dataset 与 DataLoader | 一批一批地取数据，每轮打乱；每批更新一次参数 |
| 带 mask 的平均池化 | 所有字的向量平均成一个，补的空位不算 |
| Embedding 分类模型 | 不用任何人定的规则，准确率和 TF-IDF 差不多；但平均池化看不到字的顺序 |

## 11. 小测

**1.** 这一页的模型和上一课的 TF-IDF 模型比，哪一部分换了？哪些没变？

**2.** 模型一共 62050 个参数，Embedding 表占了多少？

**3.** 「好吃，就是太慢」和「太慢，就是好吃」，为什么模型给出的结果一模一样？

**4.** 第 6 节里，「的」「了」的贡献为什么接近 0？

**5.** 用 DataLoader 分小批训练，为什么 5 轮就能学得不错，而上一课整批训练要几百轮？

<details>
<summary>答案</summary>

1. 文字变数字的那一部分换了：TF-IDF 换成了 Embedding 加平均池化。后面的线性层、交叉熵、训练循环都没变。
2. $1937\times32=61984$ 个，几乎全部。
3. 两句话的字完全一样，只是顺序不同。平均池化只把向量加起来再除，和顺序无关，所以句子向量一样，结果也一样。
4. 它们在好评和差评里都很常见，对判断好评差评没有帮助，模型就没有把它们往哪一边推。
5. 每批更新一次参数，一轮更新 150 次；整批训练一轮只更新 1 次。5 轮就更新了 750 次。

</details>

## 12. 今天的作业

在 `nlp/course46/course46_5.ipynb` 里：

1. 跑通第 2～8 节的代码
2. 把向量维度从 32 改成 64，其他不变，训练 30 轮，看测试集准确率
3. 把学习率从 2.0 改成 0.5，其他不变，训练 30 轮，看测试集准确率
4. 自己编 3 条评论预测，其中一条故意用「好吃，就是……」这种前好后坏的说法

第 2、3 题要重新创建模型。可以把第 4 节的训练写成一个函数，传入维度和学习率。

做完把代码、输出和小测答案发给我。

<details>
<summary>参考答案（做完再看）</summary>

**第 1 题**

输出和正文一样。

**第 2、3 题**

把创建模型和训练写成一个函数（前面的数据准备、`EmbeddingClassifier`、`accuracy` 不变）：

```python
def train(embed_dim, lr, epochs=30):
    torch.manual_seed(0)
    model = EmbeddingClassifier(len(vocab), embed_dim)
    train_loader = DataLoader(train_data, batch_size=64, shuffle=True)
    optimizer = torch.optim.SGD(model.parameters(), lr=lr)
    loss_fn = nn.CrossEntropyLoss()

    for epoch in range(1, epochs + 1):
        for input_ids, labels in train_loader:
            optimizer.zero_grad()
            loss = loss_fn(model(input_ids), labels)
            loss.backward()
            optimizer.step()

        if epoch % 5 == 0:
            print(f"第 {epoch} 轮  训练集准确率 = {accuracy(model, train_data):.4f}  "
                  f"测试集准确率 = {accuracy(model, test_data):.4f}")
    return model


print("== embed_dim=64 ==")
train(64, 2.0)
print("== lr=0.5 ==")
train(32, 0.5)
```

运行结果：

```text
== embed_dim=64 ==
第 5 轮  训练集准确率 = 0.8819  测试集准确率 = 0.8682
第 10 轮  训练集准确率 = 0.8889  测试集准确率 = 0.8703
第 15 轮  训练集准确率 = 0.8962  测试集准确率 = 0.8699
第 20 轮  训练集准确率 = 0.9023  测试集准确率 = 0.8720
第 25 轮  训练集准确率 = 0.9071  测试集准确率 = 0.8724
第 30 轮  训练集准确率 = 0.8989  测试集准确率 = 0.8678
== lr=0.5 ==
第 5 轮  训练集准确率 = 0.8321  测试集准确率 = 0.8236
第 10 轮  训练集准确率 = 0.8598  测试集准确率 = 0.8524
第 15 轮  训练集准确率 = 0.8704  测试集准确率 = 0.8616
第 20 轮  训练集准确率 = 0.8792  测试集准确率 = 0.8682
第 25 轮  训练集准确率 = 0.8821  测试集准确率 = 0.8678
第 30 轮  训练集准确率 = 0.8860  测试集准确率 = 0.8666
```

维度变成 64，准确率没有提高，还是 87% 左右：限制它的是平均池化丢掉了顺序，不是向量不够长。学习率变成 0.5，前几轮学得慢一些（第 5 轮只有 0.824），30 轮后也差不多。

**第 4 题**

每个人编的不一样，没有标准答案。「好吃，就是……」这种前好后坏的评论，模型很可能判错，原因就是第 8 节说的：它看不到顺序。

</details>
