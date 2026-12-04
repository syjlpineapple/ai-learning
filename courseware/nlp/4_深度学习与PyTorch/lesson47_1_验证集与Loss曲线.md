---
kind: lesson
outline: [2, 2]
time: 50 分钟
uses: [验证集, "model.train() / model.eval()", "torch.no_grad()", Loss 曲线, 过拟合]
---

# 第 47 课（一）：验证集与 Loss 曲线

上一页训练 Embedding 模型时，每 5 轮看一次**测试集**的准确率，来判断训练得怎么样。

这其实有一个问题。这一页先说清楚问题在哪，再学一个新工具：**验证集**。然后把训练过程画成曲线，亲眼看看过拟合是什么样子。

## 1. 为什么不能一直看测试集？

第 27 课说过：测试集是用来**考试**的，训练时不能偷看。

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

df = pd.read_csv("../data/waimai_10k.csv")

texts_train, texts_test, y_train, y_test = train_test_split(
    df["review"],
    df["label"],
    test_size=0.2,
    random_state=42,
    stratify=df["label"]
)

texts_train, texts_val, y_train, y_val = train_test_split(
    texts_train,
    y_train,
    test_size=0.2,
    random_state=42,
    stratify=y_train
)

print("训练集:", len(texts_train), "验证集:", len(texts_val), "测试集:", len(texts_test))
```

运行结果：

```text
训练集: 7671 验证集: 1918 测试集: 2398
```

第一次划分和以前一样，测试集还是那 2398 条。第二次划分，是把 9589 条训练数据再分一次：80% 继续当训练集，20% 当验证集。

`train_test_split` 返回的变量名可以自己起。第二次把训练集的部分还叫 `texts_train`、`y_train`，就把原来的覆盖掉了。

### 词表和 Dataset

和上一页一样，只是**词表只用新的训练集建**（验证集也不能偷看）：

```python
counter = Counter()
for text in texts_train:
    counter.update(text)

vocab = {"[PAD]": 0, "[UNK]": 1}
for ch, count in counter.most_common():
    if count >= 2:
        vocab[ch] = len(vocab)

print("词表大小:", len(vocab))


def encode(text, max_len=50):
    ids = [vocab.get(ch, 1) for ch in text[:max_len]]
    ids = ids + [0] * (max_len - len(ids))
    return ids


class ReviewDataset(Dataset):
    def __init__(self, texts, labels):
        self.input_ids = torch.tensor([encode(t) for t in texts])
        self.labels = torch.tensor(list(labels))

    def __len__(self):
        return len(self.labels)

    def __getitem__(self, i):
        return self.input_ids[i], self.labels[i]


train_data = ReviewDataset(texts_train, y_train)
val_data = ReviewDataset(texts_val, y_val)
test_data = ReviewDataset(texts_test, y_test)
```

运行结果：

```text
词表大小: 1817
```

训练集少了，出现 2 次以上的字也少了一些，词表从 1937 变成了 1817。

## 3. 模型：大一点

为了把过拟合看得更清楚，这一页把模型加大：每个字 64 个数，平均池化以后，再加一个 64 个神经元的隐藏层。

```python
class ReviewNet(nn.Module):
    def __init__(self, vocab_size, embed_dim, n_hidden):
        super().__init__()
        self.embedding = nn.Embedding(vocab_size, embed_dim, padding_idx=0)
        self.hidden = nn.Linear(embed_dim, n_hidden)
        self.output = nn.Linear(n_hidden, 2)

    def forward(self, input_ids):
        vectors = self.embedding(input_ids)
        mask = (input_ids != 0).float().unsqueeze(-1)
        sentence = (vectors * mask).sum(dim=1) / mask.sum(dim=1)
        h = torch.relu(self.hidden(sentence))
        return self.output(h)
```

和上一页的模型比，只是在平均池化和输出层之间，多了一个隐藏层加 ReLU。

## 4. 评估要换个写法

训练时要算梯度。可**评估**（算验证集、测试集的 Loss 和准确率）时，只是看看结果，不更新参数，用不着梯度。

写一个专门评估的函数：

```python
loss_fn = nn.CrossEntropyLoss()


def evaluate(model, data):
    model.eval()
    with torch.no_grad():
        logits = model(data.input_ids)
        loss = loss_fn(logits, data.labels).item()
        acc = (logits.argmax(dim=1) == data.labels).float().mean().item()
    return loss, acc
```

这个函数同时返回 Loss 和准确率。里面有两个新写法。

### torch.no_grad()：不记账

梯度会累加那一页讲过：PyTorch 会把每一步计算记下来（计算图），后面才能往回算梯度。

`with torch.no_grad():` 的意思是：**下面缩进的这几行，不用记了。** 评估时用它，省时间，也省内存。

对比一下：

```python
x = model(val_data.input_ids[:2])
print(x.requires_grad, x.grad_fn is not None)

with torch.no_grad():
    y = model(val_data.input_ids[:2])
print(y.requires_grad, y.grad_fn)
```

运行结果：

```text
True True
False None
```

不加 `no_grad`，算出来的结果带着 `grad_fn`，PyTorch 记了账；加了以后，`grad_fn` 是 `None`，没有记。

`with` 你在 [AI 课 Day 11](../../ai/1_Python基础/day11_文件读写与JSON.md) 用 `with open(...)` 读写文件时用过，意思是「下面这一块，在某种状态下执行」，缩进结束，状态就恢复了。

### model.eval() 和 model.train()：切换模式

模型有两种模式：**训练模式**和**评估模式**。

```python
print(model.training)
model.train()
print(model.training)
```

`model.eval()` 以后，`model.training` 是 `False`；`model.train()` 以后，变回 `True`。

运行结果（接着上面 `evaluate` 调用之后）：

```text
False
True
```

现在的模型，两种模式算出来的结果一样。但有些层，训练时和评估时的做法不同，下一页的 dropout 就是。所以养成习惯：**训练前 `model.train()`，评估前 `model.eval()`。**

## 5. 训练，每一轮都记下 Loss

```python
torch.manual_seed(0)
model = ReviewNet(len(vocab), 64, 64)
train_loader = DataLoader(train_data, batch_size=64, shuffle=True)
optimizer = torch.optim.SGD(model.parameters(), lr=1.0)

train_losses = []
val_losses = []

for epoch in range(1, 61):
    model.train()
    for input_ids, labels in train_loader:
        optimizer.zero_grad()
        loss = loss_fn(model(input_ids), labels)
        loss.backward()
        optimizer.step()

    train_loss, train_acc = evaluate(model, train_data)
    val_loss, val_acc = evaluate(model, val_data)
    train_losses.append(train_loss)
    val_losses.append(val_loss)

    if epoch % 5 == 0:
        print(f"第 {epoch} 轮  训练 Loss = {train_loss:.4f}  验证 Loss = {val_loss:.4f}  "
              f"训练准确率 = {train_acc:.4f}  验证准确率 = {val_acc:.4f}")
```

这里：

- 每一轮开头 `model.train()`：因为上一轮最后调用了 `evaluate`，模型被切到了评估模式，要切回来
- 每一轮训练完，用 `evaluate` 算一次训练集和验证集的 Loss，存进两个列表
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

用 Jupyter 那一页学的 matplotlib，把两个列表画出来：

```python
import matplotlib.pyplot as plt

epochs = range(1, len(train_losses) + 1)
plt.plot(epochs, train_losses, label="train loss")
plt.plot(epochs, val_losses, label="val loss")
plt.xlabel("epoch")
plt.ylabel("loss")
plt.legend()
plt.show()
```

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

第 7 轮以后，验证 Loss 一路上升，到第 60 轮变成了 1.15，是最低点的 3 倍。

**两条线越分越开，这就是过拟合。**

[第 30 课](../2_传统机器学习/lesson30_模型优化与过拟合.md)学过这个词：模型在训练数据上越来越好，在没见过的数据上反而变差。打个比方，模型不再是在学「什么样的评论是差评」，而是在**背**这 7671 条评论的答案。背得越熟，训练集分数越高，可换一批新评论，就不灵了。

### 最后在测试集上考一次

```python
test_loss, test_acc = evaluate(model, test_data)
print("测试集准确率:", round(test_acc, 4))
```

运行结果：

```text
测试集准确率: 0.8411
```

只有 0.8411，比上一页那个更小的模型（0.8786）还差。**模型变大了，反而更差了**，因为它有更多的参数去背答案。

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
