---
kind: lesson
outline: [2, 2]
time: 55 分钟
uses: [Precision, Recall, 阈值, Macro F1, 数据泄漏, 交叉验证]
---

# 第 77 课：面试准备（一）

先练一题能从数字推导的评估问题，再把结论连到业务成本。

本课练三种常见追问。先报模型接收了什么、用哪份数据测，再用计数或反例回答。当结论依赖误判成本或数据比例时，把这两个条件一起讲出来。

## 一、概念

Precision 的分母是预测为正的样本，Recall 的分母是真实为正的样本。降低阈值通常会把更多样本判成正类，Recall 在同一分数集合上不会下降，Precision 则需要按实际排序判断。

### 从 4 个计数开始

这里先规定正类为“需要处理的差评”。在阈值 0.8 时，原例中只有 0.9 被判正，`TP=1、FP=0、FN=1、TN=2`。在阈值 0.4 时，0.9、0.7、0.4 都判正，`TP=2、FP=1、FN=0、TN=1`。漏判和误报的单位成本不同，会影响选择。

## 二、演示

```python
scores = [0.9, 0.7, 0.4, 0.3]
labels = [1, 0, 1, 0]
for threshold in (0.8, 0.4):
    predicted = [i for i, score in enumerate(scores) if score >= threshold]
    tp = sum(labels[i] for i in predicted)
    print(f"{threshold:.1f}: Precision={tp / len(predicted):.2f}, Recall={tp / sum(labels):.2f}")
```

```text
0.8: Precision=1.00, Recall=0.50
0.4: Precision=0.67, Recall=1.00
```

先报混淆计数再给指标。阈值应在验证集上按漏判与误判代价选择。

### 追问一，为什么提交的阈值是 0.4？

现在用六条固定验证样例，假定漏掉一个差评的成本是 4，误报一个的成本是 1。对阈值正好相等的样本按正类处理。

```python
rows = [(0.9, 1), (0.8, 0), (0.7, 1), (0.6, 0), (0.4, 1), (0.1, 0)]
for threshold in (0.8, 0.6, 0.4):
    fp = sum(score >= threshold and label == 0 for score, label in rows)
    fn = sum(score < threshold and label == 1 for score, label in rows)
    print(f"{threshold:.1f}: FP={fp} FN={fn} cost={fp + 4 * fn}")
```

```text
0.8: FP=1 FN=2 cost=9
0.6: FP=2 FN=1 cost=6
0.4: FP=2 FN=0 cost=2
```

回答时说“在这份验证集和上述代价下，0.4 在三个备选值中代价最低”。定稿后用保持独立的 test 报告最终表现。面试官若改了代价，你可以用同一张计数表重新计算。

### 追问二，为什么 Accuracy 很高仍会被判为失败？

100 条评论中只有 5 条需要处理。全预测为普通评论，Accuracy 是 95%，真正需要处理的 5 条都没发现，正类 Recall 是 0。按 `zero_division=0` 计算两类 F1，正类为 0，普通类为 `2×95 / (2×95 + 5) ≈ 0.974`，Macro F1 约 0.487。回答时先说业务中哪类错误重要，再给出基线和每类指标。

### 追问三，交叉验证时词表可以在哪一步 fit？

设某一折训练文本只有 `"fast delivery"` 与 `"cold meal"`，验证文本含 `"new voucher"`。若在全体文本上 fit，验证文档已参与词表与 IDF 的学习。正确流程在每一折用训练成员 fit，然后 transform 这一折的验证成员。

```python
from sklearn.feature_extraction.text import TfidfVectorizer

train = ["fast delivery", "cold meal"]
validation = ["new voucher"]
train_only = TfidfVectorizer().fit(train)
fit_all = TfidfVectorizer().fit(train + validation)
print("voucher in vocabulary:", "voucher" in train_only.vocabulary_, "voucher" in fit_all.vocabulary_)
print("validation nonzero:", train_only.transform(validation).nnz, fit_all.transform(validation).nnz)
```

```text
voucher in vocabulary: False True
validation nonzero: 0 2
```

把向量化与分类器放进 Pipeline，再把整条 Pipeline 传给交叉验证，才能对每折单独拟合。分组重复、调参后重复读测试等问题需要另查。[交叉验证课](../2_传统机器学习/lesson33_交叉验证.md) · [训练前切分审计](../5_Transformer与预训练模型/lesson57_2_固定三分切分Manifest.md)

## 三、今天的作业

每题限时两分钟，回答数据泄漏、样本不平衡、正则化、阈值和交叉验证各一题。用一个课程实验举例，每题写一个可核验的代码或数字反例。

交作业时附一张 `TP/FP/FN/TN` 表。额外把 FP 成本调成 4、FN 成本调成 1，重新选阈值并说明并列怎么处理。录音自检用三项标准，是否先界定数据与正类，是否给出一项计数，是否能解释一个失败例。

## 四、小测

**模型降低阈值后 Recall 上升，Precision 一定下降吗？**

<details>
<summary>答案</summary>

不一定。新增预测中正样本占比可能高过原 Precision。需要观察实际计数。

</details>

**普通类占 95% 时，Accuracy 95% 至少说明模型比全猜普通类强吗？**

<details>
<summary>答案</summary>

全猜普通类也有 95%。先与这个基线对照少数类 Recall、每类错误和 Macro F1，再判断增益。

</details>

<!-- 讲评：交作业后追加 -->
