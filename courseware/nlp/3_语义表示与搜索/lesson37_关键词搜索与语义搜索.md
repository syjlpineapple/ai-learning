---
kind: lesson
outline: [2, 2]
time: 60 分钟
uses: [waimai_10k 数据集, 基线准确率, 关键词搜索, 语义搜索, TF-IDF 检索, np.argsort]
record:
  - text: 当时的代码 course37/course_37.py
    link: https://github.com/syjlpineapple/ai-learning/blob/main/nlp/course37/course_37.py
  - text: 当时的代码 course37/course_37_1.py
    link: https://github.com/syjlpineapple/ai-learning/blob/main/nlp/course37/course_37_1.py
  - text: 换数据后重跑的 course36/train.py
    link: https://github.com/syjlpineapple/ai-learning/blob/main/nlp/course36/train.py
---

# 第 37 课：关键词搜索与语义搜索

[第 36 课](../2_传统机器学习/lesson36_完整的中文文本分类项目.md)你把中文评论分类项目完整跑通了：分词、TF-IDF、逻辑回归和朴素贝叶斯、交叉验证、保存模型、加载预测。今天换一个方向：**不再判断一条评论是好是坏，而是给一句话，找出意思相近的评论。** 这叫语义搜索，后面的 RAG 知识库就建在它上面。

动手之前，先处理你那天问的一个问题：一直用的 24 条手机评论，还够不够用？

## 一、先换一份真实数据

不够了。测试集只有 6 条，错 1 条就掉 16.67 个百分点；交叉验证每折只有三四条，第 33 课你已经看到分数在 0.15 到 0.38 之间乱跳。24 条适合学流程，撑不起「哪个模型更好」这种结论。

于是你找来了一份外卖评论 `nlp/data/waimai_10k.csv`（来自开源语料合集 [ChineseNlpCorpus](https://github.com/SophonPlus/ChineseNlpCorpus/tree/master/datasets/waimai_10k)），只有两列：`label`（1 好评，0 差评）和 `review`（评论原文）。

拿到新数据，先别训练，先看它。GPT 给的检查脚本里最关键的几段：

```python
import pandas as pd

df = pd.read_csv("nlp/data/waimai_10k.csv")   # 在仓库根目录下运行

print("========== 数据基本信息 ==========")
print("数据总量：", len(df))

print("\n========== 标签分布 ==========")
print(df["label"].value_counts(dropna=False))

print("\n========== 重复评论 ==========")
print("重复评论数量：", df["review"].duplicated().sum())
```

你跑出来的结果：

```text
========== 数据基本信息 ==========
数据总量： 11987

========== 标签分布 ==========
label
0    7987
1    4000
Name: count, dtype: int64

========== 重复评论 ==========
重复评论数量： 7
```

另外几项也都正常：没有缺失值，没有空评论，评论长度中位数 17 个字，最长 463 个字。

### 基线：什么都不学，能拿多少分

差评 7987 条，好评 4000 条，差评差不多是好评的两倍。想一想：一个什么都不学、所有评论都猜「差评」的模型，准确率是多少？

$$
\frac{7987}{11987}\approx 66.63\%
$$

这个数叫**基线**。在这份数据上，准确率 0.67 等于什么都没学会。以后看到一个准确率，先问一句：比基线高多少？这也是第 29 课说的，不能只看准确率，还要看每一类的 Recall 和 F1。

### 两个要用眼睛才能发现的问题

1. **文件是按标签排好的。** 前 4000 条全是好评，后面 7987 条全是差评。所以划分前一定要打乱。`train_test_split` 默认会打乱，再加上第 27 课学的 `stratify`，训练集和测试集的好差评比例就和整体一致。
2. **标签有错。** 第 2 条「没有送水没有送水没有送水」标的是好评；「菜太难吃了！一次够了！再也不买了」也标成了好评。那 7 条重复评论更说明问题：每一句都是**一次标好评、一次标差评**，比如「不错很好吃」「就是有点慢」。

真实数据一定有错。这说明模型的准确率到不了 100%，以后模型出错时，也要先看看是不是标签错了。

### 划分训练集和测试集

```python
from sklearn.model_selection import train_test_split

X_train, X_test, y_train, y_test = train_test_split(
    df["review"],
    df["label"],
    test_size=0.2,
    random_state=42,
    stratify=df["label"]
)

print("训练集数量：", len(X_train))
print("测试集数量：", len(X_test))
```

```text
训练集数量： 9589
测试集数量： 2398
```

两边的好差评比例都是约 2:1（训练集 6389 / 3200，测试集 1598 / 800），`stratify` 起作用了。

### 在新数据上重跑第 36 课

你把第 36 课的两个模型原样放到这份数据上，结果：

| | 逻辑回归（TF-IDF） | 朴素贝叶斯（词频） |
|---|---:|---:|
| 交叉验证平均准确率 | 0.8879 | 0.8763 |
| 测试集准确率 | 0.8803 | 0.8803 |
| 好评 Precision | 0.89 | 0.83 |
| 好评 Recall | 0.73 | 0.80 |

两个模型都比基线 0.666 高出 20 多个百分点，这次是真学到了东西。测试集准确率一模一样，但犯错的方式不同：逻辑回归漏掉 216 条好评，朴素贝叶斯只漏掉 159 条，代价是多把一些差评当成了好评（128 条，逻辑回归是 71 条）。

打印出来的错误评论，大致三类：

- 一句话里有好有坏：「饺子很不错，就是送餐的太慢了」，标差评，被判成好评
- 太短、没有情感词：「外送小伙儿很逗」「天天吃，会不会长胖」
- 标签本身可疑：「今天的土豆是烂的，而且没有一滴油！！！」标的是好评

分类项目就收在这里。从今天开始，这 11987 条评论会贯穿后面所有实验。

## 二、关键词搜索和语义搜索

先看一个问题。用户搜索「手机电池不耐用」，库里有三条评论：

- A. 手机续航能力很差
- B. 手机屏幕显示效果很好
- C. 手机电池容量很大

语义搜索最应该先找到哪一条？是 A。它和搜索词一个相同的词都没有，但说的是同一件事。

两种搜索的区别就在这里：

- **关键词搜索**看字面：搜索词里有「电池」，就容易找到 C「手机电池容量很大」，反而漏掉 A
- **语义搜索**看意思：它应该认出「手机电池不耐用」「手机续航能力很差」「这款手机特别费电」说的是同一件事

## 三、机器怎么知道「意思近」：Embedding

第 17 课学过词向量：用一串数字表示一个词。**Embedding（嵌入）** 把这个想法推到整句：**把一段文本变成一组数字，让意思相近的文本，向量也靠得近。**

| 文本 | 向量（示意） |
|---|---|
| 手机电池不耐用 | `[0.82, 0.75, 0.21]` |
| 手机续航能力很差 | `[0.80, 0.77, 0.24]` |
| 手机屏幕显示很好 | `[0.12, 0.25, 0.91]` |

这些数字是编的，只用来理解：前两组很接近，第三组差得远。真实的 Embedding 由训练好的模型算出来，下一课就用。

怎么判断两个向量「靠得近」？用第 18 课的余弦相似度：

$$
\text{similarity}(A,B)=\frac{A\cdot B}{\|A\|\,\|B\|}
$$

接近 1，方向几乎一致；接近 0，几乎无关；接近 -1，方向相反。

## 四、实验 1：用模拟向量算相似度

新建 `nlp/course37/course_37.py`：

```python
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

vector_a = np.array([[0.82, 0.75, 0.21]])
vector_b = np.array([[0.80, 0.77, 0.24]])
vector_c = np.array([[0.12, 0.25, 0.91]])

similarity_ab = cosine_similarity(vector_a, vector_b)
similarity_ac = cosine_similarity(vector_a, vector_c)

print(similarity_ab[0][0])
print(similarity_ac[0][0])
```

```text
0.9993484016107766
0.44336235695964343
```

A 和 B 几乎同向，A 和 C 差得多。这就是语义搜索的基本思路：**文本变成向量，再比较向量。**

注意每个向量都写了**两层方括号**。`cosine_similarity()` 要的是二维数组，形状是 `(样本数, 特征数)`：`[[0.82, 0.75, 0.21]]` 的形状是 `(1, 3)`，意思是 1 条文本、每条 3 个特征。只写一层就是一维的 `(3,)`，会直接报错（讲评里你就碰上了）。一维和二维的区别，[预备课 2 第六节](../1_数学与文本向量化/lesson00_2_矩阵乘法.md)讲过。

## 五、实验 2：把真实中文句子变成 TF-IDF 向量

手写的数字不算数。先用你已经会的 TF-IDF 把真实句子变成向量。新建 `nlp/course37/course_37_1.py`：

```python
import jieba
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

texts = [
    "手机电池不耐用",
    "手机续航能力很差",
    "手机屏幕显示效果很好",
    "这款手机特别费电"
]

def chinese_tokenizer(text):
    return jieba.cut(text)

vectorizer = TfidfVectorizer(tokenizer=chinese_tokenizer, token_pattern=None)
tfidf_matrix = vectorizer.fit_transform(texts)
print(tfidf_matrix.shape)
print(vectorizer.get_feature_names_out())

similarity_matrix = cosine_similarity(tfidf_matrix)
print(np.round(similarity_matrix, 3))
```

```text
(4, 15)
['不' '好' '屏幕显示' '很' '很差' '手机' '手机电池' '效果' '款' '特别' '续航' '耐用' '能力' '费电' '这']
[[1.    0.    0.    0.   ]
 [0.    1.    0.105 0.105]
 [0.    0.105 1.    0.092]
 [0.    0.105 0.092 1.   ]]
```

`(4, 15)`：4 条评论，词汇表里一共 15 个词，所以每条评论是一个 15 维向量。

相似度矩阵按行列对应 4 条评论。对角线都是 1，每条和自己完全一样。奇怪的是第 0 行：「手机电池不耐用」和「手机续航能力很差」意思最接近，分数却是 **0**。

看 jieba 实际怎么切的：

| 评论 | 分词结果 |
|---|---|
| 手机电池不耐用 | 手机电池 / 不 / 耐用 |
| 手机续航能力很差 | 手机 / 续航 / 能力 / 很差 |

两句话没有一个相同的词。更糟的是 jieba 把「手机电池」切成了一个词，所以第 0 条连「手机」都和别人对不上，和另外三条全是 0。其余三条之间那点 0.105、0.092，只来自共同的「手机」。

这说明：**TF-IDF 只认字面上相同的词，认不出「不耐用」「续航很差」「费电」是一个意思。**

## 六、实验 3：一个最简单的搜索引擎

把上面的相似度用起来：输入一句话，按相似度从高到低列出评论。在 `course_37_1.py` 末尾加：

```python
query = "手机续航很差"

query_vector = vectorizer.transform([query])
scores = cosine_similarity(query_vector, tfidf_matrix)[0]

rank_indices = np.argsort(scores)[::-1]

print("\n搜索内容：", query)
print("\n搜索结果：")
for index in rank_indices:
    print("评论：", texts[index], "相似度：", round(scores[index], 3))
```

`np.argsort(scores)` 返回的是「按分数从小到大排好的**下标**」，`[::-1]` 把顺序倒过来，变成从大到小。拿着下标回 `texts` 里取评论，就是排好序的结果（第 39 课会细讲 `argsort`）。

```text
搜索内容： 手机续航很差

搜索结果：
评论： 手机续航能力很差 相似度： 0.841
评论： 这款手机特别费电 相似度： 0.125
评论： 手机屏幕显示效果很好 相似度： 0.125
评论： 手机电池不耐用 相似度： 0.0
```

查询被切成「手机 / 续航 / 很差」。第一名有三个词都对上了，0.841；「特别费电」和「屏幕显示很好」都只对上一个「手机」，所以同分 0.125，TF-IDF 根本分不出哪个更相关；而意思最近的「手机电池不耐用」排在最后。

这不是程序错了，是 TF-IDF 的局限。下一课用 Embedding 解决它。

## 七、今天的作业

1. 在 `nlp/course37/course_37.py` 里跑通实验 1
2. 在 `nlp/course37/course_37_1.py` 里跑通实验 2 和实验 3，把相似度矩阵和搜索结果发给我

## 八、小测

**1.** 外卖数据里差评占 66.63%。一个模型把全部评论都预测成差评，准确率约 66.63%，能说它是好模型吗？

- A. 可以，准确率超过 60% 就不错
- B. 不可以，它完全识别不出好评
- C. 可以，因为差评数量更多

**2.** 外卖平台最关心「尽可能找出所有好评，不要漏掉」，应该优先看哪个指标？

- A. Accuracy
- B. Recall
- C. Precision
- D. 训练集准确率

**3.** 用户搜「手机电池不耐用」，语义搜索最应该先找到哪条？

- A. 手机续航能力很差
- B. 手机屏幕显示效果很好
- C. 手机电池容量很大

**4.** 有 5 条评论，每条变成 3 维向量，数组的 shape 是什么？

- A. `(3, 5)`
- B. `(5, 3)`
- C. `(5,)`

**5.** 搜「手机续航很差」，TF-IDF 给「手机电池不耐用」的相似度是 0，最主要的原因是什么？

- A. 余弦相似度公式错了
- B. 两段文本没有共同的分词，TF-IDF 认不出它们意思相近
- C. NumPy 不支持中文

<details>
<summary>答案</summary>

1. B。好评的 Recall 是 0。在不平衡的数据上，准确率会被多数类撑高。
2. B。Recall 是「所有实际好评里，模型找出了多少」。
3. A。用词不同，意思相同。
4. B。第一维是样本数，第二维是特征数。
5. B。

</details>

## 讲评（11-23、11-24）

**数据检查**你做得很完整：先跑检查脚本，再划分，两步的输出都贴了。基线那道题选 B，对。

**第一次重跑第 36 课**，分类报告里测试集是 2997 条，而你刚划分出来的是 2398 条。GPT 顺着数字查出原因：`train.py` 里写的是 `test_size=0.25`，检查脚本用的是 `0.2`。改成 0.2 以后才是上面那张表。记住：**两组结果要放在一起比，划分必须一模一样。**

Recall 那题选 B，对。按第一次（0.25 划分）的结果算，逻辑回归找出了 746 条好评、漏了 254 条，Recall 是 $746/(746+254)=74.6\%$。

你问「`predictions` 是啥」：它是 `model.predict(texts_test)` 返回的数组，每条测试评论一个预测标签，和 `y_test` 一一对应。把两者逐条比较，不相等的就是错误案例。

两个模型都错了 287 条，GPT 一会说「这不是巧合」，一会又说「恰好相同」。其实很简单：两个模型的测试集准确率都是 0.8803169307756463，错误数 $=2398\times(1-0.8803\ldots)=287$。准确率相同和错误数相同是同一件事；但错的是不是同一批评论，要另外比。

然后你问「当前是不是已经超纲了」。GPT 承认有一点：两个模型的错误交叉对比属于后期「模型评估与错误分析」的内容，提前了。于是分类项目在这里收尾，回到原路线学语义搜索。这个问题问得及时。

**语义搜索部分**，三条评论那题你选 A，对。实验 1 第一次运行报了错：

```text
ValueError: Expected 2D array, got 1D array instead:
array=[0.82 0.75 0.21].
Reshape your data either using array.reshape(-1, 1) if your data has a single feature or array.reshape(1, -1) if it contains a single sample.
```

你写成了一层方括号 `np.array([0.82, 0.75, 0.21])`，形状 `(3,)`。改成两层以后跑出 0.9993 和 0.4434。报错信息最后一句其实已经给了答案：「如果它是一个样本，用 `reshape(1, -1)`」。

第二天你答了 shape 那题（B），接着跑通了 TF-IDF 矩阵和搜索，最后一题也选 B。第 37 课完成。
