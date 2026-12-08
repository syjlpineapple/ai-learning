---
kind: lesson
outline: [2, 2]
time: 60 分钟
uses: [开发集, 冻结最终集, Hit@K, Recall@K, MRR, 评测报告]
---

# Day 65：阶段项目：知识库助手（二）

今天为知识库助手交付公开评测集和报告。评测要区分可反复调参的开发集，以及不能据此调参的冻结最终集。

## 一、理论：评测纪律

`samples/evaluation_development.json` 用于调 token、候选数和规则权重。`samples/evaluation_final.json` 标记 `"frozen": true`，只用于最后一次报告；运行命令不会改写任何评测文件。

## 二、原理：评什么

每条 case 写查询、主体和期望 source。运行时用 manifest 将期望 source 解析为当前 chunk ID，避免内容更新后写死旧 ID。

- Hit@K：前 K 条至少命中一个标注块的比例。
- Recall@K：标注块被前 K 条找回的比例。
- MRR：第一个标注块排名倒数的平均。

```powershell
uv run ai-app evaluate --cases samples/evaluation_development.json --store .rag-demo --policy samples/access_policy.json
uv run ai-app evaluate --cases samples/evaluation_final.json --store .rag-demo --policy samples/access_policy.json --report report.json
```

报告列出 split、K、三个指标和每题返回的 source。它是检索报告，不是生成质量报告。

## 三、场景：改完规则后怎么比较

先只用开发集观察 RRF 参数和 reranker 是否改善目标问题。参数确定后，运行一次冻结最终集并保存报告。若反复根据最终集改参数，最终指标就失去独立检验意义。

## 四、边界

- 小型自编公开语料只适合教学回归测试，不能代表真实业务分布。
- 标注 source 不等于生成答案事实正确；答案质量仍需 Day 59 的人工审核。
- 空授权 case 应得到空检索，不能把未授权文档当作“漏召回”展示。
- 更高指标不自动证明权限、隐私或事务正确。

## 五、总结

可审计的评测需要公开样例、明确 split、稳定标注和机器可读报告。开发集用于改进，冻结最终集用于最后汇报。

## 六、小测

**为什么最终集必须显式标记 `frozen: true`？**

<details><summary>答案</summary>

这是一个可检查的流程约束，提醒使用者不要把最终集当作日常调参反馈。CLI 缺少该标记会拒绝运行最终评测。

</details>

## 七、作业与答案

**作业：**新增一条开发集 case，执行评测并说明它测的是词法、向量、RRF 还是权限边界。

<details><summary>参考答案</summary>

为 case 指定 query、principal 和 expected_sources。运行后检查报告中的 returned_sources；若是权限题，断言无权 source 从未出现，而不是只比较指标。

</details>
