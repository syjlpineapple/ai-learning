---
kind: lesson
outline: [2, 2]
time: 60 分钟
uses: [项目清单, build, update, search, ask, FakeChatClient]
---

# Day 64：阶段项目：知识库助手（一）

今天把前面的部件组合成一个可离线复跑的知识库助手。交付的是本地检索流程，不是假装接入了真实大模型。

## 一、理论：项目的可交付边界

项目输入是公开自编语料、静态 JSON 策略和本地索引目录。输出包括向量索引、词法索引、`manifest.json`、搜索结果与真实引用。`FakeChatClient` 只返回固定演示文本，用来验证拒答、提示词和引用边界，**不能代表真实问答能力**。

## 二、原理：四个命令

| 命令 | 做什么 | 不做什么 |
|---|---|---|
| `build` | 首次建立索引和 manifest | 不覆盖已有项目 |
| `update` | 根据 hash 增量同步 | 不自动修复中断事务 |
| `search` | 按主体做混合检索 | 不展示未授权候选 |
| `ask` | 检索后构造提示词与引用 | 不调用真实 LLM |

```powershell
uv run ai-app build samples/knowledge_base --store .rag-demo
uv run ai-app search "pytest 如何测试空列表" --store .rag-demo --principal learner --policy samples/access_policy.json
uv run ai-app ask "RRF 如何融合候选" --store .rag-demo --principal learner --policy samples/access_policy.json
```

## 三、场景：一次可复跑的交接

新同学克隆仓库后不需要密钥、网络或私有资料。默认 `FakeEmbedder` 可构建公开语料；换 BGE 时只能指向本地模型，manifest 会检查模型配置和向量维度。

## 四、边界

- `build` 后若已有 manifest，请用 `update`；不要悄悄覆盖。
- `NumpyVectorStore` 适合教学小语料，不适合大规模并发服务。
- `ask` 的固定回答即使带真实引用，也不表示回答内容被事实验证。
- 不提交运行产物 `.rag-demo` 或本地模型文件。

## 五、总结

知识库助手的最小可靠交付是：公开输入、可复跑构建、受控检索、可追溯引用和明确的生成边界。

## 六、小测

**项目的 `ask` 输出为什么不能当作模型能力评测？**

<details><summary>答案</summary>

它使用 FakeChatClient 的固定文本，只能验证流程是否调用、是否拒答、引用是否来自检索结果，不能评价事实性或语言质量。

</details>

## 七、作业与答案

**作业：**用自己的两份公开文本和两个主体完成 build、search、ask，并记录每个主体可见的 source。

<details><summary>参考答案</summary>

先为文本建立相对 source key，再在策略中给主体最小白名单。分别运行 search 和 ask，检查未授权 source 未出现在候选、引用或错误消息中。

</details>
