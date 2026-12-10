# 第 61 课：标签噪声与数据泄漏

本课先处理一个容易被分数掩盖的问题：模型可能没有学错，而是数据成员、标签或切分规则出了问题。所有本课结论只来自固定清单中的 train 与 validation；固定 test 不参与本课的读取、分析或决策。

第 57 课（二）已经在训练前跑过同一份切分的重叠计数。本课用这些计数深入讨论标签边界、复核流程和数据如何版本化。[训练前切分检查](../5_Transformer与预训练模型/lesson57_2_固定三分切分Manifest.md#在训练前检查开发集重叠)

## 一、理论：噪声和泄漏分别是什么

- **标签噪声**：同一段文本被赋予不一致标签，或标签规则本身含糊。模型会接收到互相矛盾的训练信号。
- **数据泄漏**：本不应在开发阶段可见的信息进入训练或决策。相同文本跨 train/validation 会使 validation 分数偏乐观；反复根据 test 调整方案也属于泄漏。
- **重复不等于泄漏**：同一 split 内的重复会改变样本权重；跨 split 的重复才会直接污染评估边界。是否有害还要看文本和标签是否相同。

不要因为一条评论“看着像标错了”就直接改标签或移行。那会改变数据版本，也会使旧 manifest 失去意义。

## 二、原理：先把数据成员固定，再做审计

第 57-2 课的分层算法以 `seed=20261207` 将数据固定为 train、validation、test。开始新实验前，本机从原 CSV **只读取 `label` 列与行号**重建了 manifest；未读取文本列。结果如下：

| 检查项 | 结果 |
|---|---:|
| 原 CSV SHA-256 | `b8b5c11c00b51578d35937fca56e03a126b45381f1ea4b22893237cb377a26fe` |
| 重建 manifest SHA-256 | `ebcb6da432bbf06bef712ff5d5b58f6712d883937c300e64abc6b4a40b6b9999` |
| SHA 验收 | 通过 |
| train / validation | 8,390 / 1,199 |

验收通过后，后续程序用 manifest 的 `row_id` 在**解析列值前跳过固定 test 行**。开发数据入口只允许 train/validation；它不把“读进全量再过滤”伪装成隔离。

```python
# manifest 只取 row_id 与 split；不取 test 标签
manifest = pd.read_csv(manifest_path, usecols=["row_id", "split"])
test_ids = set(manifest.loc[manifest["split"].eq("test"), "row_id"])

dev = pd.read_csv(
    csv_path,
    usecols=["review", "label"],
    skiprows=lambda line_no: line_no > 0 and (line_no - 1) in test_ids,
)
row_ids = [row_id for row_id in range(len(manifest)) if row_id not in test_ids]
dev.insert(0, "row_id", row_ids)
dev["split"] = dev["row_id"].map(manifest.set_index("row_id")["split"])
assert set(dev["split"]) <= {"train", "validation"}
```

生产系统中还应把身份信息、筛选规则和数据访问权限写进审计记录，而不只依赖代码约定。

## 三、真实运行：只审计开发成员

本机对文本做“合并空白、首尾去空格”的精确重复检查，结果来自 8,390 条 train 和 1,199 条 validation：

| 审计项 | 结果 | 如何理解 |
|---|---:|---|
| train 内重复文本组 | 3 | 同一训练信号被重复计入 |
| train 内同文异标组 | 3 | 明确的标签一致性风险 |
| validation 内重复文本组 | 0 | 没有发现精确重复 |
| validation 内同文异标组 | 0 | 没有发现精确冲突 |
| train/validation 跨 split 精确重复 | 1 | 需要标记为泄漏风险 |
| 跨 split 同文异标 | 1 | 既有泄漏风险，也有标签定义风险 |

这不是“已经证明所有标签都错了”。精确匹配漏不掉同文复制，却抓不到改写、错别字和近似评论；同文异标也可能来自语境缺失。它说明当前 validation 并非完全独立，课程后续指标需要带着这一风险解释。

审计记录写在新的 TEMP 目录：`%LOCALAPPDATA%\Temp\lesson61_65_evaluation_20260330\development_data_audit.json`。该目录不覆盖第 60 课的 `test_evaluation.json` 哨兵。

## 四、真实场景：外卖评价为什么会这样

例如，同一句“配送慢”可能被标为不同类别：标注者可能关注配送，另一位标注者可能总体满意度。若产品目标没有写清“标签代表什么”，模型无法从冲突样本推断唯一答案。

处理顺序应是：

1. 定义标签含义、边界例子和优先规则。
2. 让第二位标注者复核一小批疑似冲突样本，记录一致率，而不是只看模型是否答对。
3. 若决定修正标签或删除重复，创建**新数据版本和新 manifest**。
4. 在新版本上用 train/validation 重新开发，并为新模型预留未接触过的独立 test。

## 五、边界

1. 本次检查是精确标准化文本匹配，不是语义近似去重。
2. `row_id` 依赖原 CSV 行顺序；重排、清洗或合并数据后不能沿用旧 manifest。
3. 不能因 validation 的这 4 组风险就回头查看或修改固定 test。
4. 不能把训练集内同文异标的数量当成整体标签错误率，它只是可被该规则发现的一部分。

## 六、总结

可复现的评估从数据成员边界开始。manifest SHA 已通过验收，但 train 中 3 组同文异标和 train/validation 间 1 条同文异标仍是解释后续结果时必须报告的限制。修复数据不是改一行 CSV，而是新版本、新切分、新评估。

## 七、小测

**1.** 为什么“发现一条疑似错标评论”不能直接在旧 CSV 中改掉？

<details><summary>答案</summary>

修改会改变数据身份和行级标签，使旧 manifest 与历史结果不再可审计。应版本化数据、重新切分，并保留旧版本的记录。

</details>

**2.** train 与 validation 中出现同文异标，为什么比 train 内同文异标更影响 validation？

<details><summary>答案</summary>

它同时让验证样本与训练样本不独立，还让相同输入对应冲突输出。validation 分数可能不再稳定地反映泛化表现。

</details>

## 八、作业

1. 在不读取固定 test 文本和标签的前提下，为精确重复检查增加“大小写、全半角、常见标点归一化”，并记录规则版本。
2. 设计一张标注指南：至少给出五个边界案例、标签定义、复核流程和“无法判断”的处理方式。
3. 说明数据清洗后为什么必须新建 manifest，而不能从旧 manifest 删掉几行。
