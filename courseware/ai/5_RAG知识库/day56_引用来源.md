---
kind: lesson
outline: [2, 2]
time: 45 分钟
uses: [Citation, SearchResult, Chunk, source, offset, 可追溯性]
---

# Day 56：引用来源

今天让回答携带可验证的来源。引用不是让模型凭记忆编一个文件名，而是程序从实际 `SearchResult` 生成的结构化数据。

## 一、理论：答案为什么需要引用

RAG 的价值不只在“说一句话”，还在于读者能回到原资料检查依据。`Chunk` 早已保存 `source`、`title_path`、`start_offset` 和 `end_offset`。`Citation` 复制这些字段，并保留本次检索分数。

```text
SearchResult.chunk
     ↓ 程序创建
Citation(chunk_id, document_id, source, 标题路径, 偏移, score)
```

## 二、原理：来源必须来自真实检索结果

`Citation.from_search_result(result)` 是唯一的正常构造路径。`Answer.citations` 的顺序与实际送给客户端的上下文一致。回答规则检查会把每条引用与本次的 `SearchResult` 比较：不存在的块 ID、不同来源或不同偏移都会失败。

CLI 会打印：

```text
[1] 分数：0.8123 | 文档 ID：...
    来源：samples/rag_retrieval_notes.md | 标题：... | 范围：12:80
```

这说明引用的是哪一段资料，不表示相似度分数就是置信度或事实正确率。

## 三、场景：查看 ask 的引用

```powershell
uv run ai-app ask "怎样限制资料访问范围" --store .rag-index --top-k 2
```

读取“引用数”和每条的来源、标题、范围。再用相同的索引和问题重复运行，引用顺序应保持稳定。

## 四、边界

- 引用只能证明“这段资料被检索并送入上下文”，不能自动证明回答逐字正确。
- 同一文档可切成多个块，文档 ID 相同不代表引用的是同一段。
- 拒答结果没有引用，不能为了界面完整而伪造一条来源。
- 文件路径本身不是权限证明，真实系统仍需 Day 54 的授权边界。

## 五、总结

可信引用由程序从实际检索结果构造。把引用做成数据结构，才可以在 CLI、测试和界面中一致展示与验证。

## 六、小测

**模型回答中写了一个不存在的文件名，能把它当引用吗？**

<details><summary>答案</summary>

不能。引用必须和当前 `SearchResult` 中的块、来源和偏移相匹配。

</details>

## 七、作业与答案

**作业：**为一个两段 Markdown 文档建索引，查询后记录引用的 `source` 与范围。

<details><summary>参考答案</summary>

引用字段来自命中的 `Chunk`。应能用 `source` 打开文件，并用偏移确认是对应的文本范围。

</details>
