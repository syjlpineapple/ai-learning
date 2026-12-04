---
kind: lesson
outline: [2, 2]
time: 60 分钟
uses: [暴力检索, FAISS, IndexFlatIP, index.search, np.array_equal, 索引持久化]
record:
  - text: 当时的代码 course41/courese_41.py（安装测试）
    link: https://github.com/syjlpineapple/ai-learning/blob/main/nlp/course41/courese_41.py
  - text: 当时的代码 course41/course_41_1.py
    link: https://github.com/syjlpineapple/ai-learning/blob/main/nlp/course41/course_41_1.py
---

# 第 41 课：FAISS 向量数据库

先回忆第 39、40 课的检索代码：

```python
similarity_scores = np.dot(reviews_embedding, query_embedding[0])
indices = np.argsort(similarity_scores)[::-1]
```

每来一次查询，都要和**全部** 11987 条评论向量算一遍相似度，再把 11987 个分数整个排一次序。这叫**暴力检索**（Brute-force Search）。

1 万多条还好。如果是 100 万、1000 万条呢？今天学专门管理和检索向量的工具：**向量数据库**，用的是 FAISS。

## 一、暴力检索

有 100 万条评论、每条 512 维，最直接的检索方式就是：

1. 用户输入查询，生成一个 512 维向量
2. 查询向量和 100 万条评论向量各算一次相似度
3. 得到 100 万个分数，排序
4. 取出 Top-K

结果绝对准确，代价是每次都要全量计算。数据越多，越慢。

## 二、FAISS 和索引

**FAISS**（Facebook AI Similarity Search）是 Meta 开源的向量相似度搜索库。它的核心是**索引（Index）**：把向量交给它管理，然后用它来搜索。

可以把它想成图书馆：

| 概念 | 图书馆里的什么 |
|---|---|
| Embedding | 每一本书 |
| Index | 图书馆的检索目录 |
| Query | 你要找的书 |
| Top-K | 检索出来最匹配的几本 |

FAISS 有不同的索引方式：

- **Flat**：逐条比较全部向量，结果精确，就是暴力检索
- **IVF**：先把向量分成很多区域，只搜最可能的几块
- **HNSW**：用图结构一步步逼近相似的向量

后两种叫**近似最近邻搜索**（ANN），用一点精度换速度。今天只用 Flat，IVF 和 HNSW 现在不展开。

## 三、向量数据库能有多大

你问：「那是不是大模型的向量数据库特别巨大？」先分清两件事：**大模型和向量数据库不是一回事。** 一个企业 AI 客服大致这样工作：

1. 用户提问
2. Embedding 模型把问题变成向量
3. 向量数据库找出相关的企业文档
4. 大语言模型根据找到的文档组织答案

向量数据库负责「找」，大模型负责「答」。这就是后面要学的 RAG。

至于多大，可以算出来。BGE 每条向量 512 维，每个数是 `float32`，占 4 字节：

$$
512\times4=2048\ \text{字节}
$$

| 向量条数 | 只算向量本身 |
|---:|---:|
| 11987（你的数据） | 24,549,376 字节，约 23.4 MiB |
| 100 万 | 约 2 GB |
| 1000 万 | 约 20 GB |
| 1 亿 | 约 205 GB |

还没算索引结构、原始文本和其他数据。所以大型知识库确实要很大的存储。

## 四、安装 FAISS

在 PyCharm 的 Terminal 里（确认是项目的 `.venv`）：

```bash
python -m pip install faiss-cpu
```

装完先测一下：

```python
import faiss

print("FAISS版本：", faiss.__version__)
print("FAISS安装成功")
```

```text
FAISS版本： 1.16.0
FAISS安装成功
```

## 五、建索引，检索 Top-5

新建 `nlp/course41/course_41_1.py`：

```python
from pathlib import Path

import faiss
import numpy as np
import pandas as pd
from sentence_transformers import SentenceTransformer

BASE_PATH = Path(__file__).parent.parent
data_path = BASE_PATH / "data" / "waimai_10k.csv"

df = pd.read_csv(data_path)
reviews = df["review"].tolist()
print("评论数量:", len(reviews))

model = SentenceTransformer("BAAI/bge-small-zh-v1.5")
reviews_embedding = model.encode(
    reviews,
    batch_size=128,
    normalize_embeddings=True,
    show_progress_bar=True,
)
reviews_embedding = np.asarray(reviews_embedding, dtype=np.float32)   # FAISS 要求 float32

# 创建索引，加入全部评论向量
dimension = 512
index = faiss.IndexFlatIP(dimension)
index.add(reviews_embedding)
print("索引中的向量数量：", index.ntotal)

# 查询
query = "送餐速度太慢了"
query_text = "为这个句子生成表示以用于检索相关文章：" + query
query_embedding = model.encode([query_text], normalize_embeddings=True)
query_embedding = np.asarray(query_embedding, np.float32)

top_k = 5
scores, indices = index.search(query_embedding, top_k)

print("\n=======================FAISS检索结果==============================")
for rank, (score, idx) in enumerate(zip(scores[0], indices[0]), start=1):
    print(f"排名：{rank};相似度：{score:.4f};评论：{reviews[idx]}")
```

`IndexFlatIP` 拆开看：`Index` 索引，`Flat` 逐条比较不做近似，`IP` 是 Inner Product（内积）。向量都归一化过，内积就是余弦相似度，所以它和你之前的 NumPy 写法算的是同一个东西。

```text
评论数量: 11987
索引中的向量数量： 11987

=======================FAISS检索结果==============================
排名：1;相似度：0.8740;评论：送餐速度太慢
排名：2;相似度：0.8702;评论：送餐速度慢
排名：3;相似度：0.8665;评论：送餐速度实在太慢了
排名：4;相似度：0.8558;评论：送餐太慢太慢
排名：5;相似度：0.8472;评论：送餐实在太慢了
```

### `search` 为什么返回两个东西

```python
scores, indices = index.search(query_embedding, top_k)
```

| 返回值 | 含义 | 形状 |
|---|---|---|
| `scores` | Top-5 的相似度 | `(1, 5)` |
| `indices` | 这 5 条在原始数据里的下标 | `(1, 5)` |

`scores` 告诉你**有多像**，`indices` 告诉你**是哪一条**。FAISS 只存向量，不存评论文字，所以要拿下标回 `reviews` 里取：`reviews[idx]`。这和 `argsort` 返回下标是同一个思路。

为什么还要写 `scores[0]`、`indices[0]`？因为 FAISS 支持一次查多条。第一维是查询的条数，第二维是每条返回几个结果。传 2 条查询、每条取 3 个，返回的形状就是 `(2, 3)`。只有一条查询，就取第 0 行。

## 六、和 NumPy 暴力搜索对比

在 FAISS 检索后面加：

```python
similarity_scores = np.dot(reviews_embedding, query_embedding[0])
numpy_indices = np.argsort(similarity_scores)[::-1][:top_k]

print("\n========== NumPy 检索结果 ==========")
for rank, idx in enumerate(numpy_indices, start=1):
    print(f"排名：{rank};相似度：{similarity_scores[idx]:.4f};评论：{reviews[idx]}")

print("\nFAISS和NumPy索引是否一致：", np.array_equal(indices[0], numpy_indices))
```

```text
========== NumPy 检索结果 ==========
排名：1;相似度：0.8740;评论：送餐速度太慢
排名：2;相似度：0.8702;评论：送餐速度慢
排名：3;相似度：0.8665;评论：送餐速度实在太慢了
排名：4;相似度：0.8558;评论：送餐太慢太慢
排名：5;相似度：0.8472;评论：送餐实在太慢了

FAISS和NumPy索引是否一致： True
```

一模一样。`IndexFlatIP` 本身就是暴力精确搜索，同样的向量、同样的内积，结果当然一致。FAISS 替你做的，是把「算分、排序、取前 K」包成了一个 `search`，以后换成 IVF、HNSW 这类索引时，调用方式不变。

### 为什么用 `np.array_equal`

`indices[0]` 是 FAISS 的结果（从 `(1, 5)` 里取出第 0 行，变成一维），`numpy_indices` 本来就是一维。要问的是「这两串下标是不是完全一样」：

| 写法 | 返回 | 意思 |
|---|---|---|
| `a == b` | `[ True  True  True  True  True]` | 逐个比较，得到一串布尔值 |
| `np.all(a == b)` | `True` / `False` | 全部相等才是 True |
| `np.array_equal(a, b)` | `True` / `False` | 形状和每个元素（包括顺序）都相同才是 True |

顺序也算：`[10, 20, 30]` 和 `[10, 30, 20]` 元素一样，`np.array_equal` 给的是 `False`。

> 注意：`False` 不一定是谁错了。数据里有重复评论，两条一字不差的评论分数完全相同，FAISS 和 `argsort` 对「并列」的排法可能不同。我用「不错很好吃」查询，两边的 Top-5 是同一批评论，只是前两名（两条重复的「不错很好吃」）顺序对调，`np.array_equal` 就是 `False`。

<details>
<summary>实测细节</summary>

「不错很好吃」：FAISS 返回 `[1207 8543 1369 1924 1670]`，NumPy 返回 `[8543 1207 1369 1924 1670]`，前两个分数都是 1.0。「速度有点慢」也一样，对调的是 11367 和 1772。

另外，在 11987 条这个规模上，`IndexFlatIP` 并不比 NumPy 快：同一句查询各跑 100 次，NumPy（点积加 `argsort`）0.15 秒，FAISS 0.30 秒（这台电脑上的结果）。Flat 索引没有减少比较次数，真正省时间要靠 IVF、HNSW 这类近似索引，而且数据量要大得多才看得出来。

</details>

## 七、保存和读取索引

现在每次运行都要：加载模型、给 11987 条评论重新编码（约 45 秒）、建索引、加向量。其实索引建好一次就可以存到磁盘：

```python
index_path = BASE_PATH / "course41" / "reviews.index"

faiss.write_index(index, str(index_path))    # 保存
index = faiss.read_index(str(index_path))    # 读取
print("向量数量：", index.ntotal)
```

存下来的 `reviews.index` 是 24,549,421 字节，基本就是那 23.4 MiB 的向量本身。下次直接 `read_index`，不用再编码全部评论。查询时仍然要加载 BGE 模型，因为查询向量得现场算。

还有一件事：**索引只存向量，不存评论文字。** `search` 返回的是下标，拿下标去取文字时，评论列表的顺序必须和建索引时**完全一致**。你的 `waimai_10k.csv` 不动，每次照原顺序读进来就行。如果以后增删评论或者换了顺序，索引就得重建，否则下标 125 取出来的就是另一条评论。

实际项目里通常是 **FAISS + 数据库**：

| 组件 | 负责什么 |
|---|---|
| FAISS | 存向量，找最相似的向量 |
| 数据库（MySQL、PostgreSQL 等） | 存原始文本和业务数据 |
| 唯一 ID | 把 FAISS 的结果和数据库里的那一行对上 |

## 八、今天的作业

1. 安装 `faiss-cpu`，在 `nlp/course41/course_41_1.py` 里建索引、检索 Top-5
2. 加上 NumPy 对比，确认打印 `True`
3. 把索引保存成 `reviews.index`，再读回来检索一次，结果应该不变

## 九、小测

**1.** 有 100 万条 512 维向量，最直接的暴力检索是怎么做的？

- A. 只和第一条评论算相似度
- B. 和 100 万条向量分别算相似度，再排序
- C. 把 100 万条向量重新训练一遍

**2.** FAISS 的 Index 主要用来做什么？

- A. 把中文评论转换成 512 维向量
- B. 管理向量并支持相似度搜索
- C. 给评论自动打好评差评标签

**3.** 索引已经保存到磁盘，下次运行想直接检索，应该怎么做？

- A. 每次都重新计算 11987 条评论的 Embedding
- B. 用 `faiss.read_index()` 读取之前保存的索引
- C. 重新训练 BGE 模型

**4.** `a = np.array([10, 20, 30])`，`b = np.array([10, 30, 20])`，`np.array_equal(a, b)` 是什么？

- A. `True`
- B. `False`
- C. `[True, False, False]`

**5.** FAISS 返回 `indices = [[100, 200, 300]]`，评论列表是 `reviews = df["review"].tolist()`。第一名的评论怎么取？

- A. `reviews[0]`
- B. `reviews[100]`
- C. `index[100]`

<details>
<summary>答案</summary>

1. B。
2. B。生成向量是 Embedding 模型的事。
3. B。
4. B。元素相同但顺序不同。C 是 `a == b` 的结果。
5. B。`indices[0][0]` 是 100，它是评论在原始列表里的下标。

</details>

## 讲评（11-26、11-27、12-01）

**11-26** 前两道概念题你都选 B，对。FAISS 1.16.0 装好了。你还问了这一课是不是偏离了原计划，GPT 的回答是：没有偏离，向量检索本来就在「语义搜索」阶段里；但 FAISS 学到会用为止，IVF、HNSW 不深挖，学完就进入 PyTorch。

**11-27** 第一次检索报了错：

```text
  File "nlp/course41/course_41_1.py", line 50, in <module>
    scores,indices = index.search(query_embedding, tok_k)
  ...
    n, d = x.shape
    ^^^^
ValueError: not enough values to unpack (expected 2, got 1)
```

FAISS 要把查询的形状拆成 `n, d`（几条查询、每条几维），可你的 `query_embedding` 只有一维。原因在这里：

```python
query_embedding = model.encode(query_text, normalize_embeddings=True)
```

传进去的是一个字符串，不是列表，`encode` 返回的就是一维的 `(512,)`。改成 `[query_text]`，或者对结果 `reshape(1, -1)`（NumPy 补充第 3 节），都能变成 `(1, 512)`。这正是补充课里 `(6,)` 和 `(1, 6)` 的区别，这次你在真实代码里碰上了。顺带一提，`BATH_PATH` 应该是 `BASE_PATH`，前后一致不影响运行，但读起来容易误会。

你接着问「`search` 为啥返回两个」，第五节就是回答。然后又问「怎么实现一个方法返回两个结果」：

```python
def get_info():
    name = "张三"
    age = 25
    return name, age

name, age = get_info()
print(name)
print(age)

result = get_info()
print(result)
print(type(result))
```

```text
张三
25
('张三', 25)
<class 'tuple'>
```

`return name, age` 其实返回的是一个元组 `('张三', 25)`，`name, age = ...` 再把它拆开（解包）。`index.search()` 也一样，返回的是一个装着两个数组的元组。

改好以后，FAISS 和 NumPy 的结果一致，`True`。读取索引那题你选 B，对。最后你问为什么用 `np.array_equal` 比较，第六节就是回答。

**12-01** 你的 `course_41_1.py` 加上了保存和读取。不过现在是同一次运行里先存、马上又读，能证明文件没问题，但每次运行仍然要先编码 11987 条评论。真正省时间，要把「建索引并保存」和「读索引并查询」拆成两个程序，后者只读 `reviews.index` 和 CSV。

你问 `.npy` 是不是标准做法：是 NumPy 官方的数组格式，存 Embedding 这类数值数组很常见；评论文字这种数据，用 CSV、JSON 或数据库更合适。你的项目里评论已经在 CSV 里，不用再存一份 `.npy`。接着你自己总结出「所以通常是 FAISS + 数据库」，对，就是第七节那张表。

最后你发现运行这段代码时内存占了 2 GB 多，问是不是 FAISS 占的。不是：11987 条向量只有 23.4 MiB，FAISS 再复制一份也不到 50 MiB。GPT 看了你的任务管理器截图，那 2.27 GB 是 PyCharm 的窗口进程，不是 Python 脚本本身；真要看脚本，得在「详细信息」里找 `python.exe`。
