---
kind: lesson
outline: [2, 2]
time: 45 分钟
uses: [train eval, validation, early stopping, checkpoint, inference contract, Macro F1]
---

# 第 58 课（二）：训练、验证、早停与检查点

第 58 课（一）证明一个 batch 能更新分类头。本页把它扩展成可审计的训练循环：训练集更新参数，validation 集只负责比较方案；当指标不再改善时停止，并保存能完整重放推理的 checkpoint。

> 理论参考：[PyTorch `train`/`eval` 说明](https://docs.pytorch.org/docs/stable/generated/torch.nn.Module.html#torch.nn.Module.eval)、[Hugging Face 模型保存与加载文档](https://huggingface.co/docs/transformers/main_classes/model#transformers.PreTrainedModel.save_pretrained)。本页内容为中文改写。

## 一、理论：训练、验证、测试的职责不能交换

- `model.train()`：启用训练行为，计算 loss 并更新参数。若模型有 dropout，这一步会使用随机失活。
- `model.eval()` 与 `torch.no_grad()`：关闭训练行为且不构建梯度图，只计算 validation 预测和指标。
- validation：选学习率、长度、轮数、早停点等开发决策。
- test：方案完全固定后才做一次最终报告。

早停不是“看见一次低分就停”。它应监控一个预先声明的 validation 指标，例如类别不平衡场景的 Macro F1。连续 `patience` 个 epoch 没有超过历史最佳值，才停止并恢复最佳 checkpoint。训练 loss 下降而 validation Macro F1 不升，正是早停要防止的过拟合信号。

## 二、原理：把早停和验证循环写清楚

下面示例以 validation Macro F1 为唯一决策指标。它是后续完整训练可直接复用的结构；第 58 课的 128 条可行性实验只跑 1 epoch，因此没有声称实际触发过早停。

```python
from pathlib import Path
import torch
from sklearn.metrics import f1_score

best_f1 = float("-inf")
wait = 0
patience = 2
checkpoint_dir = Path(r"C:\\Users\\hubo\\AppData\\Local\\Temp\\lesson58_best")

for epoch in range(max_epochs):
    model.train()
    for batch in train_loader:
        optimizer.zero_grad(set_to_none=True)
        output = model(**batch)       # labels 在 batch 中，返回 CrossEntropy loss
        output.loss.backward()
        optimizer.step()

    model.eval()
    labels, predictions = [], []
    with torch.no_grad():
        for batch in validation_loader:
            output = model(**batch)
            labels.extend(batch["labels"].tolist())
            predictions.extend(output.logits.argmax(dim=-1).tolist())
    validation_f1 = f1_score(labels, predictions, average="macro", zero_division=0)

    if validation_f1 > best_f1:
        best_f1, wait = validation_f1, 0
        model.save_pretrained(checkpoint_dir, safe_serialization=True)
        tokenizer.save_pretrained(checkpoint_dir)
    else:
        wait += 1
        if wait >= patience:
            break
```

训练结束后，必须从最佳 checkpoint 重载再做后续推理，而不是默认内存中的“最后一个 epoch”就是最佳模型。

## 三、原理：checkpoint 是完整推理契约，不只是权重文件

只保存一个 `state_dict` 往往不足以复跑。可发布或交接的 checkpoint 至少应包含：

| 内容 | 为什么需要 |
|---|---|
| `model.safetensors` 与 `config.json` | 恢复模型架构和训练后的权重 |
| tokenizer 文件 | 保证文本到 token ID 的规则一致 |
| 标签映射 | 解释 logits 下标对应哪个业务类别 |
| `max_length`、截断/补齐规则 | 相同文本才能得到相同模型输入 |
| manifest 和原始数据哈希 | 追溯训练/验证成员和数据版本 |
| seed、依赖版本、训练参数 | 支持复跑和排查差异 |

本课把这些非权重信息额外写入 `inference_contract.json`。重载校验也不能只看“文件存在”，而应在 `eval()` 模式对同一批 token 比较 logits。

```python
import json
import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

reloaded_tokenizer = AutoTokenizer.from_pretrained(checkpoint_dir, local_files_only=True)
reloaded_model = AutoModelForSequenceClassification.from_pretrained(
    checkpoint_dir, local_files_only=True
).eval()
contract = json.loads((checkpoint_dir / "inference_contract.json").read_text(encoding="utf-8"))

with torch.no_grad():
    logits_after_reload = reloaded_model(**same_batch).logits
assert torch.equal(logits_before_save, logits_after_reload)
assert contract["max_length"] == 64
```

## 四、真实运行结果：checkpoint 可重载，验证指标可计算

本机可行性实验的 checkpoint、tokenizer 和 `inference_contract.json` 均写入 TEMP，不进入课程代码目录。模型重载后，对同一 validation batch 的 logits **逐元素完全相等**，重载断言通过。

同一次实验只从固定 manifest 的 train/validation 成员按原标签比例、固定 seed 各抽取 128 条：

| 项目 | 实测值 |
|---|---:|
| train 标签数（0 / 1） | 85 / 43 |
| validation 标签数（0 / 1） | 85 / 43 |
| 训练轮数 | 1 |
| train 平均 loss | 0.6296 |
| validation 平均 loss | 0.5735 |
| validation Accuracy | 0.6797 |
| validation Macro F1 | 0.4473 |
| checkpoint 重载 logits | 完全一致 |

这些是可行性实验的 validation 结果，不是全量训练结果，更不是 test 结果。由于只跑 1 epoch，早停代码没有被触发或验证；它是下一次多 epoch 实验的预先固定规则。

## 五、实际场景：模型交接为何常常失败

假设线上服务只拿到模型权重，却沿用了另一版 tokenizer 或把 `max_length` 从 64 改成 128。服务不会必然报错，但 token ID、截断位置或输出标签解释都可能变掉，导致“同一模型”实际推理不同。把 tokenizer 和推理参数写进 checkpoint 契约，才能让离线验证、上线服务和回归测试使用同一输入定义。

## 六、边界

1. 早停依赖 validation 集；反复以 test 指标决定停止轮数，会污染最终评估。
2. `torch.equal` 只在相同设备、相同输入、`eval()` 模式和确定性条件下检查精确一致性。跨硬件或低精度设置通常应使用明确容差的 `allclose`，并记录容差。
3. 本实验保存的 checkpoint 是本机临时产物，不是已发布模型。临时目录可能被系统清理，正式发布需迁移到受控的版本化位置。
4. Macro F1 较低时，不能只改阈值或多训练几轮；还应检查样本规模、类别边界、长度截断和全量验证结果。

## 七、总结

`train()` 用训练集更新参数，`eval()` 用 validation 集做开发决策。早停保存的是最佳 validation checkpoint；完整 checkpoint 还要带 tokenizer、标签和输入规则，才能成为可重放的推理契约。

## 八、小测

**1.** 为什么 validation 阶段通常同时调用 `model.eval()` 和 `torch.no_grad()`？

<details><summary>答案</summary>

`eval()` 切换 dropout 等模块的行为；`torch.no_grad()` 不构建反向传播图，减少内存和计算。两者解决的是不同问题。

</details>

**2.** 训练 loss 持续下降，validation Macro F1 连续两轮没有提高。按本页 `patience=2` 的规则该怎么做？

<details><summary>答案</summary>

停止后续 epoch，并使用此前保存的最佳 validation Macro F1 checkpoint。不能因为最后一轮训练 loss 更低就替换它。

</details>

## 九、课后练习与参考答案

1. 在 checkpoint 的契约 JSON 中增加 `padding`、`truncation` 和 `label_mapping` 字段，并写一个加载时的必填字段检查。
2. 给 `patience=2` 的早停逻辑构造 validation Macro F1 序列 `0.60, 0.64, 0.63, 0.62`，写出何时停止、最终保留哪一轮。

<details><summary>参考答案</summary>

1. 例如要求 `max_length`、`padding`、`truncation`、`label_mapping`、`manifest_sha256` 全部存在；缺一项即拒绝推理，避免默默采用默认值。
2. 第 2 轮的 0.64 是最佳值。第 3、4 轮连续未提高，`wait` 达到 2，在第 4 轮验证后停止，并保留第 2 轮 checkpoint。

</details>
