---
kind: lesson
outline: [2, 2]
time: 45 分钟
uses: [CPU 微调, 可行性实验, 实验记录, validation, 保留测试集, 风险评估]
---

# 第 58 课（三）：CPU 微调可行性与最终测试

第 58 课（一）和（二）已经证明：本地 BGE 能在 CPU 上完成一次端到端更新，128 条小样本训练 1 epoch 后能计算 validation 指标，也能保存并重载 checkpoint。本页回答两个更严格的问题：这是否足以称为“可行”，以及现在能否查看固定 test 集。

> 理论参考：[Hugging Face Trainer 训练参数文档](https://huggingface.co/docs/transformers/main_classes/trainer)、[scikit-learn 模型评估指南](https://scikit-learn.org/stable/modules/model_evaluation.html)。本页内容为中文改写。

## 一、理论：可行性、效果和最终结论是三件事

“CPU 能跑”至少有三个层次，不能混为一谈：

| 结论层次 | 需要的证据 | 本课状态 |
|---|---|---|
| 工程链路可行 | 前向、loss、backward、optimizer step、保存和重载都成功 | 已验证 |
| 小样本流程可行 | 固定训练/验证成员、小样本 epoch、可计算 validation 指标 | 已验证 |
| 全量模型有效 | 全 train 训练、以全 validation 决策、方案固定 | 尚未验证 |
| 最终泛化结论 | 完全固定方案后只评估一次 test | 尚未进行 |

所以，本课可以称“CPU 小样本微调链路可行”，不能称“CPU 全量模型已完成”，更不能把 validation 分数写成最终测试成绩。

## 二、原理：时间记录和实验记录为什么同样重要

CPU 训练常见的瓶颈不是单一算子，而是 token 长度、batch 大小、序列补齐、线程数和模型规模的组合。记录 `max_length`、batch size、样本数、epoch 时间、设备与依赖版本后，下一次实验才知道变化来自策略还是环境。

本课固定了这些条件：

```text
模型快照：BAAI/bge-small-zh-v1.5 的本地 snapshot
加载：local_files_only=True
设备：CPU（CUDA=False）
随机种子：20261207
max_length：64
batch size：4
学习率：2e-5
训练规模：固定 manifest 的 train 中分层抽取 128 条
验证规模：固定 manifest 的 validation 中分层抽取 128 条
训练：1 epoch
测试集策略：不读取原 CSV 的 test 行字段，不计算 test 指标
```

固定 manifest 本身包含 train `8,390`、validation `1,199`、test `2,398` 条。小样本从前两者各按原标签比例抽取，分别为 85 条标签 0 与 43 条标签 1；它只用于验证流程，不代替完整划分。

## 三、真实运行结果：CPU 小样本门槛

以下结果来自 2026-12-07 的隔离 test 重跑。Python `3.13.2`，PyTorch `2.15.0+cpu`，Transformers `5.24.0`，NumPy `2.5.5`，Windows 10。manifest SHA-256 是 `ebcb6da432bbf06bef712ff5d5b58f6712d883937c300e64abc6b4a40b6b9999`。

| 检查项 | 真实结果 |
|---|---:|
| 单 batch 形状 | `[4, 54]` |
| 单 batch CrossEntropy loss | 0.7429 |
| 分类头最大绝对参数变化 | `2.0012259483337402e-05` |
| 小样本训练时长（128 条、1 epoch） | 8.66 秒 |
| 端到端总耗时（加载、训练、验证、保存、重载） | 16.17 秒 |
| validation 平均 loss（128 条） | 0.5735 |
| validation Accuracy（128 条） | 0.6797 |
| validation Macro F1（128 条） | 0.4473 |
| checkpoint 重载后 logits | 逐元素完全一致 |

这组结果说明这台没有 NVIDIA GPU 的电脑可以完成小样本端到端 CPU 微调链路。它没有证明更大训练的时间、内存或效果，也没有说明 0/1 标签对应的业务语义。

## 四、谨慎决策：本批不跑全量，也不触碰 test

本批到此停止全量训练，原因不是把小样本结果当失败或成功，而是它只包含 128 条 train 与 128 条 validation，且仅 1 epoch。直接用它选择“最终模型”会把流程可行性和模型效果混在一起。

下一批开始最终测试前必须依次满足以下门槛：

1. 在保持 manifest、快照、标签映射和预处理契约不变的前提下，使用完整 train `8,390` 条训练。
2. 只在完整 validation `1,199` 条上选择训练轮数、早停点、学习率、长度和阈值，并保存最佳 checkpoint。
3. 固定最终 checkpoint 与推理契约，记录完整训练耗时、内存/异常和 validation 指标。
4. 只有上述方案不再改变时，才从固定 test `2,398` 条做一次最终评估；报告指标、混淆矩阵和运行命令，之后不再据此调参。

因此，**本课不提供 test Accuracy、test Macro F1 或任何最终模型结论**。最终测试是下一批的门槛，不是本批可提前完成的步骤。

## 五、实际场景：低成本试验避免什么风险

团队在笔记本上先用小样本确认“数据能喂进模型、loss 能回传、检查点可恢复”，可以在租用 GPU 或排队训练前发现 tokenizer、标签类型和保存契约的问题。但小样本的成绩不能用来承诺线上效果。真正要部署差评预警时，还要根据误报、漏报成本选择阈值，并审查重复文本、标签噪声和时间漂移。

## 六、边界与风险

1. 128 条样本的 Macro F1 `0.4473` 方差很大，不能与第 57-3 的全训练集冻结表示 validation 基线直接比较。
2. `max_length=64` 可能截断长评论；本批没有统计截断比例，完整实验应补充该统计。
3. CPU 小样本耗时不能线性外推为全量耗时。全量训练还受实际序列长度、I/O、线程和内存影响。
4. 从预训练 BGE 初始化二分类模型时，分类头是新初始化的；加载日志中的分类头缺失提示是预期现象，但必须确认 Encoder 权重已正常加载。
5. 本机 checkpoint 及实验脚本在 TEMP，可能被系统清理，且不是可发布模型资产。
6. 固定 test 集仍未用于任何指标计算；若未来为调参多次查看它，本页的最终评估边界就会失效。

## 七、总结

本机 CPU 已通过小样本微调硬门槛：分类头发生更新、1 epoch 可完成、validation 指标可算、checkpoint 重载一致。结果只支持“链路可行”的结论。全量训练与一次性最终测试必须在下一批按固定顺序完成。

## 八、小测

**1.** CPU 上 128 条训练 1 epoch 用时 8.03 秒，能否据此写“全量模型训练只需约若干秒”？

<details><summary>答案</summary>

不能。不同 batch 的实际长度、数据加载、内存压力和线程调度都会改变耗时。可以把小样本耗时作为计划依据，但完整训练必须实际计时并报告。

</details>

**2.** 为什么本页有 validation 指标，却没有 test 指标？

<details><summary>答案</summary>

当前仍在验证 CPU 链路和训练策略，方案尚未由完整 train/validation 固定。此时查看 test 会让测试集参与开发，最终分数会偏乐观。

</details>

## 九、课后练习与参考答案

1. 为下一批全量训练写一张实验记录表，至少包含数据/manifest 哈希、快照、依赖、设备、长度、batch、学习率、每 epoch 耗时、最佳 validation Macro F1 和 checkpoint 路径。
2. 设计一次最终 test 运行的“只运行一次”防护：哪些信息应在运行前冻结，运行后哪些行为禁止？

<details><summary>参考答案</summary>

1. 表格每次实验一行，所有字段与本页的推理契约一致。若任一数据、快照或预处理字段改变，应视为新实验而不是直接比较分数。
2. 先冻结 manifest、模型配置、checkpoint、tokenizer、`max_length`、阈值和评估脚本版本；运行后只能报告结果和错误分析，不能据 test 指标回改这些决策。若必须改动，应回到 validation 阶段并保留新的独立测试集。

</details>
