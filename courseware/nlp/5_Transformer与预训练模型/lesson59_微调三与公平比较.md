---
kind: lesson
outline: [2, 2]
time: 60 分钟
uses: [manifest, train/validation/test, Macro F1, TF-IDF, BGE, 公平比较]
---

# 第 59 课：微调（三）与公平比较

模型比较不是把以前课文里看上去最高的分数摆在一起。本课把第 45、46、48 课的模型、TF-IDF 和冻结 BGE 都放回**第 57 课固定 manifest**，只在相同的 train 与 validation 成员上实际重跑；随后用 validation 选择端到端 BGE 的定稿 checkpoint。固定 test 在本课全过程不参与任何选择。

> 理论参考：[scikit-learn 的模型评估指南](https://scikit-learn.org/stable/modules/model_evaluation.html) 与 [Hugging Face 文本分类指南](https://huggingface.co/docs/transformers/tasks/sequence_classification)。本页结合本机实验结果编写。

## 一、公平协议：先固定什么，后比较什么

第 45、46、48 课中的历史示例采用过 `random_state=42` 的旧切分，并且当时已读取过其中的 test。那批数值与第 57 课 manifest 的成员不同，**不能**与本课的结果并列并声称模型优劣来自架构。

本次比较的统一协议如下：

| 项目 | 固定值 |
|---|---|
| 原始数据 | `nlp/data/waimai_10k.csv`，SHA-256：`b8b5c11c00b51578d35937fca56e03a126b45381f1ea4b22893237cb377a26fe` |
| 成员清单 | `lesson57_split_manifest_seed20261207.csv`，SHA-256：`ebcb6da432bbf06bef712ff5d5b58f6712d883937c300e64abc6b4a40b6b9999` |
| 随机种子 | `20261207` |
| 训练集 | 8,390 条，标签 0/1 为 5,590 / 2,800 |
| 验证集 | 1,199 条，标签 0/1 为 799 / 400 |
| 开发指标 | Accuracy、Macro F1、每类 Precision / Recall / F1、混淆矩阵 |
| 测试集 | 2,398 条；本课比较时不读取、不计算指标 |

这里的“公平”只指**数据成员和评估规则一致**。TF-IDF 使用分词特征，字模型使用自建字符词表，BGE 使用预训练 WordPiece tokenizer；它们的表示并不相同。因此结论应写成“在这份 manifest 的 validation 上，某方案表现更好”，而不是“某种模型永远更强”。

## 二、实际重跑的基线结果

以下五项都在同一份 train 8,390 条上重新训练，并在同一份 validation 1,199 条评估。表中的数字来自本机 `baseline_comparison.json`，而非复制旧课的历史分数。

| 模型 | 训练输入与关键设置 | Accuracy | Macro F1 | 混淆矩阵 `[[TN, FP], [FN, TP]]` |
|---|---|---:|---:|---|
| TF-IDF + LogisticRegression | `jieba.lcut`，3,000 特征，`class_weight="balanced"` | 0.888240 | 0.874788 | `[[729, 70], [64, 336]]` |
| TF-IDF + 两层 MLP（第 45 课结构） | 3,000 特征，隐藏层 64 | 0.885738 | 0.869052 | `[[745, 54], [83, 317]]` |
| 字符 Embedding + 掩码平均池化（第 46 课结构） | 训练集词表，长度 50，维度 32 | 0.885738 | 0.866810 | `[[757, 42], [95, 305]]` |
| 字符 Embedding + LSTM（第 48 课结构） | 训练集词表，长度 50，Embedding 32，hidden 64 | 0.887406 | 0.870964 | `[[746, 53], [82, 318]]` |
| 冻结 BGE `[CLS]` + LogisticRegression | 本地 BGE 快照，长度 128，`class_weight="balanced"` | 0.874062 | 0.860648 | `[[710, 89], [62, 338]]` |

该表只回答“在统一 validation 上，各个**已实际重跑的基线**表现如何”。它没有包含不同数据切分的旧实验，也没有把 test 分数混进来。

## 三、结果解释：先看少数类，再看总分

数据中标签 1 只占约三分之一。若只报 Accuracy，模型可以偏向标签 0 而掩盖标签 1 的漏判，因此本课以 Macro F1 作为主要比较指标。

- **TF-IDF + LogisticRegression** 的 Macro F1 为 `0.874788`，是这五个基线中的最高值。标签 1 的 Recall 为 `0.8400`，说明它在这份短评论数据上仍是很强且成本低的方案。
- **两层 MLP、平均池化和 LSTM** 的 Accuracy 接近 TF-IDF，但标签 1 的 Recall 分别为 `0.7925`、`0.7625`、`0.7950`。在这组固定设置下，它们没有超过 TF-IDF 逻辑回归；这不是说神经网络无效，而是输入表示、容量、轮数和超参数都仍可影响结论。
- **冻结 BGE** 的标签 1 Recall 为 `0.8450`，高于多数从头训练的字符模型，但 FP 达到 89 条，Macro F1 为 `0.860648`。预训练表示本身不能保证它在一个新任务上优于词频特征分类器。

“更高的 Macro F1”也不能直接变成产品决策。若业务更怕漏掉标签 1，应审查 FN；若更怕误报，应审查 FP。阈值、标签语义与错误案例将在后续评估阶段单独处理，不能在 test 结果出来后回头调整。

## 四、端到端 BGE：只用 train/validation 定稿

冻结 BGE 只训练了外部逻辑回归。要让 Encoder 适应分类任务，本次把本地 `BAAI/bge-small-zh-v1.5` 快照接为两类 `AutoModelForSequenceClassification`，并进行端到端微调。

```text
加载：local_files_only=True
训练成员：manifest 的 train 8,390 条
验证成员：manifest 的 validation 1,199 条
max_length：64，动态补齐
batch size：4
学习率：2e-5
类别权重：按 train 标签计数的反频率计算
决策：argmax(logits)
选择指标：validation Macro F1
```

本机 CPU 已完整跑完一次 train epoch。对验证集评估后，冻结 checkpoint 的结果为：

| 指标 | 结果 |
|---|---:|
| Accuracy | 0.904921 |
| Macro F1 | 0.890962 |
| 标签 0 F1 | 0.929975 |
| 标签 1 F1 | 0.851948 |
| 混淆矩阵 | `[[757, 42], [72, 328]]` |

它比本次重跑的最佳基线高 `0.016174` 个 Macro F1。这个差异只支持“在当前数据版本、manifest 和这套设置下，定稿 BGE 优于这些重跑基线”。它不证明任何未来数据上的必然优势，也不排除 7 条重复评论或标签边界对结果的影响。

## 五、测试前冻结清单

在读取 test 前，已经将下面内容固定到 TEMP checkpoint 的 `inference_contract.json`：

- BGE 快照、二分类模型结构和 tokenizer；
- 标签映射、`max_length=64`、动态补齐、截断与 `argmax(logits)`；
- seed、学习率、batch size、原始 CSV 与 manifest 的 SHA-256；
- validation Macro F1 为选择指标；
- “固定 test 只可评估一次”的策略。

因此，下一课可以报告一次 test 结果，但不能根据它改学习率、长度、阈值、tokenizer 或 checkpoint。需要改变任何一个冻结项时，应回到 validation 阶段，并准备新的独立测试集。

## 六、总结

公平比较首先要让样本成员相同。旧切分的历史分数可以帮助学习，不能充当本课的比较证据。统一 manifest 重跑后，TF-IDF 逻辑回归仍是强基线；端到端 BGE 在 validation Macro F1 上达到 `0.890962`，因此被固定为下一课唯一允许访问 test 的模型。

## 七、小测

**1.** 为什么不能把第 45 课 `random_state=42` 的 test Accuracy 与本课的 validation Macro F1 排在同一张“模型排行榜”里？

<details><summary>答案</summary>

它们既不是同一批样本，也不是同一指标，旧实验还已经读取过 test。分数差异可能来自数据成员或指标，而非模型本身。

</details>

**2.** 冻结 BGE 的标签 1 Recall 高于 LSTM，但 Macro F1 更低，可能发生吗？

<details><summary>答案</summary>

可以。Macro F1 同时受两类的 Precision 和 Recall 影响。冻结 BGE 的 FP 更多，会降低标签 0 的 F1，也可能拉低总体 Macro F1。

</details>

## 八、课后练习与参考答案

1. 在不读取 test 的前提下，为上述五个基线各记录训练时长、峰值内存和参数量。解释为什么这些成本指标不应替代 Macro F1。
2. 从 validation 的 FN 中抽样 20 条，按“标签噪声、文本太短、混合情感、模型缺词、其他”分类。不要据此直接改动 test 或重写标签。

<details><summary>参考答案</summary>

1. 成本决定是否适合本机或线上部署，Macro F1 衡量固定任务上的预测质量，两者必须分别报告。\n2. 保留抽样规则和每条判断依据；如果形成新的清洗规则，应版本化数据、重新切分或另留独立测试集，不能在原 test 上反复试。

</details>
