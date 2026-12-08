---
kind: lesson
outline: [2, 2]
time: 60 分钟
uses: [checkpoint, CLI, inference_contract, test, 混淆矩阵, 复现]
---

# 第 60 课：项目三：Transformer 文本分类

第 59 课已经用 train/validation 冻结端到端 BGE checkpoint。本课不再调参：先写清交付物，再对固定 test 评估**唯一一次**，最后用本地 CLI 做单条或批量预测，并记录怎样复现这次结果。

> 理论参考：[Hugging Face 模型保存与加载文档](https://huggingface.co/docs/transformers/main_classes/model#transformers.PreTrainedModel.save_pretrained) 与 [PyTorch `eval()` 文档](https://docs.pytorch.org/docs/stable/generated/torch.nn.Module.html#torch.nn.Module.eval)。本页的指标来自本机一次性测试运行。

## 一、项目定版：什么已经不能再改

发布目录在本机 TEMP：`%LOCALAPPDATA%\Temp\lesson60_transformer_project\bge_finetuned_best\`。TEMP 便于隔离数据、模型和实验结果，但可能被系统清理；它不是可提交的发布仓库。正式交付前，应迁移到受控的版本化制品库，并遵守数据与模型许可。

以下内容已写入 `inference_contract.json` 并冻结：

| 项目 | 定稿值 |
|---|---|
| 基础快照 | 本地 `BAAI/bge-small-zh-v1.5` snapshot，离线加载 |
| 模型 | `AutoModelForSequenceClassification`，两类分类头 |
| 训练 | manifest 的 train 8,390 条，完整 1 epoch |
| validation | manifest 的 validation 1,199 条；选择 Macro F1 |
| 输入 | `max_length=64`、动态补齐、截断 |
| 优化器设置 | `AdamW`，学习率 `2e-5`，batch size `4`，seed `20261207` |
| 决策规则 | `argmax(logits)` |
| 数据身份 | CSV 与 manifest 的 SHA-256 都写入契约 |
| 测试策略 | 冻结 checkpoint 仅评估固定 test 一次 |

`label_mapping` 保持为 `label_0`、`label_1`，而非擅自写成业务标签。数据审计能看到两种编码的样例，但没有独立的业务标签字典时，推理接口必须保留原始编码含义。

## 二、固定 test 的唯一一次结果

在上述 checkpoint、tokenizer、长度和决策规则完全不变时，已对 manifest 的 test 2,398 条运行一次评估。结果文件会作为 TEMP 的 `test_evaluation.json` 哨兵；运行脚本发现该文件存在即拒绝第二次测试。

| 指标 | 结果 |
|---|---:|
| Accuracy | 0.910342 |
| Macro F1 | 0.897144 |
| 标签 0 Precision / Recall / F1 | 0.916817 / 0.951815 / 0.933988 |
| 标签 1 Precision / Recall / F1 | 0.895805 / 0.827500 / 0.860299 |
| 混淆矩阵（真实 0/1 为行，预测 0/1 为列） | `[[1521, 77], [138, 662]]` |

这组 test 结果只能用于报告，不能成为下一轮调参信号。尤其是标签 1 有 138 条被预测为标签 0；如果业务认为这类漏判代价高，下一步应回到新的 validation 实验，固定新方案后再使用新的独立测试集。

## 三、本地 CLI 预测

TEMP 中的 `predict.py` 只加载已经冻结的 checkpoint，不读取 CSV，也不接触 test。它会先检查 `inference_contract.json` 是否包含标签映射、长度、补齐/截断、决策规则和两个数据哈希；缺字段时拒绝推理，避免默默使用默认值。

单条评论：

```powershell
.\.venv\Scripts\python.exe "$env:LOCALAPPDATA\Temp\lesson60_transformer_project\predict.py" `
  --text "配送很慢，饭都凉了"
```

本机实际输出：

```json
{"text": "配送很慢，饭都凉了", "label_id": 0, "label": "label_0", "probability": 0.987123}
```

批量预测要求 UTF-8 JSONL，每行一个 `text` 字段：

```jsonl
{"text": "包装完整，味道不错"}
{"text": "配送很慢，饭都凉了"}
```

```powershell
.\.venv\Scripts\python.exe "$env:LOCALAPPDATA\Temp\lesson60_transformer_project\predict.py" `
  --input-jsonl .\reviews.jsonl
```

CLI 返回每条文本、模型类别编号、契约中的类别名称与最高 softmax 概率。该概率是模型分数，不等于“业务事实为真的概率”，也没有替代人工复核。

## 四、报告与复现

本次 TEMP 实验目录包含：

```text
lesson60_transformer_project/
├── bge_finetuned_best/          冻结模型、tokenizer、inference_contract.json
├── baseline_comparison.json     第 59 课五个统一 manifest 基线的 validation 结果
├── final_model_report.json      冻结 checkpoint 的 validation 与唯一 test 结果
├── test_evaluation.json         一次性测试哨兵和指标
├── run_experiment.py            从数据校验到训练的实验脚本
├── rerun_baselines.py           只重跑基线，不读取 test
├── finalize_experiment.py       验证冻结 checkpoint 后执行唯一 test
└── predict.py                   本地 CLI
```

在同一台机器、相同 CSV、manifest 与本地 BGE snapshot 均存在时，先运行：

```powershell
.\.venv\Scripts\python.exe "$env:LOCALAPPDATA\Temp\lesson60_transformer_project\rerun_baselines.py"
```

它仅生成 validation 比较。训练脚本在开始时校验两个 SHA-256，并且只有不存在 `test_evaluation.json` 时才允许进入最终测试路径。由于本次 test 已经使用，**不得**为了复现而删除该哨兵后再执行测试。正确做法是保留现有报告；若要进行新的开发实验，复制数据和方案并预留一个新的独立测试集。

最小复现记录还应包含：Python `3.13.2`、PyTorch `2.15.0+cpu`、Transformers `5.24.0`、scikit-learn `1.9.1`、Windows CPU 环境、CSV/manifest 哈希以及 BGE snapshot 身份。仅保存 `model.safetensors` 不足以复现，因为 tokenizer、输入长度和标签解释同样会改变预测。

## 五、项目报告模板

提交项目报告时，按下面顺序写，而不是只贴一个 Accuracy：

1. **问题与标签**：输入是什么、输出类别是 `label_0`/`label_1`，业务语义是否已经独立确认。
2. **数据与切分**：CSV 哈希、manifest 哈希、train/validation/test 数量；是否存在重复和标签噪声风险。
3. **公平比较**：只放第 59 课同 manifest 实际重跑的 validation 表；标明每种模型的输入表示与关键设置。
4. **定稿依据**：端到端 BGE validation Accuracy `0.904921`、Macro F1 `0.890962` 与冻结契约。
5. **最终测试**：单次 test Accuracy `0.910342`、Macro F1 `0.897144`、每类指标和混淆矩阵。
6. **限制与下一步**：标签 1 FN 为 138；不把这次 test 用作调参；需要阈值、重复样本、标签边界或时间漂移研究时重新开始 validation 流程。

## 六、总结

一个可交付分类项目不等于“训练脚本跑通”。它要能说明数据成员、选择依据、冻结的输入契约、唯一 test 结果，以及如何在不改动任何默认值的前提下做本地预测。第 59 课的 validation 选择和本课的单次 test 分工明确，才让 `0.897144` 的 Macro F1 有可解释的边界。

## 七、小测

**1.** 为什么 `test_evaluation.json` 存在时，脚本应拒绝再次测试，而不是直接覆盖？

<details><summary>答案</summary>

覆盖会抹掉“已经看过 test”的事实，开发者可能据新分数继续调参。保留哨兵让一次性测试可审计；需要改方案时应使用新的独立测试集。

</details>

**2.** 只有 `model.safetensors`，能否保证 CLI 重现本页预测？

<details><summary>答案</summary>

不能。还需要模型配置、tokenizer、标签映射、`max_length`、补齐/截断方式和决策规则。任何一项变化都可能让同一文本变成不同输入或产生不同标签解释。

</details>

## 八、课后练习与参考答案

1. 为 CLI 增加 `--output-jsonl`，让批量预测不写入屏幕而写入新文件。保持输入 checkpoint 和契约只读。
2. 设计一个“重新训练”的审批清单：哪些变化会使当前 test 结果不再可用于新模型？

<details><summary>参考答案</summary>

1. 输出文件应由用户显式指定；逐行写 JSON，包含原文、类别和概率，不能覆盖 checkpoint 内的任何文件。\n2. 训练样本、清洗规则、manifest、tokenizer、长度、学习率、轮数、类别权重、阈值或模型结构任一变化都会产生新模型。新模型需要 validation 定稿和新的独立 test，而不是重用本页 test 分数。

</details>
