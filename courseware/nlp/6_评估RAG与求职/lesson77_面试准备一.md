---
kind: lesson
outline: [2, 2]
uses: ["Precision","Recall","阈值"]
---

# 第 77 课：面试准备（一）

先练一题能从数字推导的评估问题，再把结论连到业务成本。

## 一、概念

Precision 的分母是预测为正的样本，Recall 的分母是真实为正的样本。降低阈值通常会把更多样本判成正类，Recall 在同一分数集合上不会下降，Precision 则需要按实际排序判断。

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

## 三、今天的作业

每题限时两分钟，回答数据泄漏、样本不平衡、正则化、阈值和交叉验证各一题。用一个课程实验举例，每题写一个可核验的代码或数字反例。

## 四、小测

**模型降低阈值后 Recall 上升，Precision 一定下降吗？**

<details>
<summary>答案</summary>

不一定。新增预测中正样本占比可能高过原 Precision。需要观察实际计数。

</details>

<!-- 讲评：交作业后追加 -->
