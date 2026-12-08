# 离线 RAG 文本、索引与检索底座

这个小项目把本地 UTF-8 文本处理成可追溯的 `Document`、`Chunk`，并提供离线 embedding、向量索引和相似度检索。它不调用 LLM，不生成答案，也不会下载模型。

## 当前能力与边界

- 只读取 UTF-8 与 UTF-8 BOM 的 `.txt`、`.md`、`.markdown`。PDF、未知类型和未知编码会给出中文错误。
- 文本清洗、固定窗口/Markdown 标题段落切块、稳定 ID 和冻结 metadata 保持原有行为。
- `FakeEmbedder` 完全离线、确定性，仅用于教学、测试和快速 CLI 演示。它不是语义模型。
- `BGEEmbedder` 仅从 `--model` 指定的本地目录或已缓存模型加载，并强制 `local_files_only=True`；文档原样编码，查询会添加 BGE 检索指令。
- `NumpyVectorStore` 用 `index.npz` 持久化向量和来源信息；`ChromaVectorStore` 使用 Chroma 持久化 collection。两者支持按文档 ID 写入、查询和删除。
- 相似度计算前就会应用文档 ID 白名单。空白名单不会放宽为全库检索。
- 本项目只检索并打印命中文本及来源，不具备 PDF 解析、联网下载、权限身份认证、日期授权策略或答案生成能力。

## 安装

在仓库根目录同步锁定依赖，或在 `ai_app/` 目录运行：

```powershell
uv sync
```

`uv.lock` 记录本项目已解析的 `numpy`、`sentence-transformers` 与 `chromadb` 的精确版本。BGE 模型文件本身不随仓库分发，必须由使用者事先放入本地模型目录或本地缓存。

## 命令行

### 保留原来的读取与切块检查

旧入口没有变化：

```powershell
uv run ai-app samples/offline_rag_notes.md --mode markdown --chunk-size 80 --overlap 10
```

### 使用 FakeEmbedder 建立并查询本地索引

下面使用仓库内自编公开示例，不读取外部资料：

```powershell
uv run ai-app index samples/rag_retrieval_notes.md --store .rag-index --mode markdown
uv run ai-app query "Python 单元测试" --store .rag-index --top-k 2
```

`index` 输出的“文档 ID”可以用于白名单。白名单在向量打分前生效：

```powershell
uv run ai-app query "权限" --store .rag-index --allow-document-id <文档_ID>
```

### 使用本地 BGE 与 Chroma

BGE 不会联网下载。`--model` 必须指向已存在的模型目录，或是已在本地 Hugging Face 缓存中的模型名：

```powershell
uv run ai-app index samples/rag_retrieval_notes.md --backend chroma --store .rag-chroma --embedder bge --model D:\models\bge-small-zh-v1.5
uv run ai-app query "怎样限制资料访问范围" --backend chroma --store .rag-chroma --embedder bge --model D:\models\bge-small-zh-v1.5
```

## 验证

```powershell
uv run pytest
uv run ruff check .
```

## 目录

```text
src/ai_app/
  embeddings.py    # Embedder 协议、FakeEmbedder、离线 BGEEmbedder
  vector_store.py  # NumPy/Chroma 持久化存储和检索
  reader.py        # 格式和编码边界
  text.py          # 幂等清洗
  models.py        # Document、Chunk
  splitter.py      # 两种切块策略
  cli.py           # 旧检查入口与 index/query 子命令
samples/           # 自编公开示例
 tests/            # 单元测试
```
