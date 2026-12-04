---
kind: lesson
outline: [2, 2]
time: 40 分钟
uses: [Jupyter Notebook, 单元格, 内核, matplotlib]
---

# 第 42 课（二）：Jupyter

这一页装一个工具：**Jupyter Notebook**。这个阶段的作业，都在它里面做。

## 1. Jupyter 是什么？

Jupyter Notebook 是一种写代码的文件，扩展名是 `.ipynb`。

它和 `.py` 文件最大的区别是：

**代码分成一格一格，每一格可以单独运行，结果就显示在这一格下面。**

`.py` 文件：

```text
写好整个文件 → 运行 → 从头跑到尾 → 看输出
```

Jupyter：

```text
第 1 格：准备数据      → 运行 → 下面显示结果
第 2 格：算一步        → 运行 → 下面显示结果
第 3 格：改一下再算    → 只运行这一格
```

这里的「格」，叫**单元格**（cell）。

## 2. 为什么深度学习常用它？

学神经网络时，经常要做这几件事：

- 算一步，看一眼张量的形状对不对
- 改一个数，只重新算这一步，不想从头再跑
- 把 Loss 的变化画成一条曲线

用 `.py` 文件做这些很麻烦，Jupyter 正好合适。

后面微调大一点的模型时（第 58 课），可能要借云端的 GPU。Google Colab、Kaggle 这些平台，用的也都是 Jupyter Notebook。

> 注意：不需要装 Anaconda（conda）。很多老教程会先装它，但 PyTorch 官方从 2.6 版起已经不再往 conda 发布安装包了，官网现在只推荐用 pip 安装。你项目里的 `.venv` 已经装好了 PyTorch。

## 3. 安装

打开 PyCharm 的 Terminal（确认前面显示的是项目的 `.venv`），运行：

```bash
python -m pip install jupyter matplotlib
```

这里装了两个包：

- `jupyter`：Jupyter Notebook 本身
- `matplotlib`：画图用，后面画 Loss 曲线要用

装完检查一下：

```bash
python -m pip show jupyter matplotlib
```

能看到两个包的版本号，就装好了。

## 4. 新建第一个 Notebook

在 PyCharm 里：

1. 右键 `nlp/course42` 文件夹 → New → Jupyter Notebook
2. 文件名写 `jupyter_demo`，PyCharm 会自动加上 `.ipynb`
3. 打开以后，你会看到一个空的单元格

PyCharm 的免费版已经支持 Jupyter，不用换别的软件。

### 运行一格

在第一格里写：

```python
a = 3
```

按 **Shift + Enter**：运行这一格，并跳到下一格。也可以点单元格左边的运行按钮。

第一次运行时，PyCharm 会启动一个**内核**（kernel）。内核就是在后台一直开着的 Python，所有单元格都在它里面运行。

## 5. 变量会一直保留

在第二格里写：

```python
a + 1
```

运行，下面显示：

```text
4
```

你会发现两件事：

- 第二格能用第一格的 `a`。因为它们在**同一个内核**里运行，变量一直保留
- 没写 `print`，结果也显示出来了

### 最后一行会自动显示

一格里有好几行时，**只有最后一行的结果会自动显示**：

```python
b = 5
b * 2
b * 3
```

运行结果：

```text
15
```

只显示了 `b * 3`。想看中间的结果，还是要写 `print`。

## 6. 运行顺序很重要

单元格左边有一个编号，比如 `[1]`、`[2]`，表示这是第几次运行的。

**结果取决于运行的先后顺序，不是从上到下的位置。**

例如，再加一格：

```python
a = 10
```

运行它，然后**回到第二格**，再运行一次 `a + 1`，结果变成：

```text
11
```

第二格的代码一个字没改，结果却变了。因为这时内核里的 `a` 已经是 10 了。

这是用 Jupyter 最容易犯的错：来回点着运行，最后自己也不知道变量现在是多少。

解决办法：

**觉得结果不对劲时，重启内核，从上到下全部重新运行一遍。**

PyCharm 的 Notebook 工具栏上有重启内核（Restart Kernel）的按钮，重启后内核里的变量全部清空。

## 7. 画一条 Loss 曲线

还记得[第 15 课《让模型连续训练 10 次》](../1_数学与文本向量化/lesson15_连续训练10次.md)的训练吗？那一课让模型学「输入 `x = 2` 时，答案是 `y = 6`」：`w` 从 1 开始，每轮算一次损失 $(w\times2-6)^2$，再更新 `w`。比如第 1 轮 $w=1$，损失是 $(1\times2-6)^2=16$。

前 5 轮的损失是：

| 轮次 | 损失 |
|---:|---:|
| 1 | 16.0 |
| 2 | 0.64 |
| 3 | 0.0256 |
| 4 | 0.001024 |
| 5 | 0.00004096 |

新建一格，把它画出来：

```python
import matplotlib.pyplot as plt

losses = [16.0, 0.64, 0.0256, 0.001024, 0.00004096]

plt.plot([1, 2, 3, 4, 5], losses, marker="o")
plt.xlabel("step")
plt.ylabel("loss")
plt.show()
```

运行后，单元格下面会出现一张图：一条从 16 很快掉到接近 0 的曲线。

这里：

- `import matplotlib.pyplot as plt`：`pyplot` 是 matplotlib 里负责画图的那部分，大家习惯把它简写成 `plt`
- `losses`：上面表格的第二列，5 轮的损失
- `plt.plot(横坐标, 纵坐标)`：画折线。这里横坐标是轮次 `[1, 2, 3, 4, 5]`，纵坐标是 `losses`，两个列表一一对应：第 1 轮对 16.0，第 2 轮对 0.64，以此类推。`marker="o"` 在每个点上画一个圆圈
- `plt.xlabel`、`plt.ylabel`：坐标轴的名字
- `plt.show()`：把图显示出来

> 注意：坐标轴先用英文。matplotlib 默认的字体没有中文，写中文会显示成方框，还会出现 `Glyph ... missing from font(s)` 的警告。

以后训练神经网络，每一轮的 Loss 都会这样画出来。曲线往下走，说明模型在变好。

## 8. 什么时候用 Jupyter，什么时候用 .py？

| 用 Jupyter | 用 `.py` |
|---|---|
| 一步一步试、看中间结果 | 写好了、要反复使用的代码 |
| 画图 | 完整的训练程序 |
| 这个阶段的课堂作业 | 「训练」「预测」分开的项目，比如第 36 课的外卖评论分类器，`train.py` 训练并保存模型，`predict.py` 加载模型做预测 |

这个阶段的作业都用 Jupyter。等第 46 课做完整的分类模型时，再把写好的代码整理成 `.py` 文件。

## 9. 小测

**1.** Jupyter Notebook 的文件扩展名是什么？

**2.** 一格里写了：

```python
x = 2
x + 1
x * 10
```

运行后显示什么？

**3.** 第 1 格 `n = 1`，第 2 格 `n = n + 1`。你运行了第 1 格一次，然后连续运行第 2 格三次。现在 `n` 是多少？

**4.** 结果看起来不对劲，最稳妥的办法是什么？

- A. 再多运行几次
- B. 重启内核，从上到下全部重新运行
- C. 删掉文件重新建

<details>
<summary>答案</summary>

1. `.ipynb`。
2. `20`。只显示最后一行的结果。
3. 4。第 2 格每运行一次，`n` 加 1：$1\to2\to3\to4$。
4. B。

</details>

## 10. 今天的作业

1. 在 `.venv` 里装好 `jupyter` 和 `matplotlib`
2. 新建 `nlp/course42/jupyter_demo.ipynb`，把第 5、6 节的几格都写一遍、运行一遍，确认自己能解释每个结果
3. 在同一个文件里画出第 7 节的 Loss 曲线
4. 再加一格，运行：

```python
import torch
torch.__version__
```

`torch.__version__` 是 PyTorch 自带的一个字符串，里面存着它的版本号。它写在格子的最后一行，所以不用 `print` 也会显示（第 5 节讲过）。

这一格是为了确认这个 Notebook 用的是装了 PyTorch 的 `.venv`。显示出版本号就对了；如果报 `ModuleNotFoundError: No module named 'torch'`，说明这个 Notebook 用的不是项目的 `.venv`，要在 Notebook 工具栏里把解释器（内核）换成项目的 `.venv`。

做完把小测答案和截图（Loss 曲线、PyTorch 版本号）发给我。
