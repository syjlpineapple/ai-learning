---
kind: lesson
outline: [2, 2]
uses: ["LangGraph","StateGraph","节点"]
---

# Day 73：LangGraph 入门

把查询整理和结果展示写成两个图节点。

## 一、概念

图的状态包含节点间共享的数据。节点接收状态并返回更新，边决定执行顺序。练习依赖可在 `ai_app` 下用 `uv add langgraph` 安装。

## 二、演示

```python
from typing import TypedDict
from langgraph.graph import END, START, StateGraph

class State(TypedDict):
    question: str
    answer: str

def normalize(state: State):
    return {"question": state["question"].strip()}

def render(state: State):
    return {"answer": f"收到：{state['question']}"}

graph = StateGraph(State)
graph.add_node("normalize", normalize)
graph.add_node("render", render)
graph.add_edge(START, "normalize")
graph.add_edge("normalize", "render")
graph.add_edge("render", END)
print(graph.compile().invoke({"question": "  如何测试？  "})["answer"])
```

```text
收到：如何测试？
```

节点返回的更新只覆盖对应字段，其余字段在状态里保留。

## 三、今天的作业

在图中插入一个本地计算节点，让 render 读取状态中的计算结果。记录节点顺序，并对相同输入跑两遍检查结果。

## 四、小测

**节点要每次返回完整状态吗？**

<details>
<summary>答案</summary>

可以只返回本节点改动的字段。字段合并方式由状态定义和 reducer 决定。

</details>

[LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/graph-api)

<!-- 讲评：交作业后追加 -->
