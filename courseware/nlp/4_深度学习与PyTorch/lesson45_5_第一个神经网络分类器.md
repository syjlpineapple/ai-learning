---
kind: lesson
outline: [2, 2]
time: 60 分钟
uses: [TF-IDF 特征, 稀疏矩阵转 Tensor, nn.CrossEntropyLoss, 准确率, 和逻辑回归对比]
---

# 第 45 课（五）：第一个神经网络分类器

前面四页，网络只处理过 4 条编出来的评论。

这一页换成**真实的数据**：第 37 课那 11987 条外卖评论。用 PyTorch 训练两个模型，和第 37 课的逻辑回归比一比。

这一页代码多，建议分两次学：第 1～4 节一次，第 5～8 节一次。

## 1. 这一页要做什么

| 模型 | 输入 | 网络 |
|---|---|---|
| 第 37 课 | TF-IDF | sklearn 的逻辑回归 |
| 模型一 | TF-IDF | 一层 `nn.Linear(3000, 2)` |
| 模型二 | TF-IDF | 隐藏层 64 个神经元 + ReLU + 输出层 |

三个模型用**同样的数据划分**，测试集也一样，比较才公平。

## 2. 准备数据

新建 `nlp/course45/course45_5.ipynb`。

### 读数据、划分

和第 37 课一样：

```python
import jieba
import pandas as pd
import torch
import torch.nn as nn
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.model_selection import train_test_split

df = pd.read_csv("../data/waimai_10k.csv")

texts_train, texts_test, y_train, y_test = train_test_split(
    df["review"],
    df["label"],
    test_size=0.2,
    random_state=42,
    stratify=df["label"]
)

print("训练集:", len(texts_train), "测试集:", len(texts_test))
```

运行结果：

```text
训练集: 9589 测试集: 2398
```

路径写的是 `../data/waimai_10k.csv`：Notebook 在 `nlp/course45/` 里，`..` 是上一层 `nlp/`，数据在 `nlp/data/` 里。如果报 `FileNotFoundError`，先运行 `import os; print(os.getcwd())` 看看当前在哪个文件夹。

### TF-IDF

也和第 36、37 课一样，只多了一个 `max_features=3000`：

```python
def chinese_tokenizer(text):
    return jieba.lcut(text)


vectorizer = TfidfVectorizer(
    tokenizer=chinese_tokenizer,
    token_pattern=None,
    max_features=3000
)
X_train_tfidf = vectorizer.fit_transform(texts_train)
X_test_tfidf = vectorizer.transform(texts_test)

print("TF-IDF 形状:", X_train_tfidf.shape)
```

运行结果：

```text
TF-IDF 形状: (9589, 3000)
```

第一次运行时，jieba 会打印几行 `Building prefix dict ...`、`Loading model cost ...`，这是它在加载词典，不是报错。

`max_features=3000` 的意思是：**只保留出现次数最多的 3000 个词**。

为什么要限制？不限制的话，训练集一共有 9704 个词。下一步要把它变成 Tensor，词越多，占的内存越大。3000 个词已经够了：我用 sklearn 的逻辑回归试过，3000 个词的测试集准确率是 0.8828，用全部 9704 个词是 0.8803，差不多。

## 3. 变成 Tensor

`fit_transform` 返回的不是普通的数组，而是**稀疏矩阵**。

每条评论只有十几个词，3000 列里绝大多数都是 0。稀疏矩阵只存不是 0 的那些数，省地方。可 PyTorch 的 `nn.Linear` 要的是普通的 Tensor，所以要先转换：

```python
X_train = torch.tensor(X_train_tfidf.toarray(), dtype=torch.float32)
X_test = torch.tensor(X_test_tfidf.toarray(), dtype=torch.float32)
y_train_t = torch.tensor(y_train.values)
y_test_t = torch.tensor(y_test.values)

print("X_train:", X_train.shape, X_train.dtype)
print("y_train_t:", y_train_t.shape, y_train_t.dtype)
print("前 5 个标签:", y_train_t[:5])
```

运行结果：

```text
X_train: torch.Size([9589, 3000]) torch.float32
y_train_t: torch.Size([9589]) torch.int64
前 5 个标签: tensor([0, 0, 0, 0, 1])
```

这里：

- `.toarray()`：稀疏矩阵变成普通的 NumPy 数组，再用 `torch.tensor` 转成 Tensor
- `dtype=torch.float32`：输入要写成小数，不然和模型的权重相乘会报类型错误
- `y_train.values`：pandas 的一列取出里面的数组。标签本来就是整数 0 和 1，转出来是 `int64`。上一页说过，`nn.CrossEntropyLoss` 要的类别编号正好必须是整数

`X_train` 有 $9589\times3000$ 个数，大约 115 MB。这就是为什么要限制词数。

## 4. 准备两个函数

### 算准确率

```python
def accuracy(model, X, y):
    predictions = model(X).argmax(dim=1)
    return (predictions == y).float().mean().item()
```

一行一行看：

- `model(X).argmax(dim=1)`：每条评论，哪个分数大就预测哪一类（上一页学的）
- `predictions == y`：逐条比较，对的是 `True`，错的是 `False`
- `.float()`：`True` 变成 1.0，`False` 变成 0.0
- `.mean()`：1 和 0 的平均，就是「对的占多少」，也就是准确率

### 训练

```python
def train(model, lr, epochs=1000):
    optimizer = torch.optim.SGD(model.parameters(), lr=lr)
    loss_fn = nn.CrossEntropyLoss()

    for epoch in range(epochs + 1):
        optimizer.zero_grad()
        logits = model(X_train)
        loss = loss_fn(logits, y_train_t)
        loss.backward()
        optimizer.step()

        if epoch % 200 == 0:
            print(f"第 {epoch} 轮  Loss = {loss.item():.4f}  "
                  f"训练集准确率 = {accuracy(model, X_train, y_train_t):.4f}  "
                  f"测试集准确率 = {accuracy(model, X_test, y_test_t):.4f}")
```

循环里面，还是那固定的五行：清空梯度、前向传播、算 Loss、反向传播、更新参数。

每一轮，9589 条评论**全部**送进模型算一次 Loss，更新一次参数。这样的一轮，叫一个 **epoch**（轮）。

## 5. 模型一：一层 nn.Linear

```python
torch.manual_seed(0)
model_1 = nn.Linear(3000, 2)
train(model_1, lr=10.0)
```

`nn.Linear(3000, 2)`：每条评论 3000 个数进去，2 个分数（差评、好评）出来，后面接交叉熵。

**这就是逻辑回归。** 一层线性层 + softmax + 交叉熵，和第 37 课 sklearn 的逻辑回归是同一种模型，只是换成用 PyTorch 自己训练。

运行结果（在我的电脑上大约 18 秒）：

```text
第 0 轮  Loss = 0.6888  训练集准确率 = 0.6663  测试集准确率 = 0.6664
第 200 轮  Loss = 0.3003  训练集准确率 = 0.8991  测试集准确率 = 0.8782
第 400 轮  Loss = 0.2458  训练集准确率 = 0.9138  测试集准确率 = 0.8832
第 600 轮  Loss = 0.2299  训练集准确率 = 0.9215  测试集准确率 = 0.8853
第 800 轮  Loss = 0.2188  训练集准确率 = 0.9264  测试集准确率 = 0.8870
第 1000 轮  Loss = 0.2102  训练集准确率 = 0.9287  测试集准确率 = 0.8862
```

### 怎么读这个结果

**第 0 轮，准确率是 0.6664。** 注意打印的位置：准确率是在 `optimizer.step()` **之后**算的，这时参数已经更新了一次。我检查过，这一次更新以后，模型把 2398 条测试评论**全部**猜成了差评。差评占三分之二，所以全猜差评就能对 66.6%。这是第 37 课讲的「基线」。

（同一行的 Loss 是更新**之前**算的。第 15 课和 optimizer 那一页的训练循环也是这样：Loss 是更新前的，参数是更新后的。）

**之后准确率一路上升**，1000 轮后测试集到了 0.8862。

### 学习率为什么是 10 这么大？

TF-IDF 的数都很小，每条评论 3000 个数里只有十几个不是 0，而且都小于 1。算出来的梯度也很小，学习率太小的话，参数每次只挪一点点，要很久才能学好。

作业第 2 题会试 `lr=1.0`：1000 轮后测试集只有 0.8661。学习率要根据数据来试，没有一个固定的好数字。

## 6. 模型二：加一个隐藏层

用 [nn.Module](./lesson45_3_nnModule.md) 那一页写的 `ReviewNet`，就是那个可以设置大小的版本：

```python
class ReviewNet(nn.Module):
    def __init__(self, n_input, n_hidden, n_output):
        super().__init__()
        self.hidden = nn.Linear(n_input, n_hidden)
        self.output = nn.Linear(n_hidden, n_output)

    def forward(self, x):
        h = torch.relu(self.hidden(x))
        return self.output(h)


torch.manual_seed(0)
model_2 = ReviewNet(3000, 64, 2)
train(model_2, lr=0.5)
```

隐藏层 64 个神经元，一共 192194 个参数，是模型一（6002 个）的 32 倍。

运行结果（大约 39 秒）：

```text
第 0 轮  Loss = 0.6938  训练集准确率 = 0.6663  测试集准确率 = 0.6664
第 200 轮  Loss = 0.3222  训练集准确率 = 0.8779  测试集准确率 = 0.8666
第 400 轮  Loss = 0.2850  训练集准确率 = 0.8802  测试集准确率 = 0.8636
第 600 轮  Loss = 0.2537  训练集准确率 = 0.8954  测试集准确率 = 0.8736
第 800 轮  Loss = 0.2353  训练集准确率 = 0.9040  测试集准确率 = 0.8778
第 1000 轮  Loss = 0.2181  训练集准确率 = 0.9107  测试集准确率 = 0.8803
```

学习率用的是 0.5。我试过 1.0 和 2.0：Loss 会突然跳高，准确率忽高忽低，训练不稳。隐藏层让网络变深了，步子要小一点。

## 7. 比一比

| 模型 | 参数个数 | 测试集准确率 |
|---|---:|---:|
| 第 37 课：sklearn 逻辑回归（全部 9704 个词） | | 0.8803 |
| sklearn 逻辑回归（3000 个词） | | 0.8828 |
| 模型一：`nn.Linear(3000, 2)` | 6002 | 0.8862 |
| 模型二：隐藏层 64 | 192194 | 0.8803 |

几个模型差不多，都在 88% 左右。测试集 2398 条，0.5% 的差别大约是十几条评论，说明不了谁更强。

### 为什么加了隐藏层，也没有变好？

这个结果很重要。

在[激活函数](./lesson43_3_激活函数.md)那一页你看到过：隐藏层加上 ReLU，能学会一层学不会的规律，比如挑剔的顾客「辣和甜只要一种」。

可在这里，**网络看到的输入是 TF-IDF**：每个词一个数，规则是人定好的。「手机续航很差」和「手机电池不耐用」意思一样，但在 TF-IDF 里还是毫无关系的几个词，第 37 课算出它们的相似度是 0。后面的网络再深，也只能拿这些词去组合。

**输入的表示方式不变，只加深网络，帮助有限。**

要真正用上神经网络的本事，得让网络**自己学每个字、每个词的向量**，而不是用人定的 TF-IDF。这就是第 46 课的 **Embedding**。

### 还有一个现象

两个模型的训练集准确率（0.93、0.91）都比测试集（0.886、0.880）高。模型在见过的数据上表现更好，这是[第 30 课](../2_传统机器学习/lesson30_模型优化与过拟合.md)学过的**过拟合**的迹象。第 47 课会学神经网络里防止过拟合的办法。

## 8. 预测新评论

训练好了，拿几条新评论试试：

```python
new_reviews = [
    "送餐太慢了，菜都凉了",
    "味道很好，下次还点",
    "包装很精致，但是味道一般",
]
X_new = torch.tensor(vectorizer.transform(new_reviews).toarray(), dtype=torch.float32)

for name, model in (("模型一", model_1), ("模型二", model_2)):
    probs = torch.softmax(model(X_new), dim=1)
    print(name)
    for text, p in zip(new_reviews, probs):
        print(f"  {text}  差评 {p[0].item():.3f}  好评 {p[1].item():.3f}")
```

这里：

- 新评论要用**训练时的同一个 `vectorizer`** 做 `transform`，不能重新 `fit`（第 36 课讲过：训练和预测用同一套规则）
- 想看概率，才用 `torch.softmax`。训练时交给 `nn.CrossEntropyLoss` 的不能先做 softmax，上一页讲过

运行结果：

```text
模型一
  送餐太慢了，菜都凉了  差评 1.000  好评 0.000
  味道很好，下次还点  差评 0.049  好评 0.951
  包装很精致，但是味道一般  差评 0.849  好评 0.151
模型二
  送餐太慢了，菜都凉了  差评 1.000  好评 0.000
  味道很好，下次还点  差评 0.091  好评 0.909
  包装很精致，但是味道一般  差评 0.943  好评 0.057
```

前两条都判对了，而且很有把握。第三条「包装很精致，但是味道一般」，两个模型都判成差评。

## 9. 第 45 课小结

| 学了什么 | 一句话 |
|---|---|
| `nn.Linear` | 现成的线性层，自己准备好权重和偏置 |
| `nn.ReLU`、`nn.Sequential` | 把层按顺序排起来 |
| `nn.Module` | 自己写模型，`__init__` 准备层，`forward` 写计算 |
| softmax 和交叉熵 | softmax 把分数变成概率，交叉熵衡量对错 |
| 第一个分类器 | 在真实数据上训练，一层 `nn.Linear` 就是逻辑回归 |

到这里，你已经能用 PyTorch 从头训练一个文本分类模型了。

但输入还是第 36 课的 TF-IDF。下一课换掉它，让模型自己学字的向量。

## 10. 小测

**1.** 第 0 轮的测试集准确率为什么是 0.6664？

**2.** `nn.Linear(3000, 2)` 加上交叉熵，和哪个模型是同一种？

**3.** `(predictions == y).float().mean()` 为什么就是准确率？

**4.** 预测新评论时，为什么要用 `vectorizer.transform`，而不是 `vectorizer.fit_transform`？

**5.** 模型二的参数是模型一的 32 倍，为什么准确率没有提高？

<details>
<summary>答案</summary>

1. 准确率是在第一次 `step()` 之后算的。只更新了一次的模型，把所有测试评论都猜成了差评，而测试集里差评正好占约三分之二（1598 / 2398）。
2. 逻辑回归。
3. `==` 得到每条对不对（True / False），`.float()` 变成 1 和 0，平均值就是「对的那部分占多少」。
4. 要用训练时学到的同一套词表和 IDF。重新 `fit` 会按新评论重新建词表，和模型对不上。
5. 输入还是人定规则的 TF-IDF，词和词之间的意思关系，TF-IDF 里本来就没有。网络加深了，能组合的东西还是那些词，帮助有限。

</details>

## 11. 今天的作业

在 `nlp/course45/course45_5.ipynb` 里：

1. 跑通第 2～8 节的代码
2. 模型一改用 `lr=1.0`，其他不变，看 1000 轮后的测试集准确率
3. 模型二改成隐藏层 16 个神经元，`lr=1.0`，看 1000 轮后的测试集准确率
4. 自己编 3 条评论，用两个模型预测，看判得对不对

做完把代码、输出和小测答案发给我。

<details>
<summary>参考答案（做完再看）</summary>

**第 1 题**

输出和正文一样。

**第 2 题**

```python
torch.manual_seed(0)
train(nn.Linear(3000, 2), lr=1.0)
```

运行结果：

```text
第 0 轮  Loss = 0.6888  训练集准确率 = 0.6663  测试集准确率 = 0.6664
第 200 轮  Loss = 0.4265  训练集准确率 = 0.8245  测试集准确率 = 0.8140
第 400 轮  Loss = 0.3735  训练集准确率 = 0.8559  测试集准确率 = 0.8420
第 600 轮  Loss = 0.3463  训练集准确率 = 0.8684  测试集准确率 = 0.8540
第 800 轮  Loss = 0.3287  训练集准确率 = 0.8761  测试集准确率 = 0.8616
第 1000 轮  Loss = 0.3158  训练集准确率 = 0.8831  测试集准确率 = 0.8661
```

1000 轮后是 0.8661，比 `lr=10.0` 的 0.8862 低，Loss 还在往下降，说明还没学完，步子太小了。

**第 3 题**

```python
torch.manual_seed(0)
train(ReviewNet(3000, 16, 2), lr=1.0)
```

运行结果：

```text
第 0 轮  Loss = 0.6477  训练集准确率 = 0.6663  测试集准确率 = 0.6664
第 200 轮  Loss = 0.3362  训练集准确率 = 0.8443  测试集准确率 = 0.8328
第 400 轮  Loss = 0.2699  训练集准确率 = 0.8855  测试集准确率 = 0.8653
第 600 轮  Loss = 0.2385  训练集准确率 = 0.8994  测试集准确率 = 0.8749
第 800 轮  Loss = 0.2033  训练集准确率 = 0.9210  测试集准确率 = 0.8807
第 1000 轮  Loss = 0.1931  训练集准确率 = 0.9164  测试集准确率 = 0.8766
```

1000 轮后是 0.8766，也在 88% 左右。隐藏层大小变了，结果差不多，又一次说明：输入是 TF-IDF 时，网络结构不是关键。

**第 4 题**

把第 8 节的 `new_reviews` 换成你自己编的评论即可。每个人编的不一样，没有标准答案。可以特意编一条训练集里少见的说法（比如「等了一个半小时」），看模型会不会判错。

</details>
