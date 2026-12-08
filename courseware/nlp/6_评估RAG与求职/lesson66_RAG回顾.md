# 第 66 课：RAG 回顾与系统基线审计

RAG（检索增强生成）不是“把文件交给模型”。它先把问题和文档转成可检索表示，找出可用证据，再把证据交给回答组件。今天不从零搭新系统，而是审计 `ai_app` 已有的离线知识库助手，明确它真实具备什么、尚未具备什么。

## 一、理论：RAG 的可验证链路

一条可审计链路是：语料读取 → 切块 → 嵌入与索引 → 权限过滤 → 稠密/词法检索 → 融合与重排 → 上下文和引用 → 回答或拒答。任何“答案不可靠”都应先定位到其中的某一环，不能笼统归因给模型。

检索质量与回答事实性是不同目标。Hit@K、Recall@K、MRR 只检查标注证据是否被找回；它们不能证明一句生成文本真实、完整或无歧义。

## 二、原理：本项目的实际接口

`ai_app` 的项目流程使用下面的命令：

```powershell
cd ai_app
uv run ai-app build samples/knowledge_base --store ../TEMP/rag-baseline
uv run ai-app search "RRF 如何融合关键词与向量候选" --store ../TEMP/rag-baseline --principal retrieval-reader --policy samples/access_policy.json
uv run ai-app ask "RRF 如何融合候选" --store ../TEMP/rag-baseline --principal retrieval-reader --policy samples/access_policy.json
```

默认嵌入器是 `FakeEmbedder`，默认向量库是 NumPy；可选后端是 NumPy 或 Chroma。`build` 会写入向量、词法索引和 manifest；`update` 按内容摘要更新。主体策略先把 source 白名单转成 document ID 白名单，未授权文档不会进入后面的稠密检索、词法检索、重排、提示词或引用。

## 三、真实场景：把演示当作可复现基线

本课语料只有 `retrieval.md` 与 `testing.md` 两篇公开 Markdown，权限策略包含 `learner`、`tester`、`retrieval-reader` 和 `no-access`。它适合检验流程边界：谁能看到哪些来源、切块变化会怎样影响证据命中、拒答是否保留引用为空。

实测中，`retrieval-reader` 查询“RRF 如何融合关键词与向量候选”得到 2 个 `retrieval.md` 块，RRF 相关块排第 2，分数为 0.0161。这说明当前 fake 向量和规则重排的排序并不等于“语义最贴题”。它正是后续实验应记录的基线，而不是模型能力宣传。

## 四、边界

1. `ask` 使用 `FakeChatClient`，输出是确定性演示文本，不是实际大模型生成。
2. 默认 `FakeEmbedder` 是稳定的词元哈希表示，不能把指标称为真实语义检索质量。
3. `ai_app` 当前没有 FAISS 后端，`--backend` 不能传 `faiss`。
4. 两篇样例与少量评测题只适合教学回归，不能外推为企业知识库效果或吞吐量。

## 五、总结

RAG 要按链路审计。今天确认了已有系统支持公开语料、静态权限、词法与向量融合、引用和拒答；它没有接入真实生成模型，也没有集成 FAISS。后续课程只在这一事实边界内做实验。

## 六、小测

**1.** Hit@K 为 1 是否证明回答没有幻觉？

<details><summary>答案</summary>

不证明。它只说明标注证据在前 K 个检索结果中，不能验证回答是否正确使用该证据。

</details>

**2.** 权限过滤应在展示结果后再做吗？

<details><summary>答案</summary>

不应。当前实现先限制候选 document ID，未授权内容不会进入检索、重排、提示词或引用。

</details>

## 七、作业与答案

1. **作业**：画出本项目从 `build` 到 `ask` 的链路，并标出数据写入点。
2. **作业**：用 `no-access` 主体提问，记录状态、引用数和原因。

<details><summary>参考答案</summary>

`build` 写入向量索引、词法索引和 manifest；`ask` 读取它们后先按策略过滤。对 `no-access` 主体，允许范围为空，状态应为 `insufficient_context`，引用数为 0，原因是没有可检索资料。

</details>
