---
kind: lesson
outline: [2, 2]
time: 45 分钟
uses: [NumPy, 余弦相似度, Top-K, 归一化, 白名单]
---

# Day 52：相似度检索

今天不用数据库，先用 NumPy 手写一次“谁和问题最接近”的排序。看清这个过程后，向量数据库只是把同一件事做得更适合大量数据。

## 一、理论：比较方向，而不是文本长度

两个向量 `q` 和 `d` 的余弦相似度是：

```text
cos(q, d) = (q · d) / (||q|| × ||d||)
```

项目在写入和查询时都做 L2 归一化。归一化后向量长度是 1，余弦相似度就等于点积：

```python
score = np.dot(query_vector, document_vector)
```

分数越大，方向越接近。取最高的 `Top-K` 个结果，才把少量原文交给下一步查看。

## 二、原理：过滤必须先于打分

`NumpyVectorStore.query()` 的顺序是：

```text
查询向量 + 文档 ID 白名单
        ↓
先选允许的 Chunk
        ↓
只对候选 Chunk 计算点积
        ↓
按 分数降序、Chunk ID 升序 排序，取 Top-K
```

白名单为空时直接返回空结果。它不能被理解成“没有限制”；未知文档 ID 也不能回退成全库。这是检索层的访问边界，不是界面把敏感结果藏起来。

## 三、场景：查看 Top-K 与来源

```powershell
uv run ai-app index samples/rag_retrieval_notes.md --store .rag-index
uv run ai-app query "怎样写 Python 测试" --store .rag-index --top-k 2
```

输出包括分数、文档 ID、来源、标题路径和内容。若 `top-k` 大于实际候选数，只会返回实际命中的数量；`top-k` 必须大于 0。

可以把 `index` 输出的文档 ID 传给查询：

```powershell
uv run ai-app query "权限" --store .rag-index --allow-document-id <文档_ID>
```

## 四、边界

- 余弦相似度衡量向量方向，不验证事实，也不等于回答质量。
- NumPy 后端会把全部已授权向量载入内存，适合教学和小型资料，不适合海量检索。
- 同分时按稳定 Chunk ID 排序，让结果可重复；浮点分数仍应使用近似比较测试。
- 当前白名单的主体是 `document_id`。用户、角色和租户映射需要由上层身份系统明确提供，不能靠文件名猜测。

## 五、总结

相似度检索的核心是“归一化 → 点积 → 排序 → Top-K”。安全要求改变了顺序：先缩小到允许的候选集合，再计算相似度。

## 六、小测

**1. 为什么不能先检索全库，再在显示结果前过滤未授权文档？**

- A. 因为这样会少显示一条结果
- B. 因为未授权内容已经参与了召回和排序，检索层边界被绕过
- C. 因为 NumPy 不支持筛选

<details>
<summary>答案</summary>

B。权限筛选应当限制候选集合，不能仅隐藏已经计算过的结果。

</details>

## 七、作业与答案

**作业：**建立一个含两篇文档的 NumPy 索引，用只含第二篇文档 ID 的白名单查询。断言返回结果都属于第二篇文档。

<details>
<summary>参考答案</summary>

调用 `query(vector, top_k=2, allowed_document_ids=[second_document_id])`。即使查询向量更接近第一篇文档，结果也只能包含第二篇文档的块；白名单应在点积之前应用。

</details>
