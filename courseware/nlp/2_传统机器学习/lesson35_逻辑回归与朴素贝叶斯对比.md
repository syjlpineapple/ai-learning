---
kind: lesson
outline: [2, 2]
time: 45 分钟
uses: [公平比较, 逐条错误分析, 中性词, 交叉验证比较模型, 成对比较]
record:
  - text: 当时的代码 course35/
    link: https://github.com/syjlpineapple/ai-learning/tree/main/nlp/course35
---

# 第 35 课：逻辑回归和朴素贝叶斯对比

开始之前，上一课最后问了你一个问题：

**逻辑回归和朴素贝叶斯要公平比较，下面哪种做法正确？**

- A. 使用相同的训练集、测试集和评估指标
- B. 逻辑回归用训练集 A，朴素贝叶斯用训练集 B
- C. 只比较两个模型的训练准确率

<details>
<summary>答案</summary>

A。数据不同，比出来的差别可能来自数据，而不是模型。只看训练准确率也不行，它只说明模型记住了多少。

</details>

你分别训练过两个模型：逻辑回归 `LogisticRegression` 和朴素贝叶斯 `MultinomialNB`。今天把它们放进同一个实验，看看谁更适合这份手机评论数据。

## 一、两个算法的区别

| | 逻辑回归 | 朴素贝叶斯 |
|---|---|---|
| 学什么 | 每个词一个**权重** | 每个词在每一类里的**概率** |
| 怎么判断 | 加权求和，算出好评概率 | 用贝叶斯定理算每一类的概率 |
| 额外的东西 | 用正则化控制权重 | 假设给定类别后词与词互相独立 |

举个例子，评论「这个手机质量非常糟糕」：

- 逻辑回归可能学到：「手机」「质量」权重很小，「糟糕」有一个很大的负权重
- 朴素贝叶斯学到的是：「糟糕」在差评里出现的概率，和在好评里出现的概率

思路不同，但都能做文本分类。

## 二、实验代码

新建 `nlp/course35/course_35.py`，继续用那 24 条评论：

```python
import jieba
import numpy as np

from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import MultinomialNB
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix
)


# 1. 中文分词
def chinese_tokenizer(text):
    return jieba.lcut(text)


# 2. 准备数据（和第 34 课一样的 24 条）
texts = [...]
labels = [1] * 12 + [0] * 12


# 3. 划分训练集和测试集
texts_train, texts_test, y_train, y_test = train_test_split(
    texts,
    labels,
    test_size=0.25,
    random_state=42,
    stratify=labels
)


# 4. 定义两个模型
models = {
    "LogisticRegression": Pipeline([
        ("vectorizer", TfidfVectorizer(
            tokenizer=chinese_tokenizer,
            token_pattern=None
        )),
        ("model", LogisticRegression(C=1, max_iter=1000))
    ]),

    "NaiveBayes": Pipeline([
        ("vectorizer", CountVectorizer(
            tokenizer=chinese_tokenizer,
            token_pattern=None
        )),
        ("model", MultinomialNB(alpha=1.0))
    ])
}


# 5. 分别训练和评估
for name, model in models.items():

    print("\n==========", name, "==========")

    model.fit(texts_train, y_train)

    train_pred = model.predict(texts_train)
    test_pred = model.predict(texts_test)

    print("训练准确率：", accuracy_score(y_train, train_pred))
    print("测试准确率：", accuracy_score(y_test, test_pred))
    print("Precision：", precision_score(y_test, test_pred, pos_label=1, zero_division=0))
    print("Recall：", recall_score(y_test, test_pred, pos_label=1, zero_division=0))
    print("F1：", f1_score(y_test, test_pred, pos_label=1, zero_division=0))
    print("混淆矩阵：")
    print(confusion_matrix(y_test, test_pred))
    print("预测结果：", test_pred)
```

`texts = [...]` 那里把 24 条评论原样粘进去。

## 三、这段代码里的三个选择

**1. 逻辑回归为什么用 TF-IDF？** 之前我们一直是 TF-IDF 加逻辑回归，这里保持不变。

**2. 朴素贝叶斯为什么用 CountVectorizer？** 上一课说过，`MultinomialNB` 数的是词出现的次数，词频矩阵正好合适。

**3. 为什么用同一份训练集和测试集？** 这样比出来的差别才来自模型，而不是来自数据划分。

不过要清楚：两个模型的文本表示也不一样。所以今天比的是**两套完整的方案**（TF-IDF + 逻辑回归、词频 + 朴素贝叶斯），不是单独比算法本身。

## 四、运行后看什么

| 指标 | 代表什么 |
|---|---|
| 训练准确率 | 对训练数据分得多准 |
| 测试准确率 | 对没见过的数据分得多准 |
| Precision | 预测为好评的评论里，真正好评占多少 |
| Recall | 所有真正的好评里，被找出来多少 |
| F1 | Precision 和 Recall 的综合 |

混淆矩阵还是按这个顺序读：

```text
[[TN, FP],
 [FN, TP]]
```

先别急着判断谁更好，把两个模型的完整输出贴出来再说。

## 五、你的结果：两个模型一模一样

```text
========== LogisticRegression ==========
训练准确率： 1.0
测试准确率： 0.16666666666666666
Precision： 0.25
Recall： 0.3333333333333333
F1： 0.2857142857142857
混淆矩阵：
[[0 3]
 [2 1]]
预测结果： [1 0 1 0 1 1]

========== NaiveBayes ==========
训练准确率： 0.9444444444444444
测试准确率： 0.16666666666666666
Precision： 0.25
Recall： 0.3333333333333333
F1： 0.2857142857142857
混淆矩阵：
[[0 3]
 [2 1]]
预测结果： [1 0 1 0 1 1]
```

| 指标 | 逻辑回归 | 朴素贝叶斯 |
|---|---:|---:|
| 训练准确率 | 100% | 94.44% |
| 测试准确率 | 16.67% | 16.67% |
| Precision | 0.25 | 0.25 |
| Recall | 0.3333 | 0.3333 |
| F1 | 0.2857 | 0.2857 |

三个观察：

1. **训练准确率不同。** 逻辑回归 100%，朴素贝叶斯 94.44%。但训练准确率高，不代表在新数据上好。
2. **测试准确率完全相同。** 都是 6 条对 1 条，$1/6=16.67\%$。
3. **混淆矩阵也完全相同。** TN=0、FP=3、FN=2、TP=1：3 条差评全被判成好评，2 条好评被判成差评，只对了 1 条好评。

预测数组都是 `[1 0 1 0 1 1]`，两个模型在这 6 条上犯了**完全相同的错误**。

## 六、逐条比较两个模型

只看整体指标不够，要看每一条评论两个模型各怎么判。在代码最后加上：

```python
print("\n========== 两个模型预测对比 ==========")

lr_pred = models["LogisticRegression"].predict(texts_test)
nb_pred = models["NaiveBayes"].predict(texts_test)

for i in range(len(texts_test)):

    print("\n评论：", texts_test[i])
    print("真实标签：", y_test[i])
    print("逻辑回归预测：", lr_pred[i])
    print("朴素贝叶斯预测：", nb_pred[i])

    if lr_pred[i] != nb_pred[i]:
        print("模型判断不同！")
    else:
        print("模型判断相同")
```

你跑出来 6 条全是「模型判断相同」，整理一下：

| 评论 | 真实 | 两个模型都预测 | 结果 |
|---|---:|---:|---|
| 手机运行速度很慢 | 0 | 1 | 错 |
| 这个产品真的不错 | 1 | 0 | 错 |
| 屏幕显示效果很好 | 1 | 1 | 对 |
| 电池续航特别棒 | 1 | 0 | 错 |
| 拍照效果非常模糊 | 0 | 1 | 错 |
| 屏幕显示效果很差 | 0 | 1 | 错 |

为什么两个思路完全不同的模型，会犯一模一样的错？当时的猜测是「模型没有充分学到『很慢』是负面表达」「没有充分学习『特别棒』这种表达」。

实际情况比「没学好」更简单：**这些词模型根本没见过。** [第 29 课](./lesson29_不要只看准确率.md)查过，「慢」「不错」「棒」「模糊」「很差」都不在训练词表里。`transform()` 遇到词表里没有的词直接忽略，两个模型看到的只剩几个中性词。那就看看这些中性词在 18 条训练数据里出现在哪：

| 评论 | 模型实际看到的词 | 这些词在训练集里 | 判成 |
|---|---|---|---|
| 手机运行速度很慢 | 手机、运行、速度、很 | 「运行」「速度」只出现在好评「手机运行速度很快」 | 好评 |
| 这个产品真的不错 | 这个、产品、真的 | 「产品」「真的」只出现在差评「这个产品真的不好」 | 差评 |
| 屏幕显示效果很好 | 效果、很、好 | 「好」「效果」只出现在好评里，「很」只在差评里出现过一次 | 好评 |
| 电池续航特别棒 | 电池、续航、特别 | 「续航」只出现在差评「电池续航特别差」 | 差评 |
| 拍照效果非常模糊 | 拍照、效果、非常 | 「效果」只出现在好评「拍照效果非常清晰」 | 好评 |
| 屏幕显示效果很差 | 效果 | 只剩一个「效果」，偏好评 | 好评 |

这说明：**模型是在根据「这句话和哪条训练评论长得像」来判断，而不是根据好坏的意思。** 「手机运行速度很慢」去掉「慢」以后，和「手机运行速度很快」几乎一样，于是被判成好评。两个模型看到的是同一批词，结论当然一样。

还要记住一件事：**结果相同不代表模型相同。** 逻辑回归学的是权重，朴素贝叶斯学的是概率，只是在这 6 条上恰好判得一样。不能凭这 6 条就说两个模型效果一样。

## 七、用交叉验证比较两个模型

6 条测试数据太少。第 33 课学过 `StratifiedKFold` 和 `cross_val_score`，现在把它们用到两个模型上：

```python
from sklearn.model_selection import StratifiedKFold, cross_val_score

print("\n========== 交叉验证比较 ==========")

cv = StratifiedKFold(
    n_splits=5,
    shuffle=True,
    random_state=42
)

for name, model in models.items():

    scores = cross_val_score(
        model,
        texts_train,
        y_train,
        cv=cv,
        scoring="accuracy"
    )

    print("\n模型：", name)
    print("每折准确率：", np.round(scores, 4))
    print("平均准确率：", round(scores.mean(), 4))
    print("标准差：", round(scores.std(), 4))
```

为什么用 `texts_train`，不用全部 `texts`？因为最初那 6 条测试数据要留到最后，选模型的时候不能提前用它。

你的结果：

```text
模型： LogisticRegression
每折准确率： [0.25   0.5    0.     0.     0.3333]
平均准确率： 0.2167
标准差： 0.1944

模型： NaiveBayes
每折准确率： [0.25 0.5  0.   0.   0.  ]
平均准确率： 0.15
标准差： 0.2
```

| | 逻辑回归 | 朴素贝叶斯 |
|---|---:|---:|
| 平均准确率 | 21.67% | 15.00% |
| 标准差 | 19.44% | 20.00% |

逻辑回归高 6.67 个百分点。差别全在第 5 折：逻辑回归 33.33%，朴素贝叶斯 0%。

两个标准差都接近 20 个百分点，说明结果对数据划分很敏感。原因还是数据太少：每折验证只有 3 到 4 条，3 条的那一折，对 1 条是 33.33%，对 0 条就是 0%。**标准差不是准确率，是各折准确率波动有多大。**

### 能不能说逻辑回归更好？

可以说：在这 24 条评论、这两套特征、这组参数和这 5 折划分下，逻辑回归的平均准确率更高。

但不能说它在实际业务里一定更好。两个原因：样本太少，结果不稳定；两个模型用的特征也不同，比的是两套方案。

再往下看一层。两个模型用的是**同一个** `cv`，5 折切得一模一样，等于参加了同样的 5 场考试。那就一折一折地比：

| 折 | 1 | 2 | 3 | 4 | 5 |
|---|---:|---:|---:|---:|---:|
| 逻辑回归 − 朴素贝叶斯 | 0 | 0 | 0 | 0 | 0.3333 |

前 4 折一模一样，只有第 5 折不同。第 5 折的验证集只有 3 条，那 6.67 个百分点的差距，就是**一条评论**判对判错的差别。再用第 33 课的规则：平均分差 0.0667，比标准差 0.19 小得多，不能说哪个更好。

这种一折一折比的方法叫**成对比较**。记住：**比较两个模型，要让它们用同一组折，然后看每一折的差值。**

<details>
<summary>实测细节：第 5 折那一条是谁</summary>

我把 5 折的验证集和两个模型的预测都打了出来。第 5 折的 3 条是：

| 评论 | 真实 | 逻辑回归 | 朴素贝叶斯 |
|---|---:|---:|---:|
| 电池一点都不耐用 | 0 | 0 | 1 |
| 手机运行速度很快 | 1 | 0 | 0 |
| 手机外观很漂亮 | 1 | 0 | 0 |

逻辑回归只多对了「电池一点都不耐用」这一条。其余 4 折，两个模型对每一条的预测完全相同。另外，这份训练集好评差评各 9 条，全部猜同一类就有 50%，两个模型的平均分都在这条基线下面。

</details>

## 八、小测

**1.** 根据交叉验证结果，哪个模型的平均准确率更高？

- A. 逻辑回归（21.67%）
- B. 朴素贝叶斯（15%）

**2.** 两个模型的交叉验证标准差都比较大，说明什么？

- A. 模型一定发生了过拟合
- B. 不同折的评估结果波动较大
- C. 模型训练失败

**3.** 为什么不能直接断定逻辑回归在实际业务中一定优于朴素贝叶斯？

- A. 逻辑回归不能处理中文
- B. 样本太少，实验结果不稳定
- C. 朴素贝叶斯不能用于文本分类

**4.** 以后收集了 10 万条手机评论，重新训练这两个模型，可能出现什么情况？

- A. 两个模型一定得到完全相同的预测结果
- B. 两个模型可能产生不同的预测结果，表现也可能不同
- C. 朴素贝叶斯一定比逻辑回归准确

**5.** 如果交叉验证发现逻辑回归平均 0.65、朴素贝叶斯平均 0.75，可以得出什么结论？

- A. 朴素贝叶斯在任何文本分类任务中都更好
- B. 在当前数据和实验设置下，朴素贝叶斯表现更好
- C. 逻辑回归已经没有价值

<details>
<summary>答案</summary>

1. A。
2. B。标准差衡量的是各折之间的离散程度。
3. B。
4. B。数据多了，两个算法学到的规律可能不同，但数据多不保证某个算法一定胜出。
5. B。结论只在当前数据、当前设置下成立，不能推广到所有任务。如果两个平均分的差距比标准差还小，连 B 都要打个问号。

</details>

## 讲评（11-20）

这一课你一个上午就做完了。

开头那道公平比较的题你选了 **A**，对。

接着交了三次输出：第一次是两个模型的指标，第二次加了逐条对比，第三次加了交叉验证。三次都跑通了，结果就是上面第五到第七部分的那几段。

第三次你把交叉验证写进了一个新文件 `course_35_extend.py`，用 `from nlp.course35.course_35 import models, texts_train, y_train` 复用前面的模型和数据，这个思路很好，不用把代码复制一遍。不过你应该注意到了，输出里前面的指标和逐条对比又打印了一遍。原因是 `import` 一个模块时，Python 会把这个模块顶层的代码从头执行一遍。想只导入不执行，就把 `course_35.py` 里训练和打印的部分放进 `if __name__ == "__main__":` 下面，这是 Python 基础 [Day 10](../../ai/1_Python基础/day10_模块拆分与程序入口.md) 讲过的程序入口。

最后的小测你交的是 **1A、2B、3B**，全对。第 4、5 题是课中间的思考题，对话里没有留下答案。

这一课最值得带走的是两个方法：**逐条看错误案例**，和**用同一组折做成对比较**。前一个让你看清两个模型为什么犯一样的错，后一个让你看清 6.67 个百分点的差距到底有多大。
