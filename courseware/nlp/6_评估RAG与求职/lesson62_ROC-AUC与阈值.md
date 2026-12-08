# 第 62 课：ROC-AUC 与阈值

分类器先产生分数，再把分数变成类别。阈值决定“什么时候判为 1”，而 ROC-AUC 衡量不同阈值下排序能力。本课所有数值均是**验证集**结果，不是新的 test 结论。

## 一、理论：分数、阈值与排序

二分类模型通常输出类别 1 的概率或分数 $s(x)$。给定阈值 $t$，规则是：

$$
\hat y = \begin{cases}
1,& s(x) \ge t \\
0,& s(x) < t
\end{cases}
$$

- 阈值降低，更多样本被判为 1：类别 1 Recall 往往升高，FP 也往往增多。
- 阈值升高，判为 1 的样本变少：类别 1 Precision 可能升高，FN 往往增多。
- **ROC 曲线**画出不同阈值的 TPR 与 FPR；AUC 是随机抽一对正负样本时，正样本分数更高的概率近似量。
- 类别不平衡时，**PR 曲线与 AP（常被称为 PR-AUC）**更直接反映少数类 Precision/Recall 的拉扯。

AUC 不替你选业务阈值。两个模型可能 AUC 相近，却在你关心的低误报或低漏报区间表现不同。

## 二、原理：阈值只能在开发数据上选择

本课加载第 60 课已冻结 checkpoint，保持 tokenizer、`max_length=64` 和权重不变，只对 validation 1,199 条逐批推理。导出的逐行文件只含 `row_id`、真实标签、两个 logits、两个 softmax 概率和 argmax 预测；不导出评论文本：

```text
%LOCALAPPDATA%\Temp\lesson61_65_evaluation_20260330\validation_logits_probabilities.csv
```

对类别 1 的概率扫描 `0.05` 到 `0.95`、步长 `0.01`。扫描本身也是开发决策，因此即使选到更好的阈值，也只能称为“validation 候选阈值”。改动决策规则后，旧 test 结果不适用于新规则。

```python
for threshold in np.arange(0.05, 0.951, 0.01):
    prediction = (probability_label_1 >= threshold).astype(int)
    record(threshold, macro_f1(y_validation, prediction))
```

## 三、真实运行：冻结 checkpoint 的 validation 曲线

以下指标来自 validation，固定 test 的文本、标签、预测和指标均未读取：

| 决策或曲线 | validation 结果 |
|---|---:|
| argmax Accuracy | 0.904921 |
| argmax Macro F1 | 0.890962 |
| ROC-AUC | 0.957372 |
| AP（PR-AUC） | 0.927527 |
| argmax 混淆矩阵 `[[TN, FP], [FN, TP]]` | `[[757, 42], [72, 328]]` |
| 阈值扫描的最高 Macro F1 | 0.893021 |
| 对应候选阈值 | 0.49 |
| 该阈值的类别 1 Precision / Recall | 0.887097 / 0.825000 |

`0.49` 相比 argmax 的变化很小，Macro F1 增加约 `0.002059`。这不足以证明它在未来数据上更好，也不足以替换已报告的历史 test 决策规则。课程中应把它视为“下一轮开发可复验的 validation 假设”。

完整扫描在 `validation_threshold_scan.csv`，汇总在 `frozen_checkpoint_validation_report.json`。

## 四、真实场景：漏判和误判的成本不同

假设类别 1 是需要人工优先处理的评价。若漏掉类别 1 的成本高，可考虑较低阈值，再让人工处理更多 FP；若人工队列容量有限，可提高阈值，减少误报。选择时需要业务方提供：

- 一条 FN 和一条 FP 各造成什么损失；
- 每天可处理多少条预测为 1 的样本；
- 置信度是否需要校准，及上线后怎样监控漂移。

没有这些成本信息时，“验证集 Macro F1 最大”的阈值只是一个通用默认选择，不是业务最优选择。

## 五、边界

1. softmax 概率是模型分数，不自动等于真实事件概率；需要时应在开发数据上另做校准。
2. ROC-AUC 对整体排序有用，但不展示某一业务阈值的 Precision。
3. 反复查看同一 validation 并微调阈值也会过拟合 validation，应限制候选数并保留实验记录。
4. 本课不对固定 test 产生新的 ROC、PR、阈值或结论。

## 六、总结

模型输出的概率让阈值可调，ROC-AUC 与 AP 让我们观察阈值之外的排序质量。本机冻结 checkpoint 在 validation 上的 ROC-AUC 为 `0.957372`，扫描得到 `0.49` 的候选阈值；这只是一项 validation 开发记录，不能倒灌到已使用过的 test。

## 七、小测

**1.** ROC-AUC 很高，能否直接推出阈值 `0.5` 最好？

<details><summary>答案</summary>

不能。AUC 衡量跨阈值的排序能力；`0.5` 是否合适取决于分数校准、类别比例和 FP/FN 的业务成本。

</details>

**2.** 为什么选择了 `0.49` 后不能把历史 test 分数改成“新阈值的 test 分数”？

<details><summary>答案</summary>

新阈值是由 validation 选择出的新决策规则。历史 test 已按旧冻结规则使用过，重新运行会把 test 变成调参反馈。

</details>

## 八、作业

1. 用 validation 的逐行概率画 ROC 和 PR 曲线，标出阈值 `0.49` 与 `0.50`，图上明确写“validation only”。
2. 为一个人工审核场景写出 FP/FN 成本表，并据此说明应如何选择阈值区间。
3. 设计一个上线后阈值监控表，至少包含预测为 1 的比例、人工复核精度、延迟和数据漂移指标。