---
kind: lesson
outline: [2, 2]
time: 60 分钟
uses: [dropout, nn.Dropout, 早停, patience, "state_dict()", torch.save 与 torch.load]
---

# 第 47 课（二）：防止过拟合

上一页的 Loss 曲线显示：模型第 7 轮以后就开始背训练集的答案，验证 Loss 一路上升。训练到第 60 轮，测试集准确率只有 0.8411。

这一页学两个办法：

1. **dropout**：训练时故意「捣乱」，让模型没法死记硬背
2. **早停**：验证集一直不见好，就停下来，并且留下最好的那一版

这一页的代码接着上一页写，数据、词表、`evaluate` 函数都不变，可以在 `nlp/course47/course47_1.ipynb` 里接着写，也可以新建 `course47_2.ipynb`，把上一页「三份数据」「评估要换个写法」那两节的代码（划分数据、建词表、Dataset、`evaluate`）复制过来。

这一页训练次数多，建议分两次学：第 1～3 节一次，第 4～7 节一次。

## 1. dropout 是什么？

**dropout：训练时，每一次都随机把一部分神经元的输出变成 0。**

比如隐藏层有 64 个神经元，dropout 的比例设成 0.5，那么每一批数据进来，都随机挑大约一半的神经元，这一次不让它们起作用。下一批，再重新随机挑。

为什么这样能防止过拟合？

过拟合，是模型在背答案：它可能靠少数几个神经元，记住了「某几条评论是好评」。dropout 让每个神经元都**随时可能被关掉**，模型就不能依赖任何一个神经元，只能让很多神经元一起学到更普遍的规律，比如「慢」「凉」是差评。

打个比方：一个小组做作业，如果每次随机缺席一半人，谁也不能只靠某一个学霸，每个人都得真的会。

### 用 nn.Dropout 试一下

```python
torch.manual_seed(0)
dropout = nn.Dropout(0.5)
x = torch.ones(10)

dropout.train()
print("训练时:", dropout(x))
print("训练时:", dropout(x))
dropout.eval()
print("评估时:", dropout(x))
```

运行结果：

```text
训练时: tensor([0., 0., 2., 0., 0., 0., 2., 2., 0., 2.])
训练时: tensor([2., 2., 2., 0., 2., 2., 2., 2., 0., 0.])
评估时: tensor([1., 1., 1., 1., 1., 1., 1., 1., 1., 1.])
```

`x` 是 10 个 1。看三件事：

- **训练时，一部分变成了 0**，而且两次变成 0 的位置不一样，每次都重新随机挑
- **没变成 0 的，变成了 2**。因为一半被关掉了，剩下的要放大一倍，这样平均下来，总量和原来差不多。比例是 0.5，就放大 $1\div(1-0.5)=2$ 倍
- **评估时，什么都不做**，原样输出

最后一条很重要：dropout 只在训练时捣乱。评估和预测时，要让所有神经元都参与，给出最稳定的结果。

这就是上一页说的：**有些层，训练模式和评估模式做的事不一样。** 所以训练前要 `model.train()`，评估前要 `model.eval()`。

## 2. 把 dropout 加进模型

放在隐藏层和输出层之间：

```python
class ReviewNet(nn.Module):
    def __init__(self, vocab_size, embed_dim, n_hidden, dropout=0.0):
        super().__init__()
        self.embedding = nn.Embedding(vocab_size, embed_dim, padding_idx=0)
        self.hidden = nn.Linear(embed_dim, n_hidden)
        self.dropout = nn.Dropout(dropout)
        self.output = nn.Linear(n_hidden, 2)

    def forward(self, input_ids):
        vectors = self.embedding(input_ids)
        mask = (input_ids != 0).float().unsqueeze(-1)
        sentence = (vectors * mask).sum(dim=1) / mask.sum(dim=1)
        h = torch.relu(self.hidden(sentence))
        h = self.dropout(h)
        return self.output(h)


print(ReviewNet(len(vocab), 64, 64, dropout=0.5))
```

和上一页的模型比，只多了两行：`__init__` 里建一个 `nn.Dropout`，`forward` 里在隐藏层后面用它。

`dropout=0.0` 是默认值：不写就是 0，等于没有 dropout，和上一页的模型一样。

运行结果：

```text
ReviewNet(
  (embedding): Embedding(1817, 64, padding_idx=0)
  (hidden): Linear(in_features=64, out_features=64, bias=True)
  (dropout): Dropout(p=0.5, inplace=False)
  (output): Linear(in_features=64, out_features=2, bias=True)
)
```

dropout 没有要学的参数，所以加了它，参数个数不变，还是 120578 个。

## 3. 加了 dropout，再训练 60 轮

把训练写成一个函数，后面还要用：

```python
def train_one_epoch(model, loader, optimizer):
    model.train()
    for input_ids, labels in loader:
        optimizer.zero_grad()
        loss = loss_fn(model(input_ids), labels)
        loss.backward()
        optimizer.step()
```

这就是上一页训练循环的里面那一层：训练一轮。

```python
torch.manual_seed(0)
model = ReviewNet(len(vocab), 64, 64, dropout=0.5)
train_loader = DataLoader(train_data, batch_size=64, shuffle=True)
optimizer = torch.optim.SGD(model.parameters(), lr=1.0)

train_losses, val_losses = [], []
for epoch in range(1, 61):
    train_one_epoch(model, train_loader, optimizer)
    train_loss, train_acc = evaluate(model, train_data)
    val_loss, val_acc = evaluate(model, val_data)
    train_losses.append(train_loss)
    val_losses.append(val_loss)
    if epoch % 10 == 0:
        print(f"第 {epoch} 轮  训练 Loss = {train_loss:.4f}  验证 Loss = {val_loss:.4f}  "
              f"训练准确率 = {train_acc:.4f}  验证准确率 = {val_acc:.4f}")

best = val_losses.index(min(val_losses)) + 1
print("验证 Loss 最小的一轮:", best, round(min(val_losses), 4))
```

运行结果：

```text
第 10 轮  训练 Loss = 0.2722  验证 Loss = 0.3570  训练准确率 = 0.8984  验证准确率 = 0.8597
第 20 轮  训练 Loss = 0.2132  验证 Loss = 0.3697  训练准确率 = 0.9155  验证准确率 = 0.8717
第 30 轮  训练 Loss = 0.1721  验证 Loss = 0.3926  训练准确率 = 0.9369  验证准确率 = 0.8759
第 40 轮  训练 Loss = 0.1461  验证 Loss = 0.4172  训练准确率 = 0.9471  验证准确率 = 0.8759
第 50 轮  训练 Loss = 0.1203  验证 Loss = 0.4665  训练准确率 = 0.9613  验证准确率 = 0.8712
第 60 轮  训练 Loss = 0.0981  验证 Loss = 0.5440  训练准确率 = 0.9644  验证准确率 = 0.8681
验证 Loss 最小的一轮: 17 0.3526
```

画成曲线（纵轴刻度和上一页的图一样，方便对比）：

![加了 dropout 以后：训练 Loss 降得慢了，验证 Loss 在第 17 轮左右最低，之后上升得也慢得多](./img/lesson47_2_dropout_loss.png)

和上一页不加 dropout 的比一比：

| | 不加 dropout | dropout 0.5 |
|---|---:|---:|
| 验证 Loss 最低的一轮 | 第 7 轮 | 第 17 轮 |
| 验证 Loss 最低是多少 | 0.3745 | 0.3526 |
| 第 60 轮的验证 Loss | 1.1502 | 0.5440 |
| 第 60 轮的训练准确率 | 0.9997 | 0.9644 |

可以看到：

- **训练集上没那么完美了**：60 轮后训练准确率是 0.96，不再是 0.9997。模型背不了答案了
- **验证 Loss 最低点更低，出现得更晚**：模型能有效学习的时间更长了
- **过拟合来得慢多了**：第 60 轮验证 Loss 是 0.544，不加 dropout 时是 1.15

但验证 Loss 最后还是上升了。dropout 让过拟合**来得更慢**，并没有让它消失。所以还需要第二个办法。

## 4. 早停：一直不见好，就停下来

上一页作业看到，验证 Loss 不是平滑地变化的，有起有伏。所以不能「这一轮比上一轮差就停」，要给它几次机会。

**早停**（early stopping）的规则：

1. 每一轮训练完，看验证 Loss
2. 如果比之前最好的还低，记下来，并**保存这一版模型**
3. 如果没有变好，记一次「没变好」
4. **连续好几轮都没变好，就停止训练**

「连续几轮」这个数，叫 **patience**（耐心）。比如 patience 是 5，就是连续 5 轮没变好才停。

### 怎么保存模型？

模型学到的东西，全在参数里。`model.state_dict()` 把所有参数，连名字一起，装进一个字典：

```python
for name, t in model.state_dict().items():
    print(name, tuple(t.shape))
```

运行结果：

```text
embedding.weight (1817, 64)
hidden.weight (64, 64)
hidden.bias (64,)
output.weight (2, 64)
output.bias (2,)
```

和 `nn.Module` 那一页的 `named_parameters()` 很像，名字是「层的名字.参数的名字」。

保存和读回来：

```python
torch.save(model.state_dict(), "best_model.pt")          # 保存到文件

new_model = ReviewNet(len(vocab), 64, 64, dropout=0.5)   # 先建一个一样的模型
new_model.load_state_dict(torch.load("best_model.pt"))   # 再把参数读进去
```

这里：

- `torch.save(..., "best_model.pt")`：存成一个文件。`.pt` 是 PyTorch 文件常用的扩展名。我实测这个模型的文件大约 474 KB
- 读的时候，要**先建一个结构一样的模型**，再用 `load_state_dict` 把参数填进去。文件里只有参数，没有模型的结构

这和第 36 课用 `joblib` 保存 sklearn 的模型是一个道理：训练一次，存下来，以后直接用。

## 5. 把早停写进训练

```python
def train_with_early_stopping(dropout_p, patience=5, max_epochs=100):
    torch.manual_seed(0)
    model = ReviewNet(len(vocab), 64, 64, dropout=dropout_p)
    train_loader = DataLoader(train_data, batch_size=64, shuffle=True)
    optimizer = torch.optim.SGD(model.parameters(), lr=1.0)

    best_val_loss = float("inf")
    bad_epochs = 0

    for epoch in range(1, max_epochs + 1):
        train_one_epoch(model, train_loader, optimizer)
        val_loss, val_acc = evaluate(model, val_data)

        if val_loss < best_val_loss:
            best_val_loss = val_loss
            bad_epochs = 0
            torch.save(model.state_dict(), "best_model.pt")
            print(f"第 {epoch} 轮  验证 Loss = {val_loss:.4f}  验证准确率 = {val_acc:.4f}  ← 最好，已保存")
        else:
            bad_epochs += 1
            print(f"第 {epoch} 轮  验证 Loss = {val_loss:.4f}  验证准确率 = {val_acc:.4f}  （连续 {bad_epochs} 轮没变好）")
            if bad_epochs == patience:
                print(f"连续 {patience} 轮没变好，停止训练")
                break

    return model
```

一行一行看：

| 代码 | 作用 |
|---|---|
| `best_val_loss = float("inf")` | 到目前为止最好的验证 Loss。`float("inf")` 是无穷大，第一轮的 Loss 一定比它小 |
| `bad_epochs = 0` | 连续几轮没变好 |
| `if val_loss < best_val_loss:` | 这一轮变好了：记下新的最好值，计数清零，保存模型 |
| `else:` | 没变好：计数加 1 |
| `if bad_epochs == patience: break` | 连续 `patience` 轮没变好，跳出循环，停止训练 |
| `max_epochs=100` | 最多训练 100 轮，免得一直不停 |

运行：

```python
model = train_with_early_stopping(dropout_p=0.5)
```

运行结果：

```text
第 1 轮  验证 Loss = 0.4434  验证准确率 = 0.8076  ← 最好，已保存
第 2 轮  验证 Loss = 0.4193  验证准确率 = 0.8243  ← 最好，已保存
第 3 轮  验证 Loss = 0.3971  验证准确率 = 0.8326  ← 最好，已保存
第 4 轮  验证 Loss = 0.3840  验证准确率 = 0.8394  ← 最好，已保存
第 5 轮  验证 Loss = 0.3759  验证准确率 = 0.8436  ← 最好，已保存
第 6 轮  验证 Loss = 0.3716  验证准确率 = 0.8452  ← 最好，已保存
第 7 轮  验证 Loss = 0.3693  验证准确率 = 0.8498  ← 最好，已保存
第 8 轮  验证 Loss = 0.3619  验证准确率 = 0.8618  ← 最好，已保存
第 9 轮  验证 Loss = 0.3651  验证准确率 = 0.8592  （连续 1 轮没变好）
第 10 轮  验证 Loss = 0.3570  验证准确率 = 0.8597  ← 最好，已保存
第 11 轮  验证 Loss = 0.3552  验证准确率 = 0.8639  ← 最好，已保存
第 12 轮  验证 Loss = 0.3585  验证准确率 = 0.8634  （连续 1 轮没变好）
第 13 轮  验证 Loss = 0.3596  验证准确率 = 0.8613  （连续 2 轮没变好）
第 14 轮  验证 Loss = 0.3637  验证准确率 = 0.8738  （连续 3 轮没变好）
第 15 轮  验证 Loss = 0.3734  验证准确率 = 0.8676  （连续 4 轮没变好）
第 16 轮  验证 Loss = 0.3673  验证准确率 = 0.8650  （连续 5 轮没变好）
连续 5 轮没变好，停止训练
```

第 9 轮没变好，计数到 1；第 10 轮又变好了，计数清零。第 11 轮是最好的，之后连续 5 轮都没超过它，第 16 轮停了下来。

保存的是**第 11 轮**的模型，不是第 16 轮的。

## 6. 读回最好的模型，在测试集上考一次

```python
best_model = ReviewNet(len(vocab), 64, 64, dropout=0.5)
best_model.load_state_dict(torch.load("best_model.pt"))
test_loss, test_acc = evaluate(best_model, test_data)
print("最好的模型:", "测试集准确率 =", round(test_acc, 4))
```

运行结果：

```text
最好的模型: 测试集准确率 = 0.854
```

### 几种做法比一比

同一个大模型，几种训练方法，最后都在测试集上考一次。表里每一行我都实际跑过：

| 做法 | 用的是第几轮的模型 | 测试集准确率 |
|---|---:|---:|
| 不加 dropout，训练 60 轮 | 60 | 0.8411 |
| 不加 dropout，早停 | 7 | 0.8482 |
| dropout 0.5，早停（patience 5） | 11 | 0.8540 |

两个办法都有用，一起用最好：从 0.8411 提高到 0.8540。

> 注意：这些差别不大。测试集 2398 条，1% 大约是 24 条评论，再换一个随机种子，数字会有一些波动。我还试过停下来时第 16 轮的模型，测试集是 0.8624，反而比保存的第 11 轮高一点。验证 Loss 最低，不保证测试集一定最好，它只是训练时我们**能用的**最好依据（测试集不能看）。

### 可是，还不如更小的模型

[Embedding 分类模型](./lesson46_5_Embedding分类模型.md)那一页的模型更简单：每个字 32 个数，没有隐藏层。它的测试集准确率是 0.8786，比这一页的大模型怎么调都好。

这说明：**防止过拟合，第一步是不要用太大的模型。** dropout 和早停是在模型已经偏大时的补救。[第 32 课](../2_传统机器学习/lesson32_模型复杂度.md)讲模型复杂度时也是同一个道理：模型太复杂，就容易背答案。

## 7. 第 47 课小结

| 学了什么 | 一句话 |
|---|---|
| 验证集 | 从训练集里分出来，训练过程中用它检查效果、做决定；测试集只在最后用一次 |
| `model.train()` / `model.eval()` | 训练前、评估前切换模式；dropout 这类层两种模式做的事不一样 |
| `torch.no_grad()` | 评估时不记录计算过程，省时间和内存 |
| Loss 曲线 | 训练 Loss 一直降，验证 Loss 先降后升，两条线分开，就是过拟合 |
| dropout | 训练时随机关掉一部分神经元，让模型背不了答案；评估时不起作用 |
| 早停 | 验证 Loss 连续几轮不变好就停，留下最好的那一版 |
| 保存模型 | `torch.save(model.state_dict(), ...)` 存参数，`load_state_dict` 读回来 |

## 8. 小测

**1.** dropout 的比例是 0.2，训练时，一个值为 1 的输出，有可能变成什么？评估时呢？

**2.** 为什么 dropout 能减轻过拟合？

**3.** 早停时 patience 设成 5，是什么意思？为什么不设成 1？

**4.** 读回保存的模型时，为什么要先 `ReviewNet(...)` 建一个模型？

**5.** 早停保存的，是停下来那一轮的模型，还是验证 Loss 最低那一轮的？

<details>
<summary>答案</summary>

1. 训练时：要么被关掉变成 0，要么被放大成 $1\div(1-0.2)=1.25$。评估时：原样输出 1。
2. 每个神经元都随时可能被关掉，模型不能依赖少数几个神经元去记住个别评论，只能学更普遍的规律。
3. 连续 5 轮验证 Loss 都没有超过之前最好的值，才停止。验证 Loss 有起有伏，偶尔一轮变差很正常，设成 1 可能在还能变好的时候就停了。
4. 保存的文件里只有参数，没有模型的结构。要先建一个结构一样的模型，再把参数填进去。
5. 验证 Loss 最低那一轮的。每次变好时才保存，之后没变好的几轮不会覆盖它。

</details>

## 9. 今天的作业

1. 跑通第 1～6 节的代码
2. 把 patience 改成 10，`dropout_p` 还是 0.5，重新训练，看停在第几轮、用的是第几轮的模型、测试集准确率是多少
3. 把 `dropout_p` 改成 0.3，patience 还是 5，再训练一次

每次训练完都要读回 `best_model.pt`，再在测试集上考。

做完把代码、输出和小测答案发给我。

<details>
<summary>参考答案（做完再看）</summary>

**第 1 题**

输出和正文一样。

**第 2、3 题**

`train_with_early_stopping` 已经能传入 `dropout_p` 和 `patience`，直接调用就行：

```python
for p, pat in ((0.5, 10), (0.3, 5)):
    print(f"===== dropout={p} patience={pat} =====")
    train_with_early_stopping(dropout_p=p, patience=pat)
    best_model = ReviewNet(len(vocab), 64, 64, dropout=p)
    best_model.load_state_dict(torch.load("best_model.pt"))
    print("最好的模型: 测试集准确率 =", round(evaluate(best_model, test_data)[1], 4))
```

`evaluate` 返回 `(loss, acc)` 两个数，`[1]` 取第二个，也就是准确率。

运行结果（中间每一轮的输出省略）：

```text
===== dropout=0.5 patience=10 =====
……
第 11 轮  验证 Loss = 0.3552  验证准确率 = 0.8639  ← 最好，已保存
……
第 16 轮  验证 Loss = 0.3673  验证准确率 = 0.8650  （连续 5 轮没变好）
第 17 轮  验证 Loss = 0.3526  验证准确率 = 0.8749  ← 最好，已保存
……
第 27 轮  验证 Loss = 0.3830  验证准确率 = 0.8738  （连续 10 轮没变好）
连续 10 轮没变好，停止训练
最好的模型: 测试集准确率 = 0.8603
===== dropout=0.3 patience=5 =====
……
第 11 轮  验证 Loss = 0.3589  验证准确率 = 0.8603  ← 最好，已保存
……
第 16 轮  验证 Loss = 0.4107  验证准确率 = 0.8577  （连续 5 轮没变好）
连续 5 轮没变好，停止训练
最好的模型: 测试集准确率 = 0.8557
```

patience 改成 10：第 16 轮不会停了，第 17 轮又找到了一个更低的验证 Loss（0.3526），最后用的是第 17 轮的模型，测试集 0.8603，比 patience 5 的 0.8540 好一点。这就是 patience 太小的风险：可能在还能变好的时候停了。代价是多训练了 11 轮。

dropout 改成 0.3：最好的还是第 11 轮，测试集 0.8557，和 0.5 差不多。

</details>
