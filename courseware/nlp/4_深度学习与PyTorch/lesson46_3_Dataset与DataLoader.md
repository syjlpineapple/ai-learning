---
kind: lesson
outline: [2, 2]
time: 40 分钟
uses: [Dataset, DataLoader, batch_size, shuffle, 随机梯度下降]
---

# 第 46 课（三）：Dataset 与 DataLoader

上一课[《第一个神经网络分类器》](./lesson45_5_第一个神经网络分类器.md)训练 TF-IDF 模型时，每一轮都是把 9589 条训练评论**一次全部**送进模型，算一个 Loss，更新一次参数，一共训练了 1000 轮。

这样做有两个问题：

- **慢**：参数要看完全部 9589 条才更新一次，1000 轮才更新 1000 次
- **占内存**：数据和模型再大一点，一次放不下

更常用的做法是：**每次只拿一小批，比如 64 条，算 Loss、更新一次参数；再拿下一批……**

这一页学 PyTorch 里专门做这件事的两个工具：**Dataset** 和 **DataLoader**。

## 1. 一小批叫一个 batch

把 9589 条评论分成每批 64 条：

$$
9589\div64\approx149.8
$$

不是整数，说明分不完整。一步一步算：

- 能装满的批数：149 批
- 装满的这些一共：$149\times64=9536$ 条
- 还剩：$9589-9536=53$ 条，不够 64 条，也单独算一批

所以前 149 批各 64 条，最后一批 53 条，一共 $149+1=150$ 批。

| 做法 | 一轮更新几次参数 |
|---|---:|
| 一次送全部 | 1 次 |
| 每批 64 条 | 150 次 |

**每一批，叫一个 batch。** 一批有几条，叫 **batch size**。

每批只看 64 条，算出的梯度不如看全部那么准，但胜在更新得勤快。实际训练中，这样通常学得更快。

## 2. Dataset：告诉 PyTorch 数据长什么样

先用 4 条评论来试：「很好吃」「太慢了」「好吃但是太慢」「很慢」。新建 `nlp/course46/course46_3.ipynb`：

```python
import torch
from torch.utils.data import DataLoader, Dataset

# 4 条评论的编号，每条截断/补齐成 4 个数，0 是补的 [PAD]
input_ids = torch.tensor([
    [3, 4, 5, 0],    # 很好吃
    [6, 2, 7, 0],    # 太慢了
    [4, 5, 8, 9],    # 好吃但是太慢（截断）
    [3, 2, 0, 0],    # 很慢
])
labels = torch.tensor([1, 0, 0, 0])   # 每条的标签，顺序和上面一一对应
```

`input_ids` 就是上一页[《文本变张量》](./lesson46_2_文本变张量.md)用 `encode(text, 4)` 做出来的那个矩阵：每个字换成词表里的编号（很 3、好 4、吃 5、太 6、慢 2、了 7、但 8、是 9），太长的截掉，太短的补 0。这里已经写全了，不用回去看。

`labels` 是每条的类别：1 是好评，0 是差评。

写一个类，继承 `Dataset`：

```python
class ReviewDataset(Dataset):
    def __init__(self, input_ids, labels):
        self.input_ids = input_ids   # 存起来：全部评论的编号
        self.labels = labels         # 存起来：全部标签

    def __len__(self):
        return len(self.labels)      # 一共几条

    def __getitem__(self, i):
        return self.input_ids[i], self.labels[i]   # 第 i 条：(编号那一行, 标签)
```

一个 Dataset 只需要回答两个问题：

| 方法 | 回答什么 | 这里怎么写 |
|---|---|---|
| `__len__` | 一共有几条数据？ | 标签有几个，就有几条 |
| `__getitem__` | 第 `i` 条是什么？ | 返回第 `i` 条的编号和标签 |

`__init__` 和[《nn.Module》](./lesson45_3_nnModule.md)那一页写网络时的 `__init__` 一样，是准备工作：那里是把层建好存起来，这里是把数据存起来。

试一下：

```python
data = ReviewDataset(input_ids, labels)
print("len:", len(data))
print("data[0]:", data[0])
print("data[2]:", data[2])
```

运行结果：

```text
len: 4
data[0]: (tensor([3, 4, 5, 0]), tensor(1))
data[2]: (tensor([4, 5, 8, 9]), tensor(0))
```

`len(data)` 调用的就是 `__len__`，`data[0]` 调用的就是 `__getitem__(0)`。

名字前后有两个下划线的方法，是 Python 的特殊方法：写了 `__len__`，就能用 `len()`；写了 `__getitem__`，就能用 `[ ]` 取值。

## 3. DataLoader：一批一批地取

有了 Dataset，交给 `DataLoader`，它就会帮你分批：

```python
torch.manual_seed(0)   # 固定随机数，打乱的顺序就和下面的运行结果一样
loader = DataLoader(data, batch_size=2, shuffle=True)   # 每批 2 条，每轮先打乱

for epoch in range(2):                          # 跑 2 轮，看看每轮的顺序
    print(f"第 {epoch + 1} 轮")
    for batch_ids, batch_labels in loader:      # 每次拿出一批
        print("  batch_ids:", batch_ids.tolist(), " labels:", batch_labels.tolist())
```

这里：

- `torch.manual_seed(0)`：打乱是随机的，固定了随机数，你运行出来的顺序才会和这里一样。作业第 2 题会把它删掉试试
- `batch_size=2`：每批 2 条
- `shuffle=True`：每一轮开始前，先把数据**打乱**
- `for batch_ids, batch_labels in loader`：每循环一次，拿到一批。DataLoader 用 `data[i]` 取出 2 条 `(编号, 标签)`，把 2 行编号叠成一个 `(2, 4)` 的矩阵，2 个标签叠成一个 `(2,)` 的 Tensor
- `.tolist()` 是把 Tensor 变成普通列表，打印起来短一点

运行结果：

```text
第 1 轮
  batch_ids: [[4, 5, 8, 9], [6, 2, 7, 0]]  labels: [0, 0]
  batch_ids: [[3, 2, 0, 0], [3, 4, 5, 0]]  labels: [0, 1]
第 2 轮
  batch_ids: [[3, 4, 5, 0], [6, 2, 7, 0]]  labels: [1, 0]
  batch_ids: [[3, 2, 0, 0], [4, 5, 8, 9]]  labels: [0, 0]
```

可以看到：

- 每一轮，4 条评论都被取了一遍，分成 2 批
- **两轮的顺序不一样**：每一轮都重新打乱了
- 编号和标签始终是配对的：`[3, 4, 5, 0]`（很好吃）的标签总是 1

### 为什么要打乱？

第 37 课看过：这个数据文件是按标签排好的，前 4000 条全是好评，后面全是差评。

如果不打乱，模型前面几十批看到的全是好评，就会一路往「全猜好评」的方向调；后面又全是差评，再一路调回去。打乱以后，每一批里好评差评都有，模型每次都能看到两种。

每一轮的顺序也不一样，模型就不会记住「第几批是什么」。

### 不打乱是什么样？

测试的时候不需要打乱，只是分批算：

```python
for batch_ids, batch_labels in DataLoader(data, batch_size=3):
    print(batch_ids.shape, batch_labels.tolist())
```

运行结果：

```text
torch.Size([3, 4]) [1, 0, 0]
torch.Size([1, 4]) [0]
```

4 条，每批 3 条，最后一批只剩 1 条。`shuffle` 不写，默认是不打乱，按原来的顺序取。

## 4. 换成真实数据有几批？

9589 条训练评论，每批 64 条：

```python
# 假数据：9589 条评论，每条 50 个编号；9589 个标签。全是 0
big = ReviewDataset(torch.zeros(9589, 50, dtype=torch.long), torch.zeros(9589, dtype=torch.long))
loader = DataLoader(big, batch_size=64, shuffle=True)
print("len(loader):", len(loader))         # 一轮有几批
sizes = [len(y) for _, y in loader]        # 把每一批都取一遍，记下这批有几条
print("第一批:", sizes[0], "最后一批:", sizes[-1])
```

这里用全是 0 的假数据，只是为了数一数有几批。`torch.zeros(9589, 50, dtype=torch.long)` 是 9589 行、50 列、全是整数 0 的 Tensor。50 列，是因为《文本变张量》那一页定了：真实评论截断/补齐到 50 个字。

- `len(loader)`：DataLoader 的长度，就是一轮有几批
- `[len(y) for _, y in loader]`：每一批拿出来是 `(编号, 标签)`，编号用不到，写成 `_`；`len(y)` 是这一批的标签有几个，也就是这批有几条

运行结果：

```text
len(loader): 150
第一批: 64 最后一批: 53
```

和第 1 节算的一样：150 批，最后一批 53 条。

## 5. 训练循环要怎么改？

原来的训练循环，一轮只更新一次。下面是《第一个神经网络分类器》那一页 `train` 函数里的循环（摘出来给你对照，不能单独运行；`X_train` 是全部 9589 条评论的 TF-IDF，`y_train_t` 是全部标签）：

```python
for epoch in range(epochs + 1):
    optimizer.zero_grad()
    logits = model(X_train)              # 9589 条一起算
    loss = loss_fn(logits, y_train_t)    # 算一个 Loss
    loss.backward()
    optimizer.step()                     # 一轮只更新一次
```

现在一轮里面，**每一批都更新一次**，所以多了一层循环。下面只是结构，`model`、`loss_fn`、`optimizer`、`train_loader` 到第 46 课（五）才定义，也不能单独运行：

```python
for epoch in range(轮数):
    for input_ids, labels in train_loader:     # 每次拿一批
        optimizer.zero_grad()                  # 1. 清空梯度
        logits = model(input_ids)              # 2. 前向传播（只算这一批）
        loss = loss_fn(logits, labels)         # 3. 算这一批的 Loss
        loss.backward()                        # 4. 反向传播
        optimizer.step()                       # 5. 更新参数
```

里面还是那固定的五行，只是每次送进去的是一批，而不是全部数据。

第 46 课（五）就会用这个循环。

### SGD 里的「随机」

[《optimizer 与训练循环》](./lesson44_4_optimizer与训练循环.md)那一页用过 `torch.optim.SGD`，当时说：SGD 是「随机梯度下降」的英文缩写，它做的就是梯度下降（参数减去学习率乘梯度），「随机」的意思到这一课再讲。

现在可以讲了：**每次只用随机抽出的一小批数据来算梯度**，所以叫「随机」梯度下降。上一课一次用全部数据，其实是普通的梯度下降；用了打乱的 DataLoader，才真正是 SGD。

## 6. 小测

**1.** Dataset 里的 `__len__` 和 `__getitem__` 分别回答什么问题？

**2.** 9589 条数据，`batch_size=32`，一轮有几批？`batch_size=256` 呢？

**3.** 10 条数据，`batch_size=4`，不打乱，每一批分别是哪几条？

**4.** 为什么训练时要 `shuffle=True`？

**5.** 用了 DataLoader 以后，一轮里参数会更新几次？

<details>
<summary>答案</summary>

1. `__len__`：一共有几条数据；`__getitem__`：第 `i` 条是什么。
2. $9589\div32\approx299.7$，所以是 300 批；$9589\div256\approx37.5$，所以是 38 批。最后不满一批的也算一批。
3. 第 0～3 条、第 4～7 条、第 8～9 条，一共 3 批，最后一批只有 2 条。
4. 数据可能是按某种顺序排好的（比如按标签）。打乱以后每批里各种数据都有，模型不会被一段连续的同类数据带偏；每轮顺序不同，也不会记住顺序。
5. 有几批就更新几次。

</details>

## 7. 今天的作业

在 `nlp/course46/course46_3.ipynb` 里：

1. 跑通第 2、3 节的代码
2. 把第 3 节的 `torch.manual_seed(0)` 删掉，多运行几次，看每次的顺序是不是都不一样
3. 用第 4 节的假数据，验证小测第 2 题
4. 用 10 条数据验证小测第 3 题：`input_ids` 用 `torch.arange(10).unsqueeze(1)`，`labels` 用 `torch.arange(10)`，打印每一批的标签

`torch.arange(10)` 是 `[0, 1, 2, ..., 9]`，`.unsqueeze(1)` 把它变成 10 行 1 列，当成 10 条「只有一个字」的评论。这里只是为了看清每一批是哪几条。

做完把代码、输出和小测答案发给我。

<details>
<summary>参考答案（做完再看）</summary>

**第 1 题**

输出和正文一样。

**第 2 题**

没有固定随机数，每次运行的顺序都可能不一样，没有标准答案。

**第 3 题**

```python
print(len(DataLoader(big, batch_size=32)), len(DataLoader(big, batch_size=256)))
```

运行结果：

```text
300 38
```

**第 4 题**

```python
ten = ReviewDataset(torch.arange(10).unsqueeze(1), torch.arange(10))
print([y.tolist() for _, y in DataLoader(ten, batch_size=4)])
```

运行结果：

```text
[[0, 1, 2, 3], [4, 5, 6, 7], [8, 9]]
```

</details>
