---
kind: lesson
outline: [2, 2]
time: 45 分钟
uses: [embedding, Embedder, FakeEmbedder, BGE, local_files_only]
---

# Day 51：调用 embedding

今天把文本块变成向量。向量只是用于比较文本的数字表示，它既不是答案，也不是权限判断。

## 一、理论：为什么检索不能只比较原字符串

问题“怎么写单元测试”和资料“Python 项目使用 pytest”字面不完全一样，却可能在说同一件事。embedding 把文本编码为固定长度的数字向量。后续步骤比较向量的方向，就能把相近的文本排在前面。

完整链路变成：

```text
文件 → Document → Chunk → 文档向量 → 向量索引
问题 → 查询向量 ───────────────────────→ 相似度检索
```

Day 46-50 负责前半段的文本契约。今天只补上“Chunk → 文档向量”和“问题 → 查询向量”。

## 二、原理：同一空间，两个入口

项目定义了 `Embedder` 协议：

```python
class Embedder(Protocol):
    dimension: int

    def embed_documents(self, texts: Sequence[str]) -> np.ndarray: ...
    def embed_query(self, text: str) -> np.ndarray: ...
```

两种方法必须产出同一维度、可比较的向量，但它们表达的角色不同：文档是在“被找到”，查询是在“提出要找什么”。`BGEEmbedder` 保留文档原文，对查询追加 BGE 的检索指令；这是模型使用约定，不是把指令写进原始资料。

`FakeEmbedder` 用稳定哈希构造归一化向量。它零网络、可重复，适合测试和观察完整管道；它不理解中文语义，不能用于真实效果评估。

## 三、场景：先跑通离线索引

仓库的 `rag_retrieval_notes.md` 是自编公开样例，可用默认 FakeEmbedder 运行：

```powershell
uv run ai-app index samples/rag_retrieval_notes.md --store .rag-index --mode markdown
uv run ai-app query "Python 单元测试" --store .rag-index
```

真实 BGE 模型必须已经在本地，命令不会下载：

```powershell
uv run ai-app index samples/rag_retrieval_notes.md --embedder bge --model D:\models\bge-small-zh-v1.5
```

构造 `BGEEmbedder` 时传入 `local_files_only=True`。目录不存在或缓存没有模型会失败并提示准备本地模型，而不是悄悄联网。

## 四、边界

- embedding 只产生数字向量，不会读取网页、外卖订单或任何外部资料。
- BGE 的首次模型准备不在命令中自动完成；模型文件不提交到代码仓库。
- 向量相近不是事实正确，也不表示用户有权查看那段资料。
- FakeEmbedder 的结果只用于管道验证，不应用于质量结论。

## 五、总结

`Embedder` 把具体模型隔离在统一接口后面。先用 FakeEmbedder 验证可重复的离线流程，再用本地 BGE 提高语义检索质量。

## 六、小测

**1. 为什么 `embed_documents()` 和 `embed_query()` 不能随意使用不同维度？**

- A. 因为向量索引只保存字符串
- B. 因为后续相似度计算要求它们在同一坐标空间
- C. 因为 BGE 不支持查询

<details>
<summary>答案</summary>

B。检索要比较查询和文档的向量；维度不同无法计算可比的相似度。

</details>

## 七、作业与答案

**作业：**用默认 FakeEmbedder 给公开样例建索引，再查询“权限边界”。记录命中的块标题和来源。

<details>
<summary>参考答案</summary>

运行 `index` 后再运行 `query "权限边界" --store .rag-index`。输出应包含命中数、文档 ID、来源、标题路径和正文。FakeEmbedder 的排序不代表语义质量，但来源必须能追溯。

</details>
