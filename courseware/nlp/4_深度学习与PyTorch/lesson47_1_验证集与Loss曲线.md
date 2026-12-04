---
kind: lesson
outline: [2, 2]
time: 50 分钟
uses: [验证集, "model.train() / model.eval()", "torch.no_grad()", Loss 曲线, 过拟合]
---

# 第 47 课（一）：验证集与 Loss 曲线

上一页[《Embedding 分类模型》](./lesson46_5_Embedding分类模型.md)训练了一个模型：每个字 32 个数，平均池化成句子向量，再接一个 `nn.Linear(32, 2)` 输出差评、好评两个分数。训练时，每 5 轮看一次**测试集**的准确率，来判断训练得怎么样。

这其实有一个问题。这一页先说清楚问题在哪，再学一个新工具：**验证集**。然后把训练过程画成曲线，亲眼看看过拟合是什么样子。

## 1. 为什么不能一直看测试集？

[《监督学习与文本分类》](../2_传统机器学习/lesson27_监督学习与文本分类.md)那一课说过：测试集是用来**考试**的，训练时不能偷看。

可上一页我们是这样做的：每训练 5 轮，看一眼测试集准确率。如果接下来根据这个准确率，去决定「训练几轮最好」「学习率用多少」，那就等于**拿考题来复习**。最后在测试集上的成绩，就不再是模型真正的水平了。

所以需要第三份数据，专门用来在训练过程中「看一眼」。

## 2. 三份数据

| 数据 | 用来干什么 | 打个比方 |
|---|---|---|
| **训练集** | 模型拿它来学，更新参数 | 平时做的练习题 |
| **验证集** | 训练过程中检查效果；用它决定训练几轮、用什么设置 | 模拟考试 |
| **测试集** | 全部决定好以后，最后考一次 | 正式考试 |

验证集从训练集里再分出来一部分。新建 `nlp/course47/course47_1.ipynb`：

```python
from collections import Counter

import pandas as pd
import torch
import torch.nn as nn
from sklearn.model_selection import train_test_split
from torch.utils.data import DataLoader, Dataset

df = pd.read_csv("../data/waimai_10k.csv")   # 11987 条外卖评论，review 是文字，label 是 1 好评 / 0 差评

# 第一次划分：和以前一样，分出测试集
texts_train, texts_test, y_train, y_test = train_test_split(
    df["review"],
    df["label"],
    test_size=0.2,          # 20% 做测试集
    random_state=42,        # 固定随机数，每次分出来的都一样
    stratify=df["label"]    # 两边好评差评的比例和原数据一样
)

# 第二次划分：把上面的训练集再分一次，分出验证集
texts_train, texts_val, y_train, y_val = train_test_split(
    texts_train,            # 这次分的是训练集，不是全部数据
    y_train,
    test_size=0.2,          # 训练集的 20% 做验证集
    random_state=42,
    stratify=y_train
)

print("训练集:", len(texts_train), "验证集:", len(texts_val), "测试集:", len(texts_test))
```

运行结果：

```text
训练集: 7671 验证集: 1918 测试集: 2398
```

第一次划分和以前一样：$11987\times0.2\approx2398$ 条做测试集，剩下 9589 条。测试集还是那 2398 条。

第二次划分，是把这 9589 条训练数据再分一次：$9589\times0.2\approx1918$ 条当验证集，剩下 $9589-1918=7671$ 条继续当训练集。

`train_test_split` 返回的变量名可以自己起。第二次把训练集的部分还叫 `texts_train`、`y_train`，就把原来的覆盖掉了。

### 词表和 Dataset

和上一页一样，只是**词表只用新的训练集建**（验证集也不能偷看）。代码全部写在这里，不用回去看：

```python
# ---------- 词表：只用训练集的 7671 条建 ----------
counter = Counter()
for text in texts_train:
    counter.update(text)              # 字符串会被拆成一个一个字来数

vocab = {"[PAD]": 0, "[UNK]": 1}      # 0 号补空位，1 号代替没见过的字
for ch, count in counter.most_common():
    if count >= 2:                    # 只留出现 2 次以上的字
        vocab[ch] = len(vocab)        # 编号接着往后排：2、3、4……

print("词表大小:", len(vocab))


# ---------- 一条评论变成 50 个编号 ----------
def encode(text, max_len=50):
    ids = [vocab.get(ch, 1) for ch in text[:max_len]]   # 超过 50 个字截掉；不在词表里的字记 1
    ids = ids + [0] * (max_len - len(ids))              # 不够 50 个，后面补 0
    return ids


# ---------- Dataset：一次把所有评论都转成编号 ----------
class ReviewDataset(Dataset):
    def __init__(self, texts, labels):
        self.input_ids = torch.tensor([encode(t) for t in texts])   # (评论条数, 50)
        self.labels = torch.tensor(list(labels))                    # (评论条数,)

    def __len__(self):
        return len(self.labels)

    def __getitem__(self, i):
        return self.input_ids[i], self.labels[i]


train_data = ReviewDataset(texts_train, y_train)   # 7671 条
val_data = ReviewDataset(texts_val, y_val)         # 1918 条
test_data = ReviewDataset(texts_test, y_test)      # 2398 条
```

运行结果：

```text
词表大小: 1817
```

训练集少了，出现 2 次以上的字也少了一些。上一页用 9589 条建词表，是 1937 个；这一页只用 7671 条，变成了 1817 个。

## 3. 模型：大一点

为了把过拟合看得更清楚，这一页把模型加大：每个字 64 个数，平均池化以后，再加一个 64 个神经元的隐藏层。

| | 上一页的模型 | 这一页的模型 |
|---|---|---|
| 每个字几个数 | 32 | 64 |
| 平均池化以后 | 直接进输出层 `nn.Linear(32, 2)` | 先进隐藏层 `nn.Linear(64, 64)` 加 ReLU，再进输出层 `nn.Linear(64, 2)` |

```python
class ReviewNet(nn.Module):
    def __init__(self, vocab_size, embed_dim, n_hidden):
        super().__init__()
        self.embedding = nn.Embedding(vocab_size, embed_dim, padding_idx=0)   # 每个字一行，embed_dim 个数
        self.hidden = nn.Linear(embed_dim, n_hidden)                          # 隐藏层：n_hidden 个神经元
        self.output = nn.Linear(n_hidden, 2)                                  # 输出层：差评分数、好评分数

    def forward(self, input_ids):                                 # input_ids: (batch, 50)
        vectors = self.embedding(input_ids)                       # (batch, 50, 64)  每个编号换成 64 个数
        mask = (input_ids != 0).float().unsqueeze(-1)             # (batch, 50, 1)   真的字是 1，补的 0 号是 0
        sentence = (vectors * mask).sum(dim=1) / mask.sum(dim=1)  # (batch, 64)      只对真的字求平均
        h = torch.relu(self.hidden(sentence))                     # (batch, 64)      隐藏层，再过 ReLU
        return self.output(h)                                     # (batch, 2)
```

`mask` 和 `sentence` 那两行，就是[《带 mask 的平均池化》](./lesson46_4_带mask的平均池化.md)里的 `mean_pool`：`input_ids != 0` 标出哪些位置是真的字，`unsqueeze(-1)` 在最后加一维，这样乘的时候每个位置的 1 或 0 会乘到这个字的 64 个数上；加起来以后，除以真的字的个数。

和上一页的模型比，只是在平均池化和输出层之间，多了一个隐藏层加 ReLU。

参数一共多少个？第 5 节建的是 `ReviewNet(len(vocab), 64, 64)`，词表 1817 个字：

- Embedding 表：$1817\times64=116288$
- 隐藏层：$64\times64+64=4160$（64 个神经元，每个 64 个权重、1 个偏置）
- 输出层：$2\times64+2=130$

一共 $116288+4160+130=120578$ 个，差不多是上一页模型（62050 个）的 2 倍。

## 4. 评估要换个写法

训练时要算梯度。可**评估**（算验证集、测试集的 Loss 和准确率）时，只是看看结果，不更新参数，用不着梯度。

写一个专门评估的函数：

```python
loss_fn = nn.CrossEntropyLoss()   # 交叉熵，和上一页一样


def evaluate(model, data):
    model.eval()                                  # 切到评估模式（下面讲）
    with torch.no_grad():                         # 下面几行不记录计算过程（下面讲）
        logits = model(data.input_ids)            # 整份数据一次送进去，(条数, 2)
        loss = loss_fn(logits, data.labels).item()                           # 平均 Loss，变成普通数字
        acc = (logits.argmax(dim=1) == data.labels).float().mean().item()    # 准确率
    return loss, acc
```

这个函数同时返回 Loss 和准确率。

- `model(data.input_ids)`：评估不更新参数，用不着分批，整份数据一次算完。比如验证集，`logits` 是 1918 行 2 列
- `acc` 那一行做了四件事，从左往右：`argmax(dim=1)` 每一行取分数大的那一列，0 是差评、1 是好评；`== data.labels` 和真实标签比，对的是 `True`；`.float()` 把 `True`/`False` 变成 1/0；`.mean()` 求平均，就是判对的比例。最后 `.item()` 变成普通数字。和上一页的 `accuracy` 函数是同一个算法

里面还有两个新写法。

### torch.no_grad()：不记账

[《梯度会累加》](./lesson44_3_梯度会累加.md)那一页讲过：PyTorch 会把每一步计算记下来（计算图），后面才能往回算梯度。

`with torch.no_grad():` 的意思是：**下面缩进的这几行，不用记了。** 评估时用它，省时间，也省内存。

对比一下。先建一个模型来试（还没训练，参数是随机的，不影响这里要看的东西）：

```python
torch.manual_seed(0)
model = ReviewNet(len(vocab), 64, 64)

x = model(val_data.input_ids[:2])               # 不加 no_grad，算验证集前 2 条
print(x.requires_grad, x.grad_fn is not None)   # 有没有记账

with torch.no_grad():
    y = model(val_data.input_ids[:2])           # 加了 no_grad，算同样的 2 条
print(y.requires_grad, y.grad_fn)
```

运行结果：

```text
True True
False None
```

这里：

- `requires_grad`：「需要梯度」，[《自动求导》](./lesson44_2_自动求导.md)那一页讲过。模型的参数都是 `True`，用它们算出来的结果也是 `True`，表示可以从这里往回算梯度
- `grad_fn`：这个结果是由哪一步计算得来的。PyTorch 记了账，它就不是 `None`；没有记，就是 `None`。`x.grad_fn is not None` 就是在问「记账了吗」

不加 `no_grad`，算出来的结果带着 `grad_fn`，PyTorch 记了账；加了以后，`grad_fn` 是 `None`，没有记。

`with` 你在 Python 基础课[《文件读写与 JSON》](../../ai/1_Python基础/day11_文件读写与JSON.md)里用 `with open(...)` 读写文件时用过，意思是「下面这一块，在某种状态下执行」，缩进结束，状态就恢复了。

### model.eval() 和 model.train()：切换模式

模型有两种模式：**训练模式**和**评估模式**。

`model.training` 记着模型现在是哪种模式：`True` 是训练模式，`False` 是评估模式。还是用上面那个模型试：

```python
evaluate(model, val_data)   # evaluate 第一行是 model.eval()，调用完，模型就在评估模式了
print(model.training)
model.train()               # 切回训练模式
print(model.training)
```

`model.eval()` 以后，`model.training` 是 `False`；`model.train()` 以后，变回 `True`。

运行结果：

```text
False
True
```

现在的模型，两种模式算出来的结果一样。但有些层，训练时和评估时的做法不同，下一页的 dropout 就是。所以养成习惯：**训练前 `model.train()`，评估前 `model.eval()`。**

## 5. 训练，每一轮都记下 Loss

这一节想看的是：训练集和验证集的 Loss，随着训练轮数怎么变。所以每训练完一轮，都把两个 Loss 记下来，第 6 节画成两条曲线。

```python
torch.manual_seed(0)                    # 重新固定随机数：模型的初始参数、每轮的打乱顺序都固定
model = ReviewNet(len(vocab), 64, 64)   # 重新建一个模型，第 4 节试用的那个不要了
train_loader = DataLoader(train_data, batch_size=64, shuffle=True)   # 每批 64 条，每轮打乱
optimizer = torch.optim.SGD(model.parameters(), lr=1.0)

train_losses = []   # 每一轮的训练集 Loss
val_losses = []     # 每一轮的验证集 Loss

for epoch in range(1, 61):              # 第 1 轮到第 60 轮
    # ---------- 训练一轮：和上一页一样，一批一批更新参数 ----------
    model.train()
    for input_ids, labels in train_loader:
        optimizer.zero_grad()                       # 1. 清空上一批的梯度
        loss = loss_fn(model(input_ids), labels)    # 2. 前向传播，算这一批的 Loss
        loss.backward()                             # 3. 反向传播
        optimizer.step()                            # 4. 更新参数

    # ---------- 这一轮训练完，评估一次 ----------
    train_loss, train_acc = evaluate(model, train_data)   # 整个训练集
    val_loss, val_acc = evaluate(model, val_data)         # 整个验证集
    train_losses.append(train_loss)
    val_losses.append(val_loss)

    if epoch % 5 == 0:                  # 每 5 轮打印一次
        print(f"第 {epoch} 轮  训练 Loss = {train_loss:.4f}  验证 Loss = {val_loss:.4f}  "
              f"训练准确率 = {train_acc:.4f}  验证准确率 = {val_acc:.4f}")
```

这里：

- 每一轮开头 `model.train()`：因为上一轮最后调用了 `evaluate`，模型被切到了评估模式，要切回来
- 每一轮训练完，用 `evaluate` 算一次训练集和验证集的 Loss，存进两个列表。训练集的 Loss 也用 `evaluate` 重新算一遍，而不是用训练时每一批的 `loss`：因为每一批的 Loss 是参数一边更新一边算的，用这一轮结束时的参数把整个训练集算一遍，才能和验证集公平地比
- 7671 条，每批 64 条，一轮是 120 批（最后一批不满 64 条），参数更新 120 次
- **测试集一次都没看**

运行结果（在我的电脑上大约 16 秒）：

```text
第 5 轮  训练 Loss = 0.2901  验证 Loss = 0.3936  训练准确率 = 0.8850  验证准确率 = 0.8373
第 10 轮  训练 Loss = 0.2100  验证 Loss = 0.3887  训练准确率 = 0.9215  验证准确率 = 0.8587
第 15 轮  训练 Loss = 0.1616  验证 Loss = 0.4541  训练准确率 = 0.9428  验证准确率 = 0.8551
第 20 轮  训练 Loss = 0.1058  验证 Loss = 0.5239  训练准确率 = 0.9647  验证准确率 = 0.8519
第 25 轮  训练 Loss = 0.0736  验证 Loss = 0.5946  训练准确率 = 0.9777  验证准确率 = 0.8472
第 30 轮  训练 Loss = 0.0460  验证 Loss = 0.7713  训练准确率 = 0.9863  验证准确率 = 0.8509
第 35 轮  训练 Loss = 0.0225  验证 Loss = 0.8686  训练准确率 = 0.9961  验证准确率 = 0.8425
第 40 轮  训练 Loss = 0.0149  验证 Loss = 0.9688  训练准确率 = 0.9986  验证准确率 = 0.8379
第 45 轮  训练 Loss = 0.0073  验证 Loss = 1.0156  训练准确率 = 0.9995  验证准确率 = 0.8415
第 50 轮  训练 Loss = 0.0060  验证 Loss = 1.0724  训练准确率 = 0.9997  验证准确率 = 0.8405
第 55 轮  训练 Loss = 0.0054  验证 Loss = 1.1163  训练准确率 = 0.9997  验证准确率 = 0.8399
第 60 轮  训练 Loss = 0.0046  验证 Loss = 1.1502  训练准确率 = 0.9997  验证准确率 = 0.8410
```

## 6. 画成曲线

用[《Jupyter》](./lesson42_2_Jupyter.md)那一页学的 matplotlib，把两个列表画出来。那一页用 `plt.plot(横坐标, 纵坐标)` 画过一条 Loss 折线，这里画两条：

```python
import matplotlib.pyplot as plt

epochs = range(1, len(train_losses) + 1)               # 横坐标：第 1 轮到第 60 轮
plt.plot(epochs, train_losses, label="train loss")     # 第一条线：训练集 Loss
plt.plot(epochs, val_losses, label="val loss")         # 第二条线：验证集 Loss
plt.xlabel("epoch")
plt.ylabel("loss")
plt.legend()                                           # 显示每条线的名字
plt.show()
```

`len(train_losses)` 是 60，`range(1, 61)` 就是 1 到 60，和两个列表里的 60 个数一一对应。

`label` 是每条线的名字，`plt.legend()` 把这些名字显示在图的角上。

运行后显示的图：

![训练 Loss 一路下降到接近 0；验证 Loss 在第 7 轮左右最低，之后一路上升到 1.15](./img/lesson47_1_loss.png)

### 怎么读这张图

**蓝线（训练 Loss）一路往下**，最后接近 0。训练准确率到了 0.9997：7671 条训练评论，几乎每一条都判对了。

**橙线（验证 Loss）先降后升。** 找一找最低点在哪一轮：

```python
best_epoch = val_losses.index(min(val_losses)) + 1
print("验证 Loss 最小的一轮:", best_epoch, "验证 Loss:", round(min(val_losses), 4))
```

运行结果：

```text
验证 Loss 最小的一轮: 7 验证 Loss: 0.3745
```

`min(val_losses)` 是最小的那个数，`.index(...)` 是它在列表里的位置。位置从 0 开始，轮数从 1 开始，所以要加 1。

第 7 轮以后，验证 Loss 一路上升，到第 60 轮变成了 1.15，是最低点的 3 倍（$1.1502\div0.3745\approx3.1$）。

**两条线越分越开，这就是过拟合。**

[《模型优化与过拟合》](../2_传统机器学习/lesson30_模型优化与过拟合.md)那一课学过这个词：模型在训练数据上越来越好，在没见过的数据上反而变差。打个比方，模型不再是在学「什么样的评论是差评」，而是在**背**这 7671 条评论的答案。背得越熟，训练集分数越高，可换一批新评论，就不灵了。

### 最后在测试集上考一次

```python
test_loss, test_acc = evaluate(model, test_data)
print("测试集准确率:", round(test_acc, 4))
```

运行结果：

```text
测试集准确率: 0.8411
```

只有 0.8411，比上一页那个更小的模型（每个字 32 个数、没有隐藏层，训练 30 轮，测试集 0.8786）还差。**模型变大了，反而更差了**，因为它有更多的参数去背答案。

### 训练准确率高，不代表模型好

这张图告诉我们两件事：

- **判断模型好不好，要看验证集，不能看训练集。** 训练集的 Loss 永远在降，只看它会以为越训练越好
- **训练不是越久越好。** 这个模型在第 7 轮左右就该停了

## 7. 小测

**1.** 训练集、验证集、测试集，分别用来干什么？

**2.** 为什么不能根据测试集的准确率，来决定训练几轮？

**3.** `with torch.no_grad():` 有什么用？什么时候用？

**4.** 一张 Loss 曲线：训练 Loss 一直下降，验证 Loss 在第 10 轮最低，之后一直上升。说明了什么？应该训练几轮？

**5.** 每一轮开头为什么要写 `model.train()`？

<details>
<summary>答案</summary>

1. 训练集：模型拿它来学，更新参数。验证集：训练过程中检查效果，决定训练几轮、用什么设置。测试集：全部决定好以后，最后考一次，看模型真正的水平。
2. 用测试集来做决定，就等于拿考题来复习。最后在测试集上的成绩会偏高，不再是模型真正的水平。
3. 不记录计算过程（不建计算图），省时间和内存。只看结果、不需要算梯度的时候用，比如评估。
4. 第 10 轮以后过拟合了，模型开始背训练集的答案。应该训练到第 10 轮左右。
5. 上一轮最后调用 `evaluate` 时，`model.eval()` 把模型切到了评估模式。训练前要切回训练模式，否则下一页的 dropout 这类层会按评估的方式工作。

</details>

## 8. 今天的作业

在 `nlp/course47/course47_1.ipynb` 里：

1. 跑通第 2～6 节的代码，画出 Loss 曲线
2. 找出验证 Loss 最小的那一轮，打印那一轮的验证 Loss
3. 打印第 1～10 轮的验证 Loss，看看它是怎么先降后升的

做完把曲线截图、代码输出和小测答案发给我。

<details>
<summary>参考答案（做完再看）</summary>

**第 1 题**

输出和正文一样，曲线和第 6 节的图一样。

**第 2 题**

就是第 6 节那两行：

```python
best_epoch = val_losses.index(min(val_losses)) + 1
print("验证 Loss 最小的一轮:", best_epoch, "验证 Loss:", round(min(val_losses), 4))
```

运行结果：

```text
验证 Loss 最小的一轮: 7 验证 Loss: 0.3745
```

**第 3 题**

```python
print("前 10 轮验证 Loss:", [round(v, 4) for v in val_losses[:10]])
```

运行结果：

```text
前 10 轮验证 Loss: [0.4338, 0.4041, 0.3875, 0.403, 0.3936, 0.3807, 0.3745, 0.3856, 0.415, 0.3887]
```

不是平滑地先降后升，中间有起伏：第 4 轮比第 3 轮高，后面又降下去，第 7 轮最低。所以判断「是不是该停了」，不能只看一轮，要看连续好几轮。这就是下一页「早停」的想法。

`[round(v, 4) for v in val_losses[:10]]` 是列表推导式，取前 10 个，每个保留 4 位小数。

</details>
