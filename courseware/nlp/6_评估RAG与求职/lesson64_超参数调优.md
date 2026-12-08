# 第 64 课：超参数调优

超参数是训练前设定的选择，例如特征数、正则化强度和学习率。调优的关键不是“多试一些组合”，而是让每一次选择都不偷看 validation 以外的数据。本课实际运行了 train 内交叉验证和一次 validation 检查，固定 test 未加载。

## 一、理论：参数、超参数与嵌套选择

- **模型参数**：如逻辑回归权重，由训练过程拟合。
- **超参数**：如 `C`、`max_features`、batch size，由实验者选择。
- **交叉验证（CV）**：在 train 内再划分折，用多次训练估计候选超参数稳定性。
- **Pipeline**：把向量化和分类器绑成一个对象，使每个 CV 折都只在该折训练部分学习词表与权重，避免词表先看见验证折。

正确顺序是：在 train 内用 CV 选择候选，再将最佳管道在完整 train 重拟合，最后对 validation 只评估一次。test 不属于这条开发链。

## 二、原理：为什么必须把 TF-IDF 放进 Pipeline

下面的结构保证 `TfidfVectorizer` 在每个 CV 训练折独立 `fit`，而不是先对所有 train 做一次 `fit`：

```python
pipeline = Pipeline([
    ("tfidf", TfidfVectorizer(tokenizer=jieba_tokenize, token_pattern=None)),
    ("clf", LogisticRegression(class_weight="balanced", solver="liblinear")),
])

search = GridSearchCV(
    pipeline,
    {"tfidf__max_features": [2000, 3000], "clf__C": [0.5, 1.0, 2.0]},
    scoring="f1_macro",
    cv=StratifiedKFold(n_splits=3, shuffle=True, random_state=20261207),
)
search.fit(train_text, train_label)  # 只接收 train
```

如果先在 train+validation 上建立词表，或根据 validation 不断改变搜索空间，validation 就不再是独立检查。Pipeline 解决的是特征学习泄漏，不替你解决数据重复和标签噪声。

## 三、真实运行：train 内网格与一次 validation

本机运行 3 折分层 CV，固定 `class_weight="balanced"`、`solver="liblinear"` 与随机种子，只搜索 6 种组合：

| `max_features` | `C` | train 3-fold CV Macro F1 | 排名 |
|---:|---:|---:|---:|
| 3,000 | 2.0 | 0.871292 | 1 |
| 2,000 | 2.0 | 0.869694 | 2 |
| 3,000 | 1.0 | 0.869251 | 3 |
| 2,000 | 1.0 | 0.868761 | 4 |
| 3,000 | 0.5 | 0.866142 | 5 |
| 2,000 | 0.5 | 0.864457 | 6 |

最佳候选为 `max_features=3000, C=2.0`。用完整 train 重拟合并对 validation **只检查一次**后：Accuracy 为 `0.884904`，Macro F1 为 `0.872127`。

这个分数没有超过第 63 课固定 `C=1.0` 的 balanced 对照（`0.872919`）。差异很小，说明搜索空间中的排名不一定会在 validation 上保持。不能因为这次 validation 略低就继续无限扩大网格；应预先设定预算、记录所有试验，并在下一轮由新的数据验证。

完整记录在 `hyperparameter_grid_validation.json`，其中列出全部候选和 train-CV 分数。

## 四、真实场景：把调优预算变成可审计决策

团队可先约定：

- 最多尝试 6 个组合、3 折 CV；
- 主指标为 Macro F1，次指标为类别 1 Recall 和推理成本；
- 只有排名第一的 train-CV 候选能访问一次 validation；
- 若差异小于预设阈值，选择更简单、更快或更稳定的方案。

这种预算防止“看到 validation 结果后再加几个刚好会赢的参数”。它把一次实验变成别人能复查的决策记录。

## 五、边界

1. 这里的 6 个组合很小，只用于教学，不代表全局最优。
2. CV 折仍来自同一训练集，无法替代时间外、用户外或领域外验证。
3. CV 结果差异约千分之几时，不能断言某个参数普遍更强。
4. 不得用已查看过的固定 test 选择 `C`、词表大小、阈值或模型结构。

## 六、总结

超参数调优的价值来自隔离，不来自尝试次数。Pipeline 让特征学习留在每个训练折内；本机 train-CV 选出的 `3,000 / 2.0` 在一次 validation 上为 `0.872127` Macro F1。该记录告诉我们它值得复现，不构成 test 结论。

## 七、小测

**1.** 为什么把 `TfidfVectorizer.fit_transform(train + validation)` 放在 GridSearchCV 外面会泄漏？

<details><summary>答案</summary>

词表和 IDF 已从 validation 学到统计信息，CV 或验证分数不再模拟模型面对未知样本时的情况。

</details>

**2.** train-CV 排名第一却没有得到最高 validation 分数，是否说明 CV 没用？

<details><summary>答案</summary>

不是。有限数据的估计有波动，且候选差异很小。CV 是在不使用 validation 的前提下缩小选择范围，不保证每次都精确排序。

</details>

## 八、作业

1. 把搜索预算改成 8 个候选，预先写下参数范围、主指标、停止条件和结果表格式。
2. 将 `ngram_range` 加入 Pipeline 搜索空间，说明为什么必须控制总候选数。
3. 设计嵌套交叉验证方案，并解释它与固定 validation 的分工。