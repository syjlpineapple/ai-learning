---
kind: lesson
outline: [2, 2]
time: 45 分钟
uses: [train validation test, stratify, random_state, manifest, 数据版本]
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

<details><summary>参考答案</summary>

1. 在相同数据顺序、依赖版本和逻辑下，哈希应一致；若不一致，先核对数据和代码版本。\n2. 产生清洗后的新数据版本，重新切分并保存新 manifest；不能删行后沿用旧行号。

</details>
