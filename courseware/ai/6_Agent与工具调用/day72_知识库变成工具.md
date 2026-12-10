---
kind: lesson
outline: [2, 2]
uses: ["RAG","最小权限","引用"]
---

# Day 72：知识库变成工具

把 Day 63–65 的知识库查询接到 Day 66 的工具注册表。

## 一、概念

工具参数只收查询和受限数量的结果。主体由服务端从请求身份取得，沿用已有 PolicyResolver 和检索过滤。返回片段只能来自授权范围，引用由检索结果携带。

## 二、演示

```python
def knowledge_tool(question, top_k, *, principal, search):
    if not question.strip() or not 1 <= top_k <= 3:
        raise ValueError("查询参数无效")
    hits = search(question, top_k=top_k, principal=principal)
    return {"status": "found" if hits else "insufficient_context", "citations": hits}

def fixture(question, *, top_k, principal):
    return ["testing.md"][:top_k] if principal == "learner" else []

for principal in ("learner", "guest"):
    print(knowledge_tool("如何测试空列表？", 1, principal=principal, search=fixture))
```

```text
{'status': 'found', 'citations': ['testing.md']}
{'status': 'insufficient_context', 'citations': []}
```

实际接入时，参照 `ai_app/src/ai_app/cli.py` 的检索流程从策略与 manifest 得出 allowed_document_ids。示例只验证工具层传递主体及返回状态。

## 三、今天的作业

用 Day 64 已建样例索引写适配函数。对 learner 与未知主体发同一查询，检查无授权时模型收不到片段。对模型传入 principal 的参数尝试断言校验拒绝。

## 四、小测

**为什么不让模型指定 principal？**

<details>
<summary>答案</summary>

身份来自已经认证的应用请求。模型提案里的字符串不能赋予文档访问权限。

</details>

<!-- 讲评：交作业后追加 -->
