---
kind: lesson
outline: [2, 2]
time: 45 分钟
uses: [Embedding, sentence-transformers, bge-small-zh-v1.5, 句向量, 相似度矩阵]
record:
  - text: 当时的代码 course38/course_38.py
    link: https://github.com/syjlpineapple/ai-learning/blob/main/nlp/course38/course_38.py
---

# 第 38 课：Embedding 原理与实践

上一课留下一个问题：搜「手机续航很差」，TF-IDF 给「手机电池不耐用」的分数是 0，因为两句话分词以后没有一个相同的词。

今天就解决它：**让计算机不光看词，还能学到句子的意思。**

## 一、什么是 Embedding

Embedding 就是把文字变成一组有意义的数字，也就是一个向量。

| 文本 | Embedding 向量（示意） |
|---|---|
| 手机续航很差 | `[0.82, 0.75, 0.21]` |
| 手机电池不耐用 | `[0.80, 0.77, 0.24]` |
| 手机屏幕很好 | `[0.12, 0.25, 0.91]` |

前两句意思接近，向量也接近；第三句意思不同，向量也差得远。这里的数字是编的，今天会看到真实模型算出来的。

## 二、Embedding 和 TF-IDF 有什么区别

这是今天最核心的一点。

| | TF-IDF | Embedding |
|---|---|---|
| 向量从哪来 | 统计每个词在句子里出现的情况 | 用大量文本训练好的神经网络模型算出来 |
| 维度由什么决定 | 词汇表大小（上一课是 15 维） | 模型（今天用的模型固定 512 维） |
| 没有共同词的两句话 | 相似度 0 | 意思近，就有机会得高分 |

举个例子：

| 搜索内容 | 目标评论 | TF-IDF | Embedding |
|---|---|---|---|
| 手机续航很差 | 手机电池不耐用 | 0（上一课实测） | 有望较高 |
| 手机续航很差 | 手机屏幕很好 | 很低 | 通常较低 |

注意「有望」两个字：Embedding 也不保证所有意思相近的句子都能拿高分，效果取决于模型训练得好不好。

## 三、向量的维度

第 37 课的模拟向量是 3 维。真实的 Embedding 模型通常输出更高维的向量，比如 384、512、768、1024 维。

维度可以理解为：模型用多少个数字来描述一段文本。维度越高，不代表模型一定越好。

## 四、实验：用预训练模型生成句向量

这次不再手写向量，而是用一个已经训练好的中文 Embedding 模型：`BAAI/bge-small-zh-v1.5`。它输出 512 维向量。

### 第一步：安装

在 PyCharm 的 Terminal 里（确认是项目的 `.venv`）执行：

```bash
pip install -U sentence-transformers
```

`sentence-transformers` 是专门把句子变成向量的库，它会顺带装上 PyTorch。

### 第二步：写代码

新建 `nlp/course38/course_38.py`：

```python
import numpy as np
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

# 加载中文 Embedding 模型
model = SentenceTransformer("BAAI/bge-small-zh-v1.5")

texts = [
    "手机续航很差",
    "手机电池不耐用",
    "手机屏幕显示效果很好",
    "这款手机特别费电"
]

# 把文本转换成 Embedding 向量
embeddings = model.encode(
    texts,
    normalize_embeddings=True
)
print("向量矩阵形状：", embeddings.shape)

similarity_matrix = cosine_similarity(embeddings)
print("\n文本相似度矩阵：")
print(np.round(similarity_matrix, 3))
```

第一次运行会从 Hugging Face 下载模型，存到用户目录下的 `.cache\huggingface\hub`，以后就直接读本地缓存。

`model.encode()` 接收一个句子列表，返回一个 NumPy 二维数组，每行是一句话的向量。`normalize_embeddings=True` 把每个向量的长度变成 1，这样两个向量的点积就等于余弦相似度（NumPy 补充第 7 课细讲）。

### 第三步：看结果

```text
向量矩阵形状： (4, 512)

文本相似度矩阵：
[[1.    0.695 0.565 0.616]
 [0.695 1.    0.52  0.62 ]
 [0.565 0.52  1.    0.524]
 [0.616 0.62  0.524 1.   ]]
```

`(4, 512)`：4 条文本，每条 512 个数字。上一课 TF-IDF 是 15 维，由词汇表决定；这里固定 512 维，由模型决定。

## 五、分析结果

4 条文本的编号：0 手机续航很差，1 手机电池不耐用，2 手机屏幕显示效果很好，3 这款手机特别费电。看第 0 行：

| 两句话 | TF-IDF（第 37 课） | Embedding |
|---|---:|---:|
| 续航很差 ↔ 电池不耐用 | 0 | 0.695 |
| 续航很差 ↔ 特别费电 | 0.125 | 0.616 |
| 续航很差 ↔ 屏幕显示很好 | 0.125 | 0.565 |

一个相同的词都没有的「电池不耐用」，从 0 变成了 0.695，而且排在第一。这就是 Embedding 学到的语义关系。

但也要看到另一面：「续航很差」和「屏幕显示很好」说的完全不是一件事，也有 0.565。**Embedding 不是完美的语义理解工具**，不能简单地规定「大于 0.5 就是同义句」。

> 注意：这 4 句里最不相干的一对（电池不耐用和屏幕显示很好）也有 0.52。BGE 的[模型说明](https://huggingface.co/BAAI/bge-small-zh-v1.5)写得很清楚：做检索或相似度任务，看的是分数的**相对顺序**，不是分数本身。要设阈值，得先看自己数据上的分数分布，第 40 课就会碰到。

## 六、今天的作业

1. 安装 `sentence-transformers`
2. 在 `nlp/course38/course_38.py` 里跑通上面的代码
3. 把向量形状和相似度矩阵发给我，重点看「续航很差」和「电池不耐用」的分数

## 七、小测

**1.** 「手机续航很差」和「手机电池不耐用」没有相同的关键词，为什么 Embedding 还能给出较高的相似度？

- A. 因为两个句子字数相同
- B. 因为模型学到了文本的语义表示
- C. 因为两个句子用了相同的标签

**2.** `(4, 512)` 表示什么？

- A. 4 个词，每个词 512 个类别
- B. 4 条文本，每条文本对应一个 512 维向量
- C. 512 条文本，每条 4 个数字

**3.** 两个句子的余弦相似度是 0.9，能直接认定它们意思完全相同吗？

- A. 能
- B. 不能，相似度高不代表意思完全相同

<details>
<summary>答案</summary>

1. B。
2. B。第一维是文本条数，第二维是向量维度。
3. B。相似度只说明两个向量方向接近。上面「屏幕显示很好」也有 0.565，就是例子。

</details>

## 讲评（11-24）

第一次运行，屏幕上出了两段英文，你问是什么意思。两个都是 **Warning（警告）**，不是 Error：

- `You are sending unauthenticated requests to the HF Hub`：没有登录 Hugging Face。下载公开模型不需要登录，只是可能限速，不用管
- `your machine does not support them (symlinks)`：Windows 没开开发者模式，缓存不能用符号链接，改用普通文件，多占一点磁盘，也不用管

第二次运行只打印了形状就结束了，因为那时代码里还没写算相似度的几行。补上以后报了错：

```text
Traceback (most recent call last):
  File "nlp/course38/course_38.py", line 22, in <module>
    similarity_matrix = cosine_similarity(embeddings)
TypeError: cosine_similarity(): argument 'x1' (position 1) must be Tensor, not numpy.ndarray
```

关键是 `must be Tensor`：你调用的不是 scikit-learn 的 `cosine_similarity`，而是 PyTorch 里的同名函数，它只收 PyTorch 的 Tensor。我把一个 NumPy 数组交给 `torch.nn.functional.cosine_similarity`，报出的就是一模一样的这句话。多半是编辑器自动补全的时候导入错了。两种改法：

- 把导入改成 `from sklearn.metrics.pairwise import cosine_similarity`（你现在的 `course_38.py` 就是这样）
- 直接用 NumPy：`np.dot(embeddings, embeddings.T)`。因为向量已经归一化，点积就是余弦相似度，我实测两种写法算出的矩阵一模一样

以后碰到「同一个函数名，参数类型不对」的报错，先看文件开头它是从哪里导入的。

改完以后，你拿到了上面那个矩阵。三道小测你答 1B、2B、3B，全对。
