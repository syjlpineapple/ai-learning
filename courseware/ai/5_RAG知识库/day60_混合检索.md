---
kind: lesson
outline: [2, 2]
time: 45 分钟
uses: [词法检索, 稠密检索, RRF, 候选集, 检索评估]
---

# Day 60：混合检索

向量检索擅长找语义相近的句子，关键词检索擅长找精确术语。今天把两路结果合在一起，但不把两种分数直接相加。

## 一、理论：两路各有盲区

| 路径 | 擅长 | 容易漏掉 |
|---|---|---|
| 词法稀疏检索 | `pytest`、错误码、产品名 | 同义改写 |
| 稠密向量检索 | 近义表达、相关描述 | 罕见专名和拼写 |

项目中的 `LexicalIndex` 使用固定 Unicode token 规则，不接入外部中文分词器。`FakeEmbedder` 也是教学替身，不是语义模型；因此示例只说明流程，不代表真实召回质量。

## 二、原理：RRF 只看排名

两路分数的量纲不同，不能可靠地直接相加。Reciprocal Rank Fusion 对每一路的第 `rank` 名累加：

`RRF(d) = Σ 1 / (k + rank)`

`k=60` 是平滑常数。先将每一路按“分数降序、chunk ID 升序”稳定排序，再融合；同一块被两路找到了，就得到两次贡献。

```powershell
uv run ai-app build samples/knowledge_base --store .rag-demo
uv run ai-app search "pytest 如何测试空列表" --store .rag-demo --principal learner --policy samples/access_policy.json
```

命令会走词法、向量、RRF 和规则重排。每一路在打分前都接收同一份文档白名单。

## 三、场景：先权限过滤，再合并候选

用户 `tester` 只能访问 `testing.md`。词法索引和向量库都先排除 `retrieval.md`，RRF 只能看见剩余候选。若等融合结束再隐藏内容，分数、排序和错误信息仍可能泄露私有资料存在。

## 四、边界

- RRF 改善的是候选组合，不保证答案正确。
- 中文 token 规则是可复现实验，不等价于专业分词。
- RRF 分数不是余弦相似度，不能把旧阈值原样解释。
- 空白名单返回空候选，不能退化成全库搜索。

## 五、总结

混合检索把词法和稠密路径分别排序后用 RRF 融合。排序规则、候选数和权限过滤都是检索配置的一部分。

## 六、小测

**为什么不直接相加余弦分数和 TF-IDF 分数？**

<details><summary>答案</summary>

两者的数值范围和含义不同，直接相加没有稳定解释。RRF 只使用每一路的排名，避免假装两种分数可比。

</details>

## 七、作业与答案

**作业：**为两个候选手算一次 RRF：A 在两路都是第 1 名，B 只在词法路第 1 名，取 `k=60`。

<details><summary>参考答案</summary>

A 的分数是 `1/61 + 1/61`，B 是 `1/61`，所以 A 排在 B 前。答案成立的前提是两路候选都已经经过相同权限过滤。

</details>
