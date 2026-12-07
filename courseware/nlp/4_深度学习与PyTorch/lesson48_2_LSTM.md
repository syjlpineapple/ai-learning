---
kind: lesson
outline: [2, 2]
time: 70 分钟
uses: [LSTM, 梯度消失, 门, cell state, "nn.LSTM", 早停]
---

# 第 48 课（二）：LSTM

上一页的 RNN 每读一个字，就把「目前记住的所有信息」压进一个固定长度的 hidden state。它能保留顺序，但一句话很长时，句首的信息需要经过很多次 $\tanh$ 和矩阵乘法才走到句尾。训练时，句尾的误差信号也要沿相同的长路往回传，数值常常越乘越小，几乎传不到前面。这叫**梯度消失**。

LSTM（Long Short-Term Memory，长短期记忆网络）在 RNN 的基础上多放了一条更稳定的记忆通道，并用几个“门”控制什么该忘、什么该写、什么该拿出来。不是每句话都能记住，也不是门在读中文规则；门里的数同样是从训练数据中学出来的。

这一页先用一个数看门怎么工作，再用与第 47 课**完全相同**的数据划分训练 LSTM。这样才能和前面的平均池化模型公平比较。

## 1. 为什么普通 RNN 容易忘？

RNN 的状态反复经过：

$$
h_t=\tanh(W_xx_t+W_hh_{t-1}+b)
$$

假设某个旧信息每一步只保留一半。读 1 个字后剩 0.5，读 10 个字后是：

$$
0.5^{10}=0.0009765625
$$

它已经很小了。真实网络不是简单乘 0.5，但反复的矩阵乘法和 $\tanh$ 会有同样的风险：早期的信息和它的梯度会慢慢衰减。

LSTM 的核心不是“永远不忘”，而是给模型一条 cell state（单元状态，记为 $c_t$）通道。每一步可以保留旧的 $c_{t-1}$，也可以加进新内容。

## 2. 三个门：忘什么、写什么、拿什么

LSTM 内部有三个 0 到 1 之间的门。先不展开它们各自的权重，先看门算出的数怎么用：

| 门 | 记号 | 直觉 | 接近 0 时 | 接近 1 时 |
|---|---|---|---|---|
| 遗忘门 | $f_t$ | 旧记忆留多少 | 基本忘掉旧记忆 | 大部分保留 |
| 输入门 | $i_t$ | 新内容写多少 | 几乎不写 | 大量写入 |
| 输出门 | $o_t$ | 从记忆里拿多少给当前状态 | 少给 | 多给 |

另外有一个候选新内容 $g_t$，范围是 -1 到 1。LSTM 的两条最重要公式：

$$
c_t=f_t\odot c_{t-1}+i_t\odot g_t
$$

$$
h_t=o_t\odot\tanh(c_t)
$$

| 记号 | 是什么 |
|---|---|
| $c_{t-1}$、$c_t$ | 上一步、这一步的长期记忆 |
| $h_t$ | 这一步交给下一个位置和分类器看的状态 |
| $\odot$ | 对应位置相乘，不是矩阵乘法 |
| $f_t$、$i_t$、$o_t$ | 三个门的输出，取值在 0 到 1 |
| $g_t$ | 这一步想写入的候选内容，取值在 -1 到 1 |

门本身是用当前字 $x_t$ 和上一状态 $h_{t-1}$ 经过线性层、Sigmoid 算出来的。例如遗忘门是：

$$
f_t=\sigma(W_fx_t+U_fh_{t-1}+b_f)
$$

Sigmoid 会把任何数压到 0 到 1，所以它很适合当“开多少”的门。其余两个门和候选内容也有自己的权重；候选内容用 $\tanh$。现在不要求记住全部四组公式，先把 $c_t$、$h_t$ 的更新过程算懂。

### 手算一个 1 维 LSTM 单元

假设某一步已经由前面的计算得到下面的门和候选内容：

| 数 | 值 | 意思 |
|---|---:|---|
| $c_{t-1}$ | 0 | 之前还没有记忆 |
| $f_t$ | 0.2 | 旧记忆留 20% |
| $i_t$ | 0.8 | 候选内容写入 80% |
| $g_t$ | 0.6 | 这一步建议写入的内容 |
| $o_t$ | 0.9 | 把 90% 的记忆交给当前状态 |

**第一步，更新记忆：**

$$
c_t=0.2\times0+0.8\times0.6=0.48
$$

**第二步，取出当前状态：**

$$
h_t=0.9\times\tanh(0.48)\approx0.4016
$$

如果遗忘门改成 1，旧记忆就完整保留；如果输入门改成 0，新候选内容就完全不写入。门让模型可以按上下文选择，而不是每一步都强制覆盖旧状态。

```python
import numpy as np

c_previous = 0.0      # c_(t-1)
forget_gate = 0.2     # f_t
input_gate = 0.8      # i_t
candidate = 0.6       # g_t
output_gate = 0.9     # o_t

c_now = forget_gate * c_previous + input_gate * candidate
h_now = output_gate * np.tanh(c_now)

print("c_t =", round(c_now, 4))
print("h_t =", round(h_now, 4))
```

运行结果：

```text
c_t = 0.48
h_t = 0.4016
```

这段代码不是在训练 LSTM，只是在验证上面的两条公式。真实的 `nn.LSTM` 会自己学习：看见某个字、处在某种上下文时，三个门应该分别开多大。

## 3. nn.LSTM 的输出形状

`nn.LSTM` 的输入形状和上一页 `nn.RNN` 一样。区别是它除了 `output` 和最后的 hidden state，还返回最后的 cell state。

```python
import torch
import torch.nn as nn

torch.manual_seed(0)
lstm = nn.LSTM(input_size=32, hidden_size=64, batch_first=True)
vectors = torch.randn(2, 5, 32)                 # 2 条句子、5 个字、每字 32 个数

outputs, (h_n, c_n) = lstm(vectors)
print("outputs:", outputs.shape)
print("h_n:", h_n.shape)
print("c_n:", c_n.shape)
```

运行结果：

```text
outputs: torch.Size([2, 5, 64])
h_n: torch.Size([1, 2, 64])
c_n: torch.Size([1, 2, 64])
```

这里：

- `outputs`：每条句子、每个位置的 $h_t$，形状是 `(批大小, 序列长度, hidden_size)`
- `h_n`：最后一步的 $h_t$。`1` 是 1 层 LSTM，`2` 是两条句子
- `c_n`：最后一步的 $c_t$，形状相同

分类器要用的是每个真字序列的最后一个 `output`。`h_n` 对长度完全相同、没有补齐的句子也能用；我们的评论补到 50 个位置，仍然要按真字数从 `outputs` 中取，不能让 `[PAD]` 继续改状态。

## 4. 完整实验：和第 47 课保持同一份数据

新建 `nlp/course48/lesson48_2.ipynb`。下面代码从读数据到训练全部写在这一页，不用回去复制。它和第 47 课保持同一规则：11987 条评论先分出 2398 条测试集，再从剩下的数据分出 7671 条训练集和 1918 条验证集；词表只用训练集建立。

### 数据、词表和 Dataset

```python
from collections import Counter
import copy

import pandas as pd
import torch
import torch.nn as nn
from sklearn.model_selection import train_test_split
from torch.utils.data import DataLoader, Dataset

# 读入 11987 条评论：label 为 1 是好评，0 是差评
df = pd.read_csv("../data/waimai_10k.csv")

# 第一次分出从不参与训练决策的测试集
texts_train, texts_test, y_train, y_test = train_test_split(
    df["review"], df["label"], test_size=0.2, random_state=42, stratify=df["label"]
)
# 再从训练部分分出验证集
texts_train, texts_val, y_train, y_val = train_test_split(
    texts_train, y_train, test_size=0.2, random_state=42, stratify=y_train
)

# 只数训练集里的字，避免验证集、测试集泄漏进词表
counter = Counter()
for text in texts_train:
    counter.update(text)
vocab = {"[PAD]": 0, "[UNK]": 1}
for ch, count in counter.most_common():
    if count >= 2:
        vocab[ch] = len(vocab)

# 每条评论截到 50 个字；不够的位置补 0 号 [PAD]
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
```

运行结果：

```text
训练集: 7671 验证集: 1918 测试集: 2398
词表大小: 1817
```

### 模型：Embedding → LSTM → 最后一个真字的状态 → 分类

```python
class LSTMClassifier(nn.Module):
    def __init__(self, vocab_size, embed_dim, hidden_size):
        super().__init__()
        self.embedding = nn.Embedding(vocab_size, embed_dim, padding_idx=0)  # 0 号 PAD 向量固定为 0
        self.lstm = nn.LSTM(embed_dim, hidden_size, batch_first=True)         # 逐字读，保留顺序
        self.output = nn.Linear(hidden_size, 2)                                # 最后状态变成差评、好评两个分数

    def forward(self, input_ids):
        vectors = self.embedding(input_ids)                     # (batch, 50, 32)
        sequence_outputs, _ = self.lstm(vectors)                # (batch, 50, 64)
        lengths = (input_ids != 0).sum(dim=1).clamp_min(1)      # 每条评论的真字数；clamp_min 防止全 PAD 时变成 0
        last_positions = lengths - 1                             # Python 下标从 0 开始
        last_outputs = sequence_outputs[torch.arange(len(input_ids)), last_positions]  # (batch, 64)
        return self.output(last_outputs)                         # (batch, 2)

loss_fn = nn.CrossEntropyLoss()

# 评估不更新参数：切到 eval 模式，并关闭梯度记录
def evaluate(model, data):
    model.eval()
    with torch.no_grad():
        logits = model(data.input_ids)
        loss = loss_fn(logits, data.labels).item()
        accuracy = (logits.argmax(dim=1) == data.labels).float().mean().item()
    return loss, accuracy
```

`last_outputs` 那一行是本页最容易跳过、但不能省掉的一步。比如一条评论有 3 个真字，`lengths - 1` 是 2，所以取 `sequence_outputs[这条评论, 2]`；后面的 47 个 `[PAD]` 不参与分类。

### 训练、早停、最后才测试

第 47 课学过：用验证集选模型，用测试集只考一次。这里把最好的参数先复制到内存，避免不同实验共用同一个 `best_model.pt` 文件。

```python
torch.manual_seed(0)                                      # 固定模型初始参数和 DataLoader 的打乱顺序
model = LSTMClassifier(len(vocab), embed_dim=32, hidden_size=64)
train_loader = DataLoader(train_data, batch_size=64, shuffle=True)
optimizer = torch.optim.SGD(model.parameters(), lr=1.0)

best_val_loss = float("inf")
best_state = None
best_epoch = 0
bad_epochs = 0
patience = 5

for epoch in range(1, 31):                                # 最多训练 30 轮
    model.train()                                         # 训练模式
    for input_ids, labels in train_loader:
        optimizer.zero_grad()                             # 1. 清空上一批梯度
        loss = loss_fn(model(input_ids), labels)          # 2. 前向传播并算 Loss
        loss.backward()                                   # 3. 反向传播
        optimizer.step()                                  # 4. 更新参数

    val_loss, val_acc = evaluate(model, val_data)         # 只看验证集
    if val_loss < best_val_loss:
        best_val_loss = val_loss
        best_state = copy.deepcopy(model.state_dict())    # 复制这一版参数，后面不会被继续训练覆盖
        best_epoch = epoch
        bad_epochs = 0
        print(f"第 {epoch} 轮  验证 Loss = {val_loss:.4f}  验证准确率 = {val_acc:.4f}  ← 最好")
    else:
        bad_epochs += 1
        print(f"第 {epoch} 轮  验证 Loss = {val_loss:.4f}  验证准确率 = {val_acc:.4f}  （连续 {bad_epochs} 轮没变好）")
        if bad_epochs == patience:
            print(f"连续 {patience} 轮没变好，停止训练")
            break

model.load_state_dict(best_state)                          # 读回验证 Loss 最低的那一版
print("最好的是第", best_epoch, "轮，验证 Loss =", round(best_val_loss, 4))
test_loss, test_acc = evaluate(model, test_data)          # 全部决定后，第一次也是唯一一次看测试集
print("测试 Loss =", round(test_loss, 4), "测试准确率 =", round(test_acc, 4))
```

运行结果：

```text
第 1 轮  验证 Loss = 0.4606  验证准确率 = 0.7847  ← 最好
……
第 8 轮  验证 Loss = 0.3212  验证准确率 = 0.8754  ← 最好
第 9 轮  验证 Loss = 0.3552  验证准确率 = 0.8743  （连续 1 轮没变好）
……
第 13 轮  验证 Loss = 0.3670  验证准确率 = 0.8790  （连续 5 轮没变好）
连续 5 轮没变好，停止训练
最好的是第 8 轮，验证 Loss = 0.3212
测试 Loss = 0.3303 测试准确率 = 0.8757
```

这组数据、模型和学习率下，训练没有出现数值发散，因此**本页不引入梯度裁剪**。梯度裁剪是更长序列或训练不稳定时的补救工具，等真正遇到“梯度太大、Loss 变成 `nan`”的现象再专门学，不提前堆新概念。

## 5. 和平均池化、RNN 比一比

三行都是同一份训练/验证/测试划分、同一份 1817 字词表、每字 32 维、批量 64、种子 0、验证 Loss 早停（patience 5）后得到的实际结果：

| 模型 | 句子怎么变成一个向量 | 参数个数 | 最好轮次 | 测试准确率 |
|---|---|---:|---:|---:|
| 平均池化 | 全部字向量平均 | 58,210 | 33 | 0.8757 |
| RNN | 取最后一个真字的状态 | 64,546 | 12 | 0.8507 |
| LSTM | 取最后一个真字的状态 | 83,362 | 8 | 0.8757 |

平均池化这一行是按第 47 课相同的数据划分重新训练的结果，不是第 46 课那次 9589/2398 两份数据的结果，所以可以直接比较。

下面是三个序列模型每一轮的验证 Loss。实心点是各自验证 Loss 最低的轮次；RNN 和 TextCNN 都在之后连续 5 轮没有变好而早停，LSTM 也是如此。

![RNN、LSTM、TextCNN 的验证 Loss 曲线；LSTM 最低点约为 0.321，RNN 约为 0.370，TextCNN 约为 0.385](./img/lesson48_2_sequence_loss.png)

LSTM 没有在这份小数据上超过平均池化，但它多了一个重要能力：**顺序不同，结果可以不同。** 用刚才保存的最好模型试两组字相同、顺序不同的句子：

```python
for pair in (("不好吃", "好吃不"), ("好吃，就是太慢", "太慢，就是好吃")):
    input_ids = torch.tensor([encode(text) for text in pair])
    with torch.no_grad():
        good_probabilities = torch.softmax(model(input_ids), dim=1)[:, 1]
    print(pair, [round(p.item(), 4) for p in good_probabilities])
```

运行结果（每组两个数依次是好评概率）：

```text
('不好吃', '好吃不') [0.1785, 0.8269]
('好吃，就是太慢', '太慢，就是好吃') [0.6355, 0.3594]
```

它不再像平均池化那样对每组给出完全相同的概率，说明 LSTM 已经看到了顺序。

但“看到了顺序”不等于“每次都判断正确”。第一组合理：`不好吃` 更像差评，`好吃不` 在训练数据中可能是省略说法，模型偏向好评。第二组更值得警惕：人读「好吃，就是太慢」通常会认为后半句是抱怨，模型却给出 0.6355 的好评概率。这个小数据集的类似表达和标签并不完全一致，模型也还会犯错。后面要学错误分析，而不是只盯一个准确率。

## 6. 小测

**1.** 普通 RNN 的信息为什么可能传不到很远的位置？

**2.** $c_t=f_t\odot c_{t-1}+i_t\odot g_t$ 中，遗忘门和输入门各控制什么？

**3.** `nn.LSTM` 的 `outputs`、`h_n`、`c_n` 分别是什么？

**4.** 为什么这个模型不能直接拿 `outputs[:, -1]` 做分类？

**5.** LSTM 的测试准确率和平均池化一样，是否说明 LSTM 没有价值？

<details>
<summary>答案</summary>

1. 早期信息和梯度要经过很多次矩阵乘法、激活函数，数值可能反复缩小，最后接近 0。
2. 遗忘门决定旧记忆留多少；输入门决定候选新内容写多少。
3. `outputs` 是每个位置的 hidden state；`h_n` 是最后一步的 hidden state；`c_n` 是最后一步的 cell state。
4. 补齐后的最后一个位置往往是 `[PAD]`，不是句末真字；它可能改变状态。应按每条评论真字数取对应位置。
5. 不说明。LSTM 至少已经能区分相同字、不同顺序的句子；准确率还受数据量、训练设置和标签噪声影响。模型要看能力、错误案例和公平实验，不只看一个数。

</details>

## 7. 今天的作业

1. 跑通第 4 节的完整代码。
2. 把 `hidden_size=64` 改成 32，其他不变，记录最好轮次、验证 Loss 和测试准确率。
3. 用保存的最佳模型各预测你自己写的两条“字相同、顺序不同”的短句，说明结果是否不同。

<details>
<summary>参考答案（做完再看）</summary>

**第 1 题**

输出与正文一致：第 8 轮验证 Loss 最低，为 0.3212；第 13 轮早停；读回第 8 轮参数后，测试准确率为 0.8757。

**第 2 题**

只改建模这一行：

```python
model = LSTMClassifier(len(vocab), embed_dim=32, hidden_size=32)
```

其余训练代码不改。参数会变少，结果可能随初始化、数据打乱和训练轮次变化而变化；报告时要同时写出“最好的是第几轮”和“测试准确率”，不能只报一个最高数字。

**第 3 题**

直接复用正文最后的 `for pair in ...` 代码，只把 `pair` 改成自己的两句话。例如：

```python
pair = ("服务好但是菜凉了", "菜凉了但是服务好")
input_ids = torch.tensor([encode(text) for text in pair])
with torch.no_grad():
    good_probabilities = torch.softmax(model(input_ids), dim=1)[:, 1]
print(pair, [round(p.item(), 4) for p in good_probabilities])
```

两句话的概率可能不同，因为 LSTM 的状态更新顺序不同；不过不能把概率不同误解成一定判对，需要结合句子含义检查。

</details>
