---
kind: lesson
outline: [2, 2]
time: 60 分钟
uses: [项目目录, joblib 保存模型, pickle 与自定义函数, 批量预测, 未登录词]
record:
  - text: 当时的代码 course36/（第 37 课又改过）
    link: https://github.com/syjlpineapple/ai-learning/tree/main/nlp/course36
---

# 第 36 课：构建完整的中文文本分类项目

到上一课为止，你每次都是写一个脚本：训练、评估、打印，跑完就结束了。模型训练好了，下次想用，还得从头再训一遍。

今天把前面学过的东西整合成一个小项目：训练一次，把模型存下来；以后随时加载，输入一条新评论就能出结果。

## 一、今天的目标

```text
输入一条中文评论，比如「这个手机电池续航特别好」
   ↓
jieba 分词
   ↓
文本向量化：TF-IDF（给逻辑回归） / CountVectorizer（给朴素贝叶斯）
   ↓
两个模型分别预测
   ↓
输出：好评 / 差评，以及好评概率
```

## 二、建立项目目录

```text
course36/
├── data/
│   ├── __init__.py
│   └── comments.py
├── models/
├── train.py
├── predict.py
└── README.md
```

| 文件 | 用途 |
|---|---|
| `data/comments.py` | 放训练数据 |
| `train.py` | 训练和评估模型，并保存 |
| `predict.py` | 加载模型，预测新评论 |
| `models/` | 存训练好的模型文件 |
| `README.md` | 项目说明 |

为什么要拆开？训练很慢，而且只需要做一次；预测要做很多次，而且要快。把两件事分到两个文件里，预测的时候就不用再训练了。

## 三、第一步：准备数据

新建 `data/comments.py`，把那 24 条评论放进去：

```python
texts = [
    "这个手机非常好用",
    "手机质量非常好",
    # ……其余 22 条和前几课一样
    "这个产品真的不好"
]

labels = [1] * 12 + [0] * 12
```

`1` 是好评，`0` 是差评。`texts` 是原始文本，`labels` 是对应的正确答案。

`data` 文件夹里放一个空的 `__init__.py`，这样 `train.py` 才能用 `from data.comments import texts, labels` 导入。

## 四、第二步：训练代码

新建 `train.py`。向量化和模型都装进 `Pipeline`，第 33 课说过，这样交叉验证时每一折都只用自己的训练部分学词表，不会泄漏。

```python
import jieba
import joblib

from sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_score
from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import TfidfVectorizer, CountVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import MultinomialNB
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix

from data.comments import texts, labels


def chinese_tokenizer(text):
    return jieba.lcut(text)


# 划分训练集和测试集
texts_train, texts_test, y_train, y_test = train_test_split(
    texts,
    labels,
    test_size=0.25,
    random_state=42,
    stratify=labels
)

# 定义两个完整模型
models = {
    "LogisticRegression": Pipeline([
        ("tfidf", TfidfVectorizer(tokenizer=chinese_tokenizer, token_pattern=None)),
        ("model", LogisticRegression(C=1, max_iter=1000))
    ]),
    "NaiveBayes": Pipeline([
        ("count", CountVectorizer(tokenizer=chinese_tokenizer, token_pattern=None)),
        ("model", MultinomialNB(alpha=1.0))
    ])
}

# 交叉验证
cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

for name, model in models.items():
    scores = cross_val_score(model, texts_train, y_train, cv=cv, scoring="accuracy")
    print("\n模型：", name)
    print("交叉验证平均准确率：", scores.mean())
    print("交叉验证标准差：", scores.std())

# 训练最终模型并测试
for name, model in models.items():
    model.fit(texts_train, y_train)
    predictions = model.predict(texts_test)

    print("\n==========", name, "==========")
    print("测试集准确率：", accuracy_score(y_test, predictions))
    print("混淆矩阵：")
    print(confusion_matrix(y_test, predictions))
    print("分类报告：")
    print(classification_report(y_test, predictions, zero_division=0))

    # 保存训练好的模型
    joblib.dump(model, f"models/{name}.pkl")
```

新东西只有最后一行：`joblib.dump(model, "models/xxx.pkl")` 把整个 `Pipeline` 存成一个文件。存进去的不只是模型权重，**TF-IDF 学到的词表和 IDF 也在里面**。预测新评论时不能重新 `fit`，要用训练时学到的那套转换规则，所以要把向量化和模型一起存。

运行前确认两件事：装了 `joblib`（装 scikit-learn 时会一起装上）；`models` 文件夹已经建好。

## 五、你的训练结果

```text
模型： Logisticregression
交叉验证平均准确率： 0.21666666666666665
交叉验证标准差： 0.19436506316151

模型： NaiveBayes
交叉验证平均准确率： 0.15
交叉验证标准差： 0.19999999999999998

========== Logisticregression ==========
测试集准确率： 0.16666666666666666
混淆矩阵：
[[0 3]
 [2 1]]
...

========== NaiveBayes ==========
测试集准确率： 0.16666666666666666
混淆矩阵：
[[0 3]
 [2 1]]
...
```

和第 35 课完全一致：交叉验证逻辑回归 21.67%、朴素贝叶斯 15%，测试集都是 16.67%。数据、划分、参数都没变，结果就该一样。**能复现，说明项目流程搭对了。**

## 六、第三步：预测程序

新建 `predict.py`：

```python
import joblib

# 加载训练好的模型
lr_model = joblib.load("models/LogisticRegression.pkl")
nb_model = joblib.load("models/NaiveBayes.pkl")

while True:

    text = input("\n请输入一条商品评论（输入 exit 退出）：")

    if text.lower() == "exit":
        break

    # 逻辑回归预测
    lr_pred = lr_model.predict([text])[0]
    lr_prob = lr_model.predict_proba([text])[0]

    # 朴素贝叶斯预测
    nb_pred = nb_model.predict([text])[0]
    nb_prob = nb_model.predict_proba([text])[0]

    lr_result = "好评" if lr_pred == 1 else "差评"
    nb_result = "好评" if nb_pred == 1 else "差评"

    print("\n========== 预测结果 ==========")
    print("逻辑回归：", lr_result)
    print("逻辑回归好评概率：", round(lr_prob[1], 4))
    print("朴素贝叶斯：", nb_result)
    print("朴素贝叶斯好评概率：", round(nb_prob[1], 4))
```

## 七、为什么是 `[text]` 和 `[0]`

这是你当时问的问题，拆成三步看。

### `[text]`：模型要的是「一批」评论

`text` 是一个字符串，一条评论。sklearn 的模型要求输入是**样本的集合**，哪怕只有一条，也要用列表包起来：

| 写法 | 类型 | 含义 |
|---|---|---|
| `text` | 字符串 | 一条评论 |
| `[text]` | 列表 | 只装了一条评论的一批 |

直接传字符串会怎样？我试了一下：

```text
ValueError: Iterable over raw text documents expected, string object received.
```

它说得很清楚：要的是「一串文本」，收到的是「一个字符串」。

一次预测三条也行：

```python
lr_model.predict(["这个手机非常好用", "电池续航特别差", "拍照效果非常清晰"])
```

```text
[1 0 1]
```

### `predict(...)[0]`：从一批结果里取第一个

既然输入是一批，返回的也是一批：

```text
lr_model.predict(["这个手机非常好用"])        →  array([1])
lr_model.predict(["这个手机非常好用"])[0]     →  1
```

只有一条评论，结果数组里也只有一个数，`[0]` 把它取出来。索引从 0 开始。

### `predict_proba(...)[0]`：第一条评论的所有类别概率

`predict_proba` 返回的不是类别，而是每个类别的概率，形状是「几条评论 × 几个类别」：

```text
lr_model.predict_proba(["这个手机非常好用"])        →  array([[0.4168, 0.5832]])
lr_model.predict_proba(["这个手机非常好用"])[0]     →  [0.4168, 0.5832]
lr_model.predict_proba(["这个手机非常好用"])[0][1]  →  0.5832
```

外层 `[0]` 取第一条评论，内层 `[1]` 取类别 1（好评）的概率。为什么类别 1 在第二个位置？因为 `model.classes_` 是 `[0 1]`，概率按这个顺序排。

| 代码 | 含义 |
|---|---|
| `predict([text])[0]` | 第一条评论的预测类别 |
| `predict_proba([text])[0]` | 第一条评论的所有类别概率 |
| `predict_proba([text])[0][1]` | 第一条评论的好评概率 |

## 八、报错：Can't get attribute 'chinese_tokenizer'

第一次运行 `predict.py`，你遇到了这个报错：

```text
Traceback (most recent call last):
  File "nlp\course36\predict.py", line 5, in <module>
    lr_model = joblib.load("models/LogisticRegression.pkl")
  ……（中间几层省略）
AttributeError: Can't get attribute 'chinese_tokenizer' on <module '__main__' from 'nlp\\course36\\predict.py'>
```

问题不在模型，也不是文件坏了，而是**保存模型时，自定义的分词函数没有被真正存进去**。

`joblib.dump` 保存 `Pipeline` 时，碰到 `tokenizer=chinese_tokenizer` 这个函数，它不会把函数的代码存下来，只记下一个地址：「这个函数在哪个模块里，叫什么名字」。你是直接运行 `train.py` 的，直接运行的文件模块名叫 `__main__`（Python 基础 [Day 10](../../ai/1_Python基础/day10_模块拆分与程序入口.md) 讲过），所以记下的地址是 `__main__.chinese_tokenizer`。

加载的时候，Python 按地址去找。可这时直接运行的是 `predict.py`，`__main__` 变成了 `predict.py`，里面没有 `chinese_tokenizer`，于是报错。报错里那句 `on <module '__main__' from '...predict.py'>` 说的就是这件事。

### 解决：把分词函数放进单独的模块

在 `course36/` 下新建 `tokenizer.py`：

```python
import jieba


def chinese_tokenizer(text):
    return jieba.lcut(text)
```

`train.py` 删掉原来的 `def chinese_tokenizer`，改成在顶部导入：

```python
from tokenizer import chinese_tokenizer
```

然后**重新运行一次 `train.py`**。这一步不能省：旧的 `.pkl` 里记的还是 `__main__.chinese_tokenizer`，要重新保存，新文件里记的才是 `tokenizer.chinese_tokenizer`。最后再运行 `predict.py`。

这背后是一条工程原则：**训练和预测必须用同一套处理规则。** 分词函数、词表、IDF、模型参数，训练时是什么，预测时就得是什么。

> 注意：当时还让 `predict.py` 也加一行 `from tokenizer import chinese_tokenizer`。这行可以加，但真正解决问题的是「函数挪进了 `tokenizer` 模块」：加载时 pickle 会按地址**自己去导入** `tokenizer`。你仓库里现在的 `predict.py` 就没有这一行，照样能用。

<details>
<summary>实测细节</summary>

我写了两组最小的例子，各训练一个只有 4 条数据的模型再加载。

函数写在训练脚本里：

```text
分词函数记录的位置： __main__ chinese_tokenizer
AttributeError: Can't get attribute 'chinese_tokenizer' on <module '__main__' from '...load_a.py'>
```

函数放在 `tokenizer.py` 里，加载脚本**不导入** `tokenizer`：

```text
分词函数记录的位置： tokenizer chinese_tokenizer
加载前 tokenizer 已导入？ False
加载后 tokenizer 已导入？ True
[1]
```

加载前没导入，加载后已经导入了，说明是 `joblib.load` 自己导入的。前提是 `tokenizer.py` 在 Python 能找到的路径上，比如和运行的脚本在同一个文件夹。

</details>

## 九、预测新评论

改好以后，你输了 5 条新评论：

```text
手机屏幕很好      逻辑回归：好评 0.5124    朴素贝叶斯：好评 0.5858
手机电池耐用      逻辑回归：好评 0.5252    朴素贝叶斯：好评 0.5137
手机很有质感      逻辑回归：差评 0.4557    朴素贝叶斯：差评 0.401
手机运行速度快    逻辑回归：好评 0.581     朴素贝叶斯：好评 0.8498
手机不卡顿        逻辑回归：好评 0.5342    朴素贝叶斯：好评 0.559
```

（数字是好评概率，从你的输出整理的。）

**整条流程打通了：** 输入评论、分词、向量化、模型计算、输出类别和概率。这就是一个最基础的文本分类系统。

但模型并没有理解中文。「手机很有质感」明明是夸，两个模型都判成了差评。「手机不卡顿」判成好评，看着对了，却不能说明它懂了「不卡顿」。

到底是哪几个词在起作用？当时 GPT 建议在 `predict.py` 里打印分词结果和词表来查。我查了一下，每条评论分词后，还剩哪些词在训练词表里：

| 评论 | 分词 | 词表里剩下的 | 这些词在 18 条训练数据里 |
|---|---|---|---|
| 手机屏幕很好 | 手机 / 屏幕 / 很 / 好 | 手机、很、好 | 「好」只在好评里，「很」只在差评里，抵消了 |
| 手机电池耐用 | 手机电池 / 耐用 | 耐用 | 「耐用」好评、差评各出现 1 次 |
| 手机很有质感 | 手机 / 很 / 有 / 质感 | 手机、很 | 「很」只出现在差评「手机外观很难看」里 |
| 手机运行速度快 | 手机 / 运行 / 速度 / 快 | 手机、运行、速度 | 「运行」「速度」只出现在好评「手机运行速度很快」里 |
| 手机不卡顿 | 手机 / 不卡顿 | 手机 | 「手机」在好评里 5 次、差评里 4 次 |

一条一条看就清楚了：

- 「质感」不在词表里，被忽略了。剩下的「很」在训练集里只出现在一条差评里，于是把整句拉向差评。
- 「手机不卡顿」被 jieba 切成了「不卡顿」一个词，词表里没有，只剩「手机」。「手机」在好评里稍微多一次，所以好评概率略高于 0.5。**它判对了，但是蒙的。**
- 「手机运行速度快」里的「快」不在词表里（训练集只有「很快」），靠「运行」「速度」判成好评，朴素贝叶斯给到 0.8498。
- 「手机电池耐用」被切成了「手机电池」和「耐用」，「手机电池」不在词表里。

这说明：**概率更高，不代表更准。** 朴素贝叶斯给「手机运行速度快」84.98%，只是因为「运行」「速度」恰好只出现在好评里。另外逻辑回归的 5 个概率全在 0.45 到 0.59 之间，几乎都在抛硬币。

## 十、今天的作业

1. 按第二部分建好目录，完成 `data/comments.py`、`train.py`，运行并保存两个模型
2. 完成 `predict.py`，自己输入几条新评论
3. 想一想这三个问题：
   - 两个模型能不能对一条新评论做预测？
   - 逻辑回归给出好评概率 0.85，意味着什么？
   - 两个模型对同一条评论判断不同，怎么知道哪个更可靠？

## 十一、小测

**1.** 已知：

```python
result = [1, 0, 1]
prob = [
    [0.2, 0.8],
    [0.9, 0.1],
    [0.4, 0.6]
]
```

`result[0]`、`prob[1]`、`prob[2][1]` 分别是什么？

**2.** 为什么模型把「手机很有质感」预测成差评？

- A. 模型真正理解了「质感」是负面词
- B. 训练数据太少，模型没有学过这个表达
- C. jieba 不能处理中文

**3.** 朴素贝叶斯给出 84.98% 的好评概率，是否一定比逻辑回归更准确？

- A. 是
- B. 不是，需要用独立的数据验证

**4.** 训练词表里没有的词，TF-IDF 通常怎么处理？

- A. 自动新增一列
- B. 忽略这个词，不产生对应特征
- C. 直接报错

<details>
<summary>答案</summary>

1. `result[0]` 是 `1`；`prob[1]` 是第二条评论的两个类别概率 `[0.9, 0.1]`；`prob[2][1]` 先取第三条 `[0.4, 0.6]`，再取索引 1，是 `0.6`。
2. B。「质感」根本不在词表里，模型能看到的只剩「手机」和「很」。
3. B。
4. B。`transform()` 只用训练时建好的词表，不会为新词加列。

三个思考题的参考：能预测；0.85 是模型根据训练数据给的估计，不是「有 85% 的把握一定对」；判断谁更可靠，要看它们在足够多的独立测试数据上的表现，而不是看哪个给的概率高。

</details>

## 讲评（11-23）

11-20 讲完这一课，你 11-23 下午才交，一口气把整个项目跑通了。

**train.py** 的输出和第 35 课一模一样，说明搬进项目以后流程没有走样。输出里模型名是 `Logisticregression`（r 小写），说明你字典里的键少按了一下 Shift，保存出来的文件就叫 `Logisticregression.pkl`。`predict.py` 加载的是 `LogisticRegression.pkl`，在 Windows 上照样能加载，因为 Windows 的文件名不区分大小写，我实测过。但换到 Linux 服务器上就会报找不到文件，名字最好统一。

接着你问了 `[text]` 和 `[0]` 是什么意思，第七部分就是那次的解释。这个问题问得好，以后几乎所有 sklearn 的预测代码都是这个写法。

然后 `predict.py` 报了 `Can't get attribute 'chinese_tokenizer'`。你按建议把分词函数挪进 `tokenizer.py`、重新训练，第二次就跑通了，还自己编了 5 条训练集里没有的评论去试。挑的评论很有意思：「质感」「不卡顿」都是训练集里没有的说法，正好把模型「不懂语义、只认见过的词」暴露了出来。

第十部分那三个思考题和小测，对话里没有留下你的答案。

到这里，你已经走完了一个传统机器学习文本分类项目的全流程：准备数据、分词、向量化、训练、交叉验证、测试、保存、加载、预测新数据。接下来要解决的，就是第九部分暴露出的那个问题：模型只认识见过的词。
