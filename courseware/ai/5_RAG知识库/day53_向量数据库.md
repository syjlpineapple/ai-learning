---
kind: lesson
outline: [2, 2]
time: 45 分钟
uses: [Chroma, PersistentClient, upsert, query, delete, 持久化]
---

# Day 53：向量数据库

今天把 Day 52 的存、查、删接口接到 Chroma。目的不是换一个黑盒，而是让持久化和较大的向量集合有专门的后端。

## 一、理论：NumPy 文件与向量数据库的分工

`NumpyVectorStore` 把向量与文本块写进一个 `index.npz` 文件，过程直观，适合学习余弦相似度。资料和向量增多后，应用往往需要专门的集合、持久化目录和查询接口。

`ChromaVectorStore` 保持与 NumPy 后端相同的三个动作：

```text
upsert（写入或更新） → query（查询） → delete（按文档删除）
```

这样 CLI 只负责协调“读取、切块、嵌入、存储”，不会把某个数据库的细节散落到所有模块。

## 二、原理：保存可追溯的块

每条 Chroma 记录使用稳定 `Chunk.id` 作为记录 ID，保存：

- 向量和块正文；
- `document_id`、来源、标题、偏移、内容摘要；
- 标题路径和原始 metadata 的 JSON 字符串。

同一块再次索引时使用 `upsert` 覆盖。删除时先按 `document_id` 找到相关记录，再删除它们。重新构造 `ChromaVectorStore` 并指向同一目录、同一 collection 后，已写入记录仍可查询。

## 三、场景：切换 Chroma 后端

```powershell
uv run ai-app index samples/rag_retrieval_notes.md --backend chroma --store .rag-chroma
uv run ai-app query "向量索引保存什么" --backend chroma --store .rag-chroma --top-k 2
```

默认仍是 FakeEmbedder，便于离线演示。若本地已有 BGE 模型，可以同时指定 `--embedder bge --model <本地模型目录>`。索引和查询必须使用同一种嵌入模型及相同向量维度。

在 Python 中可以删除一篇已授权文档：

```python
from ai_app.vector_store import ChromaVectorStore

store = ChromaVectorStore(".rag-chroma")
store.delete([document_id])
```

## 四、边界

- Chroma 持久化的是本地索引目录，不会自动同步到云端，也不会替代备份策略。
- collection 名称、索引目录和 embedding 模型是索引契约的一部分；换模型后应重建索引。
- 当前 CLI 提供 `index` 和 `query`。`delete()` 是存储层 API，批量管理命令不在本课范围。
- 数据库能加速或组织向量检索，但不能自动解决权限、数据分类或答案正确性。

## 五、总结

向量数据库把向量、正文和可追溯 metadata 放进持久化集合。抽象统一后，NumPy 与 Chroma 可以用同一套上层索引和查询流程。

## 六、小测

**1. 为什么 Chroma 记录要保存 `document_id`，而不只保存向量？**

- A. 为了让向量维度变大
- B. 为了追溯来源，并在查询和删除时按文档处理
- C. 因为 Chroma 不支持正文

<details>
<summary>答案</summary>

B。`document_id` 用于可追溯、白名单过滤和按文档删除；正文与向量不能代替它。

</details>

## 七、作业与答案

**作业：**用临时目录创建 Chroma store，写入两篇文档的块，重新打开 store 后查询，再删除其中一篇。写测试断言删除后只剩另一篇的结果。

<details>
<summary>参考答案</summary>

先 `upsert` 两组块和同维向量，重新构造同一路径、同 collection 的 store，确认查询成功。调用 `delete([first_document_id])` 后再查询，返回的每个 `result.chunk.document_id` 都应是第二篇文档的 ID。

</details>
