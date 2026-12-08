# 离线知识库助手教学项目

项目把公开本地 UTF-8 文本建立为可追溯的知识库，并演示词法+向量混合检索、RRF、确定性规则重排序、增量更新、静态主体权限和检索评测。默认不联网，不需要密钥。

## 能力与边界

- `FakeEmbedder` 是离线确定性教学替身，不是语义模型；`BGEEmbedder` 只加载本地模型，不下载模型。
- `LexicalIndex` 使用固定 Unicode token 与 TF-IDF；`HybridRetriever` 分别排序词法/稠密候选后以 RRF 融合。
- `RuleReranker` 只按词项、标题和短语规则重排既有候选。它**不是语义 reranker**，不调用模型，也不会新增候选。
- `manifest.json` 记录 source 内容 hash、当前 document ID、chunk ID 和索引配置。`update` 支持新增、修改、删除和 no-op；配置不兼容会拒绝更新。
- `access_policy.json` 用主体到相对 source 的白名单推导当前 document ID。未知主体和空授权默认拒绝，未授权块不会进入两路检索、RRF、重排、提示词、引用或错误消息。
- `ask` 使用 `FakeChatClient` 的固定响应，只演示检索、拒答、提示词和真实引用流程，**不是真实问答，也不能评估生成质量**。
- NumPy/Chroma 写入与 manifest 不构成跨文件事务。中断后建议用新目录重建；本项目不是并发或生产权限系统。

## 安装

在 `ai_app/` 目录执行：

```powershell
uv sync
```

## 从公开样例建立项目

```powershell
uv run ai-app build samples/knowledge_base --store .rag-demo
uv run ai-app search "pytest 如何测试空列表" --store .rag-demo --principal learner --policy samples/access_policy.json
uv run ai-app ask "RRF 如何融合候选" --store .rag-demo --principal learner --policy samples/access_policy.json
```

`build` 首次创建向量索引、词法索引和 manifest。第二次同步使用 `update`：

```powershell
uv run ai-app update samples/knowledge_base --store .rag-demo
```

不要手工编辑 manifest。切块方式、嵌入器、向量维度、后端或词法版本变更时，请使用新的索引目录重新 `build`。

## 评测纪律

开发集可以用于调参；最终集必须有 `"frozen": true`，只用于最后报告。命令不会修改评测文件：

```powershell
uv run ai-app evaluate --cases samples/evaluation_development.json --store .rag-demo --policy samples/access_policy.json
uv run ai-app evaluate --cases samples/evaluation_final.json --store .rag-demo --policy samples/access_policy.json --report report.json
```

报告包含 Hit@K、Recall@K、MRR 与每个 case 返回的 source。这些指标只评估检索，不能证明回答事实正确。

## 兼容的底层教学命令

单文件 `index`/`query` 和旧的读取切块入口仍保留，用于低层练习；它们不属于具有主体策略的项目流程。项目访问控制请使用 `build`、`update`、`search`、`ask`。

```powershell
uv run ai-app samples/offline_rag_notes.md --mode markdown --chunk-size 80 --overlap 10
uv run ai-app index samples/rag_retrieval_notes.md --store .rag-index
uv run ai-app query "Python 单元测试" --store .rag-index --top-k 2
```

## 验证

```powershell
uv run pytest
uv run ruff check .
```
