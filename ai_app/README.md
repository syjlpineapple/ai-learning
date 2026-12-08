# 离线文本 RAG 底座

这是一个新建的、纯离线的文本处理底座。仓库中原先没有可运行的 AI RAG 项目，因此本次没有在既有检索或生成链路上扩展。

当前实现只负责把本地文本变成带来源信息的 `Document` 和 `Chunk`：

- 只读取 UTF-8 与 UTF-8 BOM 的 `.txt`、`.md`、`.markdown` 文件。
- PDF、未知扩展名、未知编码会返回可行动的中文错误。
- `Document`、`Chunk` 是不可变 dataclass，包含稳定 ID、来源、标题/标题路径、冻结 metadata、正文与内容摘要。
- 清洗规则可重复执行而结果不变：统一换行、删除 NUL、删除行尾空白、合并多余空行。
- 支持固定字符窗口（带 overlap）和 Markdown 标题下的段落切块；过长段落回退到固定窗口。

## 明确不在本次范围

这里**没有** embedding、向量数据库、相似度检索、LLM、网络 API、PDF 解析或答案生成。因此它不是完整 RAG 应用，不能声称已经完成“检索”或“生成”。

## 运行

在 `ai_app/` 目录执行：

```powershell
uv run ai-app samples/offline_rag_notes.md --mode markdown --chunk-size 80 --overlap 10
uv run pytest
uv run ruff check .
```

也可以使用模块入口：

```powershell
uv run python -m ai_app samples/offline_rag_notes.txt --mode fixed
```

## 目录

```text
src/ai_app/
  reader.py    # 格式和编码边界
  text.py      # 幂等清洗
  models.py    # Document、Chunk
  splitter.py  # 两种切块策略
  cli.py       # 最小命令行
samples/       # 自编公开示例
 tests/        # 单元测试
```

稳定 ID 根据来源、内容摘要、偏移和块内容计算。相同输入与参数会得到相同的文档和块标识；内容或来源变化会产生新的标识。
