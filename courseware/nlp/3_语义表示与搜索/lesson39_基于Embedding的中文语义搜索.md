---
kind: lesson
outline: [2, 2]
time: 45 分钟
uses: [语义搜索流程, model.encode 批量编码, 查询向量, "矩阵 @ 向量", np.argsort]
record:
  - text: 当时的代码 course39/course_39.py
    link: https://github.com/syjlpineapple/ai-learning/blob/main/nlp/course39/course_39.py
  - text: 当时的代码 course39/course_39_1.py
    link: https://github.com/syjlpineapple/ai-learning/blob/main/nlp/course39/course_39_1.py
---

# 第 39 课：基于 Embedding 的中文语义搜索

第 38 课你已经能把一句话变成 512 维向量。今天把它真正用起来：**给一句查询，从 11987 条外卖评论里找出意思最接近的几条。**

中间插的 7 节 NumPy 补充课，就是为今天准备的。下面每一步的形状，你都已经认识了。

## 一、语义搜索的流程

用户输入「送餐速度太慢了」，库里有成千上万条评论。语义搜索分五步：

1. 把**所有评论**变成向量（只需要做一次）
2. 把**查询**也变成向量
3. 查询向量和每条评论向量算相似度
4. 按相似度从高到低排序
5. 取前 K 条返回

关键词搜索只能找到含「送餐」「速度」「慢」的评论；语义搜索比的是向量，「配送员来得太晚」这样用词完全不同的评论也有机会排上来。

## 二、第一步：给全部评论生成向量

在 `nlp/course39/` 下新建 `course_39.py`：

```python
from pathlib import Path

import numpy as np
import pandas as pd
from sentence_transformers import SentenceTransformer

# 1. 读取外卖评论
BASE_PATH = Path(__file__).parent.parent          # 指向 nlp/
data_path = BASE_PATH / "data" / "waimai_10k.csv"

df = pd.read_csv(data_path)
reviews = df["review"].astype(str).tolist()
print("评论总数：", len(reviews))

# 2. 加载中文 Embedding 模型
model = SentenceTransformer("BAAI/bge-small-zh-v1.5")

# 3. 把所有评论转换成向量
print("\n正在生成评论向量，请稍等...")
review_embeddings = model.encode(
    reviews,
    batch_size=64,
    normalize_embeddings=True,
    show_progress_bar=True
)

print("\n向量矩阵形状：", review_embeddings.shape)
print("\n第一条评论：", reviews[0])
print("第一条评论向量形状：", review_embeddings[0].shape)
print("第一条评论向量前6个值：", review_embeddings[0][:6])
```

```text
评论总数： 11987

正在生成评论向量，请稍等...

向量矩阵形状： (11987, 512)

第一条评论： 很快，好吃，味道足，量大
第一条评论向量形状： (512,)
第一条评论向量前6个值： [ 0.00111618 -0.02762905 -0.00290112  0.03576443  0.01651446 -0.00247164]
```

三个变量：

| 变量 | 含义 | 形状 |
|---|---|---|
| `reviews` | 11987 条原始评论 | 列表，11987 个字符串 |
| `review_embeddings` | 所有评论的向量 | `(11987, 512)` |
| `review_embeddings[0]` | 第一条评论的向量 | `(512,)` |

`batch_size=64` 表示每次送 64 条进模型，11987 条一共分 188 批。整个编码在你的电脑上大约 45 秒。

## 三、第二步：把查询变成向量

在后面接着写：

```python
query = "送餐速度太慢了"

# BGE 模型做检索时推荐的查询前缀
query_text = "为这个句子生成表示以用于检索相关文章：" + query

query_embedding = model.encode(
    [query_text],
    normalize_embeddings=True
)

print("\n查询向量矩阵形状：", query_embedding.shape)
print("查询向量形状：", query_embedding[0].shape)
```

```text
查询向量矩阵形状： (1, 512)
查询向量形状： (512,)
```

为什么写 `[query_text]` 而不是 `query_text`？因为 `encode` 按「一批文本」处理，即使只有一条，也要放进列表，返回的才是二维的 `(1, 512)`。`[0]` 取出这一条，就是一维的 `(512,)`（NumPy 补充第 2 节）。

查询前面那段中文是什么、要不要加，第 40 课你专门问过，到时候细说。

## 四、第三步：一次算出 11987 个分数

```python
similarity_scores = review_embeddings @ query_embedding[0]

print("\n相似度数组形状：", similarity_scores.shape)
print("前5条评论的相似度：", similarity_scores[:5])
print("最高相似度：", np.max(similarity_scores))
print("最低相似度：", np.min(similarity_scores))
```

```text
相似度数组形状： (11987,)
前5条评论的相似度： [0.5154018  0.41451767 0.50321174 0.5271101  0.6253725 ]
最高相似度： 0.8739604
最低相似度： 0.18836087
```

$$
(11987,512)\,@\,(512,)=(11987,)
$$

11987 条评论，每条的 512 个数字和查询的 512 个数字做一次点积，得到 11987 个分数。两边都归一化过，所以这些点积就是余弦相似度（NumPy 补充第 7 节）。

> 注意：分数最低的那条「黄太极里的巨无霸。。」和送餐毫无关系，也有 0.19；11987 个分数的中位数是 0.48。分数本身没有「多少算相关」的绝对含义，有用的是**谁排在前面**。

## 五、第四步：排序，取前 5 条

```python
top_indices = np.argsort(similarity_scores)[::-1][:5]

print("\n查询内容：", query)
print("\n最相似的5条评论：")
for rank, index in enumerate(top_indices, start=1):
    print("-" * 50)
    print("排名：", rank)
    print("评论：", reviews[index])
    print("相似度：", round(float(similarity_scores[index]), 4))
    print("真实标签：", df.iloc[index]["label"])
```

`np.argsort(similarity_scores)[::-1][:5]` 拆开是三步：

1. `np.argsort()`：按分数**从小到大**，返回**下标**
2. `[::-1]`：倒过来，变成从大到小
3. `[:5]`：取前 5 个下标

你当时问：「虽然排了序，但是 index 没有变吗？」没有变。`argsort` 不动原来的数组，它只是另外给你一串「该按什么顺序去取」的下标。用 4 条评论看：

```python
similarity_scores = np.array([0.3, 0.8, 0.9, 0.2])
print(np.argsort(similarity_scores))
print(np.argsort(similarity_scores)[::-1])
```

```text
[3 0 1 2]
[2 1 0 3]
```

`[2 1 0 3]` 的意思是：先去取下标 2（0.9），再取下标 1（0.8），然后 0，最后 3。`reviews` 和 `similarity_scores` 本身一个都没动，所以 `reviews[index]` 取到的正是那个分数对应的评论。

回到真实数据，输出整理成表：

| 排名 | 评论 | 相似度 | 真实标签 |
|---:|---|---:|---:|
| 1 | 送餐速度太慢 | 0.874 | 0 |
| 2 | 送餐速度慢 | 0.8702 | 0 |
| 3 | 送餐速度实在太慢了 | 0.8665 | 0 |
| 4 | 送餐太慢太慢 | 0.8558 | 0 |
| 5 | 送餐实在太慢了 | 0.8472 | 0 |

5 条全在说送餐慢。「送餐速度实在太慢了」「送餐太慢太慢」字面上和查询并不一样，也排了上来。

「真实标签」只是数据集原来的好评差评标签，和检索结果相不相关是两回事。这里 5 条恰好都是差评。

## 六、今天的作业

1. 在 `nlp/course39/course_39.py` 里完成上面四步
2. 把评论总数、向量形状、查询向量形状、Top-5 的评论和相似度发给我
3. 换一句查询试试，比如「分量太少了」

## 七、小测

**1.** `review_embeddings.shape = (11987, 512)`，`query_embedding.shape = (1, 512)`，`query_embedding[0]` 的形状是什么？

- A. `(1, 512)`
- B. `(512,)`
- C. `(11987,)`

**2.** `similarity_scores = np.array([0.4, 0.9, 0.2, 0.7])`，`np.argsort(similarity_scores)[::-1][:2]` 是什么？

- A. `[0, 1]`
- B. `[1, 3]`
- C. `[3, 1]`

<details>
<summary>答案</summary>

1. B。`[0]` 取出第 0 行，二维变一维。
2. B。最大的 0.9 在下标 1，第二大的 0.7 在下标 3。实际打印是 `[1 3]`。

</details>

## 讲评（11-24）

上午 GPT 一次给出了完整代码，你没有急着跑，而是先盯着 `argsort` 那一行问「index 没有变吗」。接着一连串问题：余弦相似度是不是点积、两个参数能不能交换、点积和向量相乘一样吗、用 6 维举个例子、为什么 `[0]` 是 `(6,)`。这些问题引出了 7 节 NumPy 补充课。**哪一行看不懂就停在哪一行**，这比囫囵跑通重要。

下午回来，你贴了向量形状 `(11987, 512)` 和第一条评论的前 6 个值，查询形状那题选 B，对。GPT 又要你一步步跑第三步，你说「39 课中这些都已经完成了」。你的 `course_39.py` 确实已经把四步写全了，连 `query_embedding[0]` 二维变一维、`argsort` 不改原下标，都写进了注释。上面第四、五节的输出是我按你的代码重新跑出来的。

一个小提醒：`course_39.py` 里数据路径写的是 `waimai_10K.csv`（大写 K），文件名其实是小写的 `waimai_10k.csv`。Windows 不分大小写，所以能跑；换到区分大小写的系统上就会找不到文件。
