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

和上一课比，**只有最前面换了**：原来是人定规则的 TF-IDF，现在是模型自己学的 Embedding。后面的线性层和交叉熵都一样。

## 2. 准备数据

新建 `nlp/course46/course46_5.ipynb`。

### 读数据、划分

和第 37 课、上一课都一样：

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
```

### 建词表

用训练集建，只留出现 2 次以上的字：

```python
counter = Counter()
for text in texts_train:
    counter.update(text)

vocab = {"[PAD]": 0, "[UNK]": 1}
for ch, count in counter.most_common():
    if count >= 2:
        vocab[ch] = len(vocab)

print("词表大小:", len(vocab))
```

运行结果：

```text
词表大小: 1937
```

1935 个出现 2 次以上的字，加上 `[PAD]` 和 `[UNK]`，一共 1937 个。只出现过 1 次的字，都会变成 `[UNK]`。

### 文字变编号

和文本变张量那一页的 `encode` 一样，截断长度用 50：

```python
def encode(text, max_len=50):
    ids = [vocab.get(ch, 1) for ch in text[:max_len]]
    ids = ids + [0] * (max_len - len(ids))
    return ids
```

`max_len=50` 是默认值：调用时不写第二个参数，就用 50。

### Dataset

和 Dataset 那一页一样，只是在 `__init__` 里把文字转成编号：

```python
class ReviewDataset(Dataset):
    def __init__(self, texts, labels):
        self.input_ids = torch.tensor([encode(t) for t in texts])
        self.labels = torch.tensor(list(labels))

    def __len__(self):
        return len(self.labels)

    def __getitem__(self, i):
        return self.input_ids[i], self.labels[i]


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
        self.embedding = nn.Embedding(vocab_size, embed_dim, padding_idx=0)
        self.output = nn.Linear(embed_dim, 2)

    def forward(self, input_ids):
        vectors = self.embedding(input_ids)                       # (batch, 50, 32)
        mask = (input_ids != 0).float().unsqueeze(-1)             # (batch, 50, 1)
        sentence = (vectors * mask).sum(dim=1) / mask.sum(dim=1)  # (batch, 32)
        return self.output(sentence)                              # (batch, 2)
```

中间两行，就是上一页的 `mean_pool`。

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

Embedding 表 $1937\times32=61984$ 个，线性层 $2\times32+2=66$ 个，加起来 62050 个。

## 4. 训练

```python
def accuracy(model, data):
    predictions = model(data.input_ids).argmax(dim=1)
    return (predictions == data.labels).float().mean().item()


train_loader = DataLoader(train_data, batch_size=64, shuffle=True)
optimizer = torch.optim.SGD(model.parameters(), lr=2.0)
loss_fn = nn.CrossEntropyLoss()

for epoch in range(1, 31):
    for input_ids, labels in train_loader:
        optimizer.zero_grad()
        logits = model(input_ids)
        loss = loss_fn(logits, labels)
        loss.backward()
        optimizer.step()

    if epoch % 5 == 0:
        print(f"第 {epoch} 轮  训练集准确率 = {accuracy(model, train_data):.4f}  "
              f"测试集准确率 = {accuracy(model, test_data):.4f}")
```

这里：

- `accuracy` 和上一课一样，只是数据从 `data.input_ids`、`data.labels` 里拿
- 训练循环是 Dataset 那一页讲的两层循环：外层是轮，内层是批。一轮 150 批，参数更新 150 次
- `range(1, 31)` 是 1 到 30，一共 30 轮

运行结果（在我的电脑上大约 8 秒）：

```text
第 5 轮  训练集准确率 = 0.8767  测试集准确率 = 0.8653
第 10 轮  训练集准确率 = 0.8855  测试集准确率 = 0.8749
第 15 轮  训练集准确率 = 0.8978  测试集准确率 = 0.8745
第 20 轮  训练集准确率 = 0.9004  测试集准确率 = 0.8732
第 25 轮  训练集准确率 = 0.9054  测试集准确率 = 0.8716
第 30 轮  训练集准确率 = 0.9086  测试集准确率 = 0.8786
```

只训练了 5 轮，测试集就到了 0.865。上一课 TF-IDF 模型整批训练，到第 200 轮才 0.878。分小批、每批更新一次，学得快得多。

## 5. 和上一课比一比

| 模型 | 文字怎么变数字 | 参数个数 | 测试集准确率 |
|---|---|---:|---:|
| 第 37 课：sklearn 逻辑回归 | TF-IDF（人定的规则） | | 0.8803 |
| 上一课模型一：`nn.Linear(3000, 2)` | TF-IDF | 6002 | 0.8862 |
| 上一课模型二：隐藏层 64 | TF-IDF | 192194 | 0.8803 |
| **这一页：Embedding** | **模型自己学的字向量** | 62050 | 0.8786 |

结果差不多，还略低一点。

这不是失败。这个模型**没有用任何人定的规则**：没有分词，没有 TF-IDF 公式，每个字的向量一开始都是随机数，全靠这 9589 条评论自己学出来，就达到了差不多的水平。

为什么没有超过 TF-IDF，第 8 节再说。先看看它到底学到了什么。

## 6. 模型学到了什么？

每个字都有一个 32 维的向量。直接看 32 个数，看不出什么。但可以换个问法：**每个字，会把评论往好评推，还是往差评推？**

### 怎么算

句子向量是所有字向量的平均。线性层算出两个分数，好评分数减差评分数：

$$
\text{好评分数}-\text{差评分数}=\text{句子向量}\cdot(\text{好评那行权重}-\text{差评那行权重})+\text{常数}
$$

句子向量是各个字向量的平均，所以这个差也等于**每个字各自贡献的平均**。每个字的贡献就是：

$$
\text{这个字的向量}\cdot(\text{好评那行权重}-\text{差评那行权重})
$$

正的，往好评推；负的，往差评推。

```python
direction = model.output.weight[1] - model.output.weight[0]
scores = model.embedding.weight @ direction
id_to_char = {i: ch for ch, i in vocab.items()}

common = [i for ch, i in vocab.items() if counter[ch] >= 30]
common.sort(key=lambda i: scores[i].item())
print("最往差评推的字:", [id_to_char[i] for i in common[:15]])
print("最往好评推的字:", [id_to_char[i] for i in common[-15:][::-1]])

for ch in ["慢", "凉", "难", "好", "香", "快", "的", "了"]:
    print(ch, round(scores[vocab[ch]].item(), 3))
```

这里：

- `model.output.weight` 形状是 `(2, 32)`：第 0 行是差评分数的权重，第 1 行是好评分数的权重
- `model.embedding.weight @ direction`：表里每个字的向量，都和 `direction` 做一次点积，得到每个字的贡献
- `id_to_char`：把词表反过来，从编号查字
- `common`：只看训练集里出现 30 次以上的字，太少见的字学得不准
- `sort(key=...)`：按贡献从小到大排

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

### 看看这些字

**意思很直白的：**「差」「难」往差评推，「赞」「棒」往好评推。「慢」「凉」是负的，「快」「香」「好」是正的。「的」「了」几乎是 0，它们好评差评里都常见，不偏向哪边。

**单看一个字奇怪，放进常见说法里就明白了**（我在训练集里统计过）：

| 字 | 常见说法 | 统计 |
|---|---|---|
| 错 | 不错 | 含「错」的 1178 条评论里，990 条是「不错」 |
| 辛 | 辛苦 | 201 条里 198 条是「辛苦」 |
| 哥 | 小哥 | 295 条里 233 条是「小哥」（送餐小哥） |
| 般 | 一般 | 488 条全是「一般」 |
| 半 | 一个半小时 | 差评里出现 518 条，好评里只有 32 条 |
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
ids = torch.tensor([encode(t) for t in new_reviews])
probs = torch.softmax(model(ids), dim=1)
for text, p in zip(new_reviews, probs):
    print(f"{text}  差评 {p[0].item():.3f}  好评 {p[1].item():.3f}")
```

运行结果：

```text
送餐太慢了，菜都凉了  差评 0.999  好评 0.001
味道很好，下次还点  差评 0.022  好评 0.978
包装很精致，但是味道一般  差评 0.902  好评 0.098
等了一个半小时  差评 0.999  好评 0.001
```

四条都判对了。「等了一个半小时」没有一个情感词，模型还是判成了差评。第 6 节看到，「半」是很往差评推的字之一。

## 8. 为什么没有超过 TF-IDF？

### 原因一：平均把顺序丢掉了

试两组字完全一样、顺序不同的评论：

```python
for pair in (["不好吃", "好吃不"], ["好吃，就是太慢", "太慢，就是好吃"]):
    ids = torch.tensor([encode(t) for t in pair])
    p = torch.softmax(model(ids), dim=1)
    for t, q in zip(pair, p):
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

因为平均池化只是把字的向量加起来再除，**先加谁后加谁，结果都一样**。「好吃，就是太慢」重点在后半句，人读起来是差评；模型却判成了好评，因为它分不出哪个字在前、哪个在后。

TF-IDF 也有同样的问题：它也只看每个词出现了几次，不看顺序。我用上一课的 TF-IDF 模型试过，「不好吃」和「好吃不」的结果也完全一样。

### 原因二：按字切，词被拆开了

「不错」被拆成「不」和「错」两个字。「不」在「不好吃」里是差评，在「不错」里是好评；模型只能给「不」一个固定的向量，表达不了这种变化。

### 原因三：数据太少

模型只看了 9589 条评论，要从零学出 1937 个字的意思。第 38 课的 bge 也是学字的向量，但它是在海量的文字上训练出来的。

## 9. 接下来怎么办？

这三个问题，后面的课一个一个解决：

| 问题 | 在哪一课解决 |
|---|---|
| 平均丢掉了顺序 | 第 48 课：RNN、LSTM，按顺序一个字一个字地读 |
| 数据太少，从零学太难 | 第 5 阶段：用在海量文字上训练好的模型（BERT），再拿我们的数据微调 |

另外还有一个现象：训练集准确率 0.909，测试集 0.879，差了 3 个点，而且越训练差距越大。这是过拟合的迹象，下一课先学怎么发现和处理它。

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
