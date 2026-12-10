---
kind: lesson
outline: [2, 2]
uses: ["条件边","状态","拒答"]
---

# Day 74：LangGraph：状态与分支

给 Day 73 的图加一条资料不足分支。

## 一、概念

条件边读取当前状态并返回路由名，节点自身仍负责更新数据。先用固定证据状态，验证存在资料时渲染、缺资料时拒答。

## 二、演示

```python
from typing import TypedDict
from langgraph.graph import END, START, StateGraph

class State(TypedDict):
    has_evidence: bool
    answer: str

def route(state: State):
    return "render" if state["has_evidence"] else "decline"

graph = StateGraph(State)
graph.add_node("decide", lambda _: {})
graph.add_node("render", lambda _: {"answer": "引用资料回答"})
graph.add_node("decline", lambda _: {"answer": "资料不足"})
graph.add_edge(START, "decide")
graph.add_conditional_edges("decide", route, {"render": "render", "decline": "decline"})
graph.add_edge("render", END)
graph.add_edge("decline", END)
app = graph.compile()
for has_evidence in (False, True):
    print(app.invoke({"has_evidence": has_evidence})["answer"])
```

```text
资料不足
引用资料回答
```

接入查询工具时，has_evidence 应来自授权检索结果与覆盖判定。

## 三、今天的作业

接入 Day 72 工具，并为未授权、无命中和有引用三种状态写断言。画出节点、状态字段和两条路径。

## 四、小测

**条件边是否适合顺便执行一次网络检索？**

<details>
<summary>答案</summary>

把检索放在独立节点，以便重试、测试和记录；条件边读取检索结果来选路。

</details>

[LangGraph 条件边](https://docs.langchain.com/oss/python/langgraph/graph-api#conditional-edges)

<!-- 讲评：交作业后追加 -->
