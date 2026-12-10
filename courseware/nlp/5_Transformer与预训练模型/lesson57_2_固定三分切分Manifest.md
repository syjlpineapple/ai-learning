---
kind: lesson
outline: [2, 2]
time: 45 分钟
uses: [train validation test, stratify, random_state, manifest, 数据版本, 数据泄漏]
---

# 第 57 课（二）：固定三分切分 Manifest

模型试验必须比较同一份验证集。本页用行号、标签和 split 写出一个固定 manifest，使训练、验证、测试的成员身份可以复查；原始 CSV 保持不变。

> 理论参考：[scikit-learn `train_test_split` 文档](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.train_test_split.html)。本页为中文改写。

## 一、理论概念：三份数据承担不同职责

- **训练集**：拟合模型参数与分类器。
- **验证集**：选择方法、长度、阈值等决策。
- **测试集**：在方案定稿后只做一次最终报告。

若反复根据测试集结果改参数，测试集就参与了开发，最终分数会乐观偏高。manifest 是一份“成员清单”，比只记录随机种子更容易审核：即使库版本或数据行顺序变化，也能看到每条样本当时被分到哪里。

## 二、原理：分层、固定随机性、保存来源

本数据中 0/1 比例约为 2:1。`stratify=label` 让每个 split 保持接近的标签比例；固定 `random_state=20261207` 让同一环境的生成过程可重复。manifest 至少保存 `row_id,label,split`，并在实验记录中绑定原始 CSV 的 SHA-256。

```python
from pathlib import Path
import pandas as pd
from sklearn.model_selection import train_test_split

seed = 20261207
df = pd.read_csv("nlp/data/waimai_10k.csv")
train_val, test = train_test_split(
    df.index.to_numpy(), test_size=0.2, random_state=seed, stratify=df["label"]
)
train, validation = train_test_split(
    train_val, test_size=0.125, random_state=seed, stratify=df.loc[train_val, "label"]
)
lookup = {**{int(i): "train" for i in train}, **{int(i): "validation" for i in validation}, **{int(i): "test" for i in test}}
manifest = pd.DataFrame({"row_id": df.index, "label": df["label"].astype(int), "split": [lookup[int(i)] for i in df.index]})
manifest.to_csv(Path.home() / "AppData/Local/Temp/lesson57_split_manifest_seed20261207.csv", index=False)
```

示例把实验文件写入临时目录，不写入 `nlp/` 用户代码，也不修改原始 CSV。其他操作系统应使用 `tempfile.gettempdir()` 或项目的受控实验目录替代该路径。

## 三、真实运行结果：已生成的 manifest

本机已实际生成 `lesson57_split_manifest_seed20261207.csv`，其 SHA-256 为：

```text
ebcb6da432bbf06bef712ff5d5b58f6712d883937c300e64abc6b4a40b6b9999
```

| split | 总数 | label=0 | label=1 |
|---|---:|---:|---:|
| train | 8,390 | 5,590 | 2,800 |
| validation | 1,199 | 799 | 400 |
| test | 2,398 | 1,598 | 800 |

三个 split 总数为 11,987，且各自保持约 2:1 的类别比例。第 57-3 页的基线只用 train 拟合、只在 validation 报告；test 保留不用。

### 在训练前检查开发集重叠

先核对 CSV 与 manifest 对应的版本和原始行序。用 [切分审计脚本](../../../nlp/course57/audit_split.py) 给 train 和 validation 的评论合并空白，再分别数同集重复、同文异标和跨集重叠。脚本用 manifest 的 `row_id` 跳过测试成员的正文和标签，只输出开发集计数。

```powershell
$env:PYTHONUTF8 = '1'
$manifest = Join-Path $env:LOCALAPPDATA 'Temp/lesson57_split_manifest_seed20261207.csv'
uv run --with pandas python -m nlp.course57.audit_split --csv nlp/data/waimai_10k.csv --manifest $manifest
```

本机用上述同一份 manifest 实跑，train 中有 **3 组重复且同文异标**，validation 内没有精确重复，train 与 validation 间有 **1 组精确重复，也存在标签冲突**。先登记这项结果，再开始第 57 课（三）的基线实验。复现课文历史结果时，在报告里保留这个限制。做新实验时，先复核冲突并明确处理规则；若修改数据，要生成新版本和新 manifest，再从训练集开发。[第 61 课的完整审计](../6_评估RAG与求职/lesson61_标签噪声与数据泄漏.md)

## 四、真实场景：一次评审如何复跑

同事拿到 CSV 哈希、seed、manifest 哈希后，先确认原始文件未变，再按 manifest 的 `row_id` 取数据。训练代码不得重新随机切分，也不得因为某条样本“看起来奇怪”临时改它的 split；有清洗决策时，应生成新数据版本和新 manifest。

## 五、边界

1. 固定随机种子不修复数据泄漏。重复或高度相似文本仍可能跨 split，需另行审计。
2. 行号依赖原 CSV 行顺序；重新排序或清洗后必须重新版本化，不能沿用旧 manifest。
3. 测试集已经存在不代表现在就能调它。调参期间只看验证集。

## 六、总结

固定三分切分的关键产物是 manifest：它把“这条样本属于哪一份”变成可检查事实。数据哈希、seed 和 manifest 哈希共同支持复跑。

## 七、小测

**1.** 为什么第二次切分使用 `test_size=0.125`？

<details><summary>答案</summary>

第一次留下 80% 的 train+validation；取其 12.5% 约等于全部数据的 10%，从而得到约 70%/10%/20% 三分。

</details>

## 八、课后练习与参考答案

1. 用同一 seed 重新生成 manifest，并比较文件 SHA-256。
2. 如果要删除一条空评论，应怎样处理已有 manifest？
3. 在训练前运行切分审计，记录三类计数，以及你会怎样处理跨集重叠。

<details><summary>参考答案</summary>

1. 相同数据顺序、依赖版本和逻辑应生成相同哈希。若不一致，先核对数据和代码版本。
2. 产生清洗后的新数据版本，重新切分并保存新 manifest。
3. 原始固定切分的跨集重叠计数是 1。新实验先复核冲突，按版本记录分组或清洗，再用新清单评估；历史结果按旧清单复现时要注明限制。

</details>
