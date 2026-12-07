---
kind: lesson
outline: [2, 2]
time: 50 分钟（选学）
uses: [TextCNN, "nn.Conv1d", 卷积核, 最大池化, 局部短语]
---

# 第 48 课（三）：TextCNN（选学）

> 这一页是选学。主线先掌握 RNN、LSTM 和下一页的注意力问题即可。TextCNN 是另一条处理文本顺序的路线，适合用来理解“卷积在文字上做什么”。

LSTM 从左到右逐个读字，最后拿到一个句末状态。TextCNN 不这样读。它拿一个小窗口在句子上滑动，每次只看相邻的几个字，寻找有用的局部短语。

例如窗口宽度是 3，它会依次看：

```text
不 / 好 / 吃    好 / 吃 / ，    吃 / ， / 但    ……
```

「不 好 吃」这三个字连在一起，比孤立地看「不」「好」「吃」更有意义。TextCNN 正是要学习这类局部模式。

## 1. 从图片卷积换成文本卷积

图片里的卷积核在二维格子上滑动，找边缘、纹理。文本没有二维像素，只有从左到右的字序列，所以 TextCNN 的卷积核只沿**序列长度**这一个方向滑动。

我们仍然让每个字先变成 32 维 Embedding。以 5 个字为例，形状从左到右是：

```text
5 个字的编号              (batch, 5)
        ↓ Embedding
5 个字向量，每字 32 个数   (batch, 5, 32)
        ↓ transpose
32 个通道、每个通道长 5    (batch, 32, 5)
        ↓ Conv1d(kernel_size=3)
64 个局部特征、每个长 3    (batch, 64, 3)
        ↓ 每个特征取最大值
一句话的 64 个数           (batch, 64)
        ↓ Linear
差评、好评两个分数         (batch, 2)
```

`nn.Conv1d` 要求输入形状是 `(batch, 通道数, 长度)`。Embedding 给出的却是 `(batch, 长度, 向量维度)`，所以要用 `.transpose(1, 2)` 交换后两维。

## 2. 先把“滑动找最大”手算一遍

先假装卷积已经对每个 3 字窗口算出了一个“像不像差评短语”的分数：

| 窗口 | 分数 |
|---|---:|
| 「不 好 吃」 | 4.2 |
| 「好 吃 ，」 | 0.6 |
| 「吃 ， 但」 | 1.1 |

最大池化（max pooling）取最大的 4.2。它的意思不是“这句话平均有多差”，而是“这句话里是否**出现过**一个很像这个模式的局部片段”。

一个卷积核只能找一种模式。真实模型放 64 个卷积核：有的可能对「太 慢 了」敏感，有的可能对「不 好 吃」敏感，有的可能对正面短语敏感。每个卷积核各取一个最大值，最后得到 64 个数。

## 3. nn.Conv1d 的形状验证

先不训练，只验证 transpose 和卷积的形状。

```python
import torch
import torch.nn as nn

torch.manual_seed(0)
vectors = torch.randn(2, 5, 32)                 # 2 条句子、各 5 个字、每字 32 个数
conv = nn.Conv1d(in_channels=32, out_channels=64, kernel_size=3)

channels_first = vectors.transpose(1, 2)         # Conv1d 要 (batch, 通道数, 长度)
features = conv(channels_first)                  # 3 个连续字一组地滑动
sentence = features.max(dim=2).values            # 每个卷积核取序列方向上的最大值

print("Embedding 输出:", vectors.shape)
print("交换维度后:", channels_first.shape)
print("卷积后:", features.shape)
print("最大池化后:", sentence.shape)
```

运行结果：

```text
Embedding 输出: torch.Size([2, 5, 32])
交换维度后: torch.Size([2, 32, 5])
卷积后: torch.Size([2, 64, 3])
最大池化后: torch.Size([2, 64])
```

卷积后长度为什么从 5 变 3？窗口宽度是 3，又没有在两端补位置，所以可放的起点只有 0、1、2：一共 $5-3+1=3$ 个窗口。

## 4. 完整实验：Embedding → Conv1d → 最大池化 → 分类

新建 `nlp/course48/lesson48_3.ipynb`。以下代码和上一页的 LSTM 一样，使用同一份 7671 / 1918 / 2398 的数据划分、同一份训练集词表和同样的早停规则。代码完整写在这里，不需要回看上一页。

```python
from collections import Counter
import copy

import pandas as pd
import torch
import torch.nn as nn
from sklearn.model_selection import train_test_split
from torch.utils.data import DataLoader, Dataset

# ---------- 数据、划分和词表 ----------
df = pd.read_csv("../data/waimai_10k.csv")
texts_train, texts_test, y_train, y_test = train_test_split(
    df["review"], df["label"], test_size=0.2, random_state=42, stratify=df["label"]
)
texts_train, texts_val, y_train, y_val = train_test_split(
    texts_train, y_train, test_size=0.2, random_state=42, stratify=y_train
)

counter = Counter()
for text in texts_train:
    counter.update(text)                         # 只用训练集建立词表
vocab = {"[PAD]": 0, "[UNK]": 1}
for ch, count in counter.most_common():
    if count >= 2:
        vocab[ch] = len(vocab)

def encode(text, max_len=50):
    ids = [vocab.get(ch, 1) for ch in text[:max_len]]
    return ids + [0] * (max_len - len(ids))

class ReviewDataset(Dataset):
    def __init__(self, texts, labels):
        self.input_ids = torch.tensor([encode(text) for text in texts])
        self.labels = torch.tensor(list(labels))

    def __len__(self):
        return len(self.labels)

    def __getitem__(self, index):
        return self.input_ids[index], self.labels[index]

train_data = ReviewDataset(texts_train, y_train)
val_data = ReviewDataset(texts_val, y_val)
test_data = ReviewDataset(texts_test, y_test)
print("训练集:", len(train_data), "验证集:", len(val_data), "测试集:", len(test_data))
print("词表大小:", len(vocab))

# ---------- 模型 ----------
class TextCNN(nn.Module):
    def __init__(self, vocab_size, embed_dim, channels):
        super().__init__()
        self.embedding = nn.Embedding(vocab_size, embed_dim, padding_idx=0)  # 编号 -> 字向量
        self.conv = nn.Conv1d(embed_dim, channels, kernel_size=3)             # 连续 3 个字 -> 局部特征
        self.output = nn.Linear(channels, 2)                                   # 64 个最强局部特征 -> 两类分数

    def forward(self, input_ids):
        vectors = self.embedding(input_ids)                    # (batch, 50, 32)
        channels_first = vectors.transpose(1, 2)                # (batch, 32, 50)
        features = torch.relu(self.conv(channels_first))        # (batch, 64, 48)，每个卷积核在句中滑动
        sentence = features.max(dim=2).values                   # (batch, 64)，每个卷积核留下最强的一个位置
        return self.output(sentence)                            # (batch, 2)

loss_fn = nn.CrossEntropyLoss()

def evaluate(model, data):
    model.eval()
    with torch.no_grad():
        logits = model(data.input_ids)
        loss = loss_fn(logits, data.labels).item()
        accuracy = (logits.argmax(dim=1) == data.labels).float().mean().item()
    return loss, accuracy

# ---------- 训练和早停 ----------
torch.manual_seed(0)
model = TextCNN(len(vocab), embed_dim=32, channels=64)
train_loader = DataLoader(train_data, batch_size=64, shuffle=True)
optimizer = torch.optim.SGD(model.parameters(), lr=1.0)

best_val_loss = float("inf")
best_state = None
best_epoch = 0
bad_epochs = 0
patience = 5

for epoch in range(1, 31):
    model.train()
    for input_ids, labels in train_loader:
        optimizer.zero_grad()
        loss = loss_fn(model(input_ids), labels)
        loss.backward()
        optimizer.step()

    val_loss, val_acc = evaluate(model, val_data)
    if val_loss < best_val_loss:
        best_val_loss = val_loss
        best_state = copy.deepcopy(model.state_dict())
        best_epoch = epoch
        bad_epochs = 0
        print(f"第 {epoch} 轮  验证 Loss = {val_loss:.4f}  验证准确率 = {val_acc:.4f}  ← 最好")
    else:
        bad_epochs += 1
        print(f"第 {epoch} 轮  验证 Loss = {val_loss:.4f}  验证准确率 = {val_acc:.4f}  （连续 {bad_epochs} 轮没变好）")
        if bad_epochs == patience:
            print(f"连续 {patience} 轮没变好，停止训练")
            break

model.load_state_dict(best_state)                         # 读回验证集最好的那版
print("最好的是第", best_epoch, "轮，验证 Loss =", round(best_val_loss, 4))
test_loss, test_acc = evaluate(model, test_data)          # 最后才看测试集一次
print("测试 Loss =", round(test_loss, 4), "测试准确率 =", round(test_acc, 4))
```

运行结果：

```text
训练集: 7671 验证集: 1918 测试集: 2398
词表大小: 1817
第 1 轮  验证 Loss = 0.5299  验证准确率 = 0.7357  ← 最好
……
第 5 轮  验证 Loss = 0.3849  验证准确率 = 0.8597  ← 最好
……
第 10 轮  验证 Loss = 0.4716  验证准确率 = 0.8358  （连续 5 轮没变好）
连续 5 轮没变好，停止训练
最好的是第 5 轮，验证 Loss = 0.3849
测试 Loss = 0.3862 测试准确率 = 0.8603
```

模型参数数目是 64,482：

- Embedding：$1817\times32=58144$
- 卷积层：64 个卷积核，每个有 $32\times3$ 个权重和 1 个偏置，$64\times(32\times3+1)=6208$
- 输出层：$64\times2+2=130$

总数：$58144+6208+130=64482$。

## 5. 它解决了什么，没解决什么？

TextCNN 看得到局部顺序。「不 好 吃」和「好 吃 不」经过宽度为 3 的窗口，看到的是不同的 3 字片段，所以它可以给不同结果：

```python
for pair in (("不好吃", "好吃不"), ("好吃，就是太慢", "太慢，就是好吃")):
    input_ids = torch.tensor([encode(text) for text in pair])
    with torch.no_grad():
        good_probabilities = torch.softmax(model(input_ids), dim=1)[:, 1]
    print(pair, [round(p.item(), 4) for p in good_probabilities])
```

运行结果：

```text
('不好吃', '好吃不') [0.0887, 0.3002]
('好吃，就是太慢', '太慢，就是好吃') [0.069, 0.3059]
```

它没有把第二组判得很理想，但两句已经不再是同一个结果。这说明它看到了局部顺序。

它的限制也很明确：窗口宽度是 3 时，卷积核一次最多直接看 3 个相邻字。隔很远的两个词之间的关系，不是它擅长的事。RNN/LSTM 能按顺序把远处信息带到后面，但不能完全并行；TextCNN 可以并行扫描所有窗口，却天然更关注局部短语。下一页会把这些限制放在一起，说明为什么还需要注意力。

## 6. 小测

**1.** `nn.Conv1d` 前为什么要写 `vectors.transpose(1, 2)`？

**2.** 长度是 5、卷积核宽度是 3、不补边时，为什么卷积输出长度是 3？

**3.** 最大池化在 TextCNN 里取的是什么？为什么不是平均？

**4.** TextCNN 和 LSTM，各自更擅长什么？

<details>
<summary>答案</summary>

1. Embedding 输出是 `(batch, 长度, 向量维度)`，`Conv1d` 要求 `(batch, 通道数, 长度)`；字向量的 32 个维度在卷积里就是 32 个输入通道。
2. 窗口可以从位置 0、1、2 开始，共 $5-3+1=3$ 个位置。
3. 每个卷积核在所有位置的输出里取最大值，保留“这句话里最像某种局部模式”的强度。平均会把一个很强的「不好吃」模式和许多无关位置平均掉。
4. TextCNN 并行找相邻短语，擅长局部模式；LSTM 逐字读取，能让后面的状态依赖前面较远的位置。

</details>

## 7. 今天的作业

1. 跑通第 4 节的完整代码。
2. 把 `kernel_size=3` 改成 2，并在 `forward` 中保留其余代码不变。记录参数个数、最好轮次和测试准确率。
3. 解释「不好吃」为什么适合被卷积核宽度 3 直接捕捉；再举一个超过 3 个字的长距离关系，说明 TextCNN 为什么不一定擅长它。

<details>
<summary>参考答案（做完再看）</summary>

**第 1 题**

输出与正文一致：第 5 轮验证 Loss 最低，为 0.3849；第 10 轮满足 patience 5 停止；读回第 5 轮参数后，测试准确率为 0.8603。

**第 2 题**

只改这一行：

```python
self.conv = nn.Conv1d(embed_dim, channels, kernel_size=2)
```

宽度为 2 时，卷积层参数变为 $64\times(32\times2+1)=4160$，总参数为 $58144+4160+130=62434$。其余结果请以自己的实际运行为准。

**第 3 题**

「不好吃」正好是 3 个相邻字，一个宽度 3 的卷积核能把它作为一个窗口直接打分。像「虽然菜好吃，但是配送等了很久」里“好吃”和“等了很久”相距较远，单个宽度 3 窗口看不到两边的关系。

</details>
