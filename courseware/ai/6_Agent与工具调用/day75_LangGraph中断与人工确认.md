---
kind: lesson
outline: [2, 2]
uses: ["interrupt","检查点","thread_id"]
---

# Day 75：LangGraph：中断与人工确认

实现暂停后继续的摘要预览。

## 一、概念

interrupt 保存图状态并把确认信息交给调用方。恢复使用同一 thread_id 和 Command(resume=...)。恢复时当前节点从头执行，因此将副作用放在批准之后并保证幂等。内存检查点适合课堂实验。

## 二、演示

```python
from typing import TypedDict
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

class State(TypedDict):
    summary: str
    status: str

def approval(state: State):
    decision = interrupt({"preview": state["summary"]})
    return {"status": "approved" if decision is True else "denied"}

graph = StateGraph(State)
graph.add_node("approval", approval)
graph.add_edge(START, "approval")
graph.add_edge("approval", END)
app = graph.compile(checkpointer=InMemorySaver())
config = {"configurable": {"thread_id": "preview-1"}}
paused = app.invoke({"summary": "本地演示"}, config)
print(paused["__interrupt__"][0].value)
print(app.invoke(Command(resume=False), config)["status"])
```

```text
{'preview': '本地演示'}
denied
```

确认信息只用于演示。实际恢复前校验调用者身份与审批绑定。

## 三、今天的作业

分别用两个 thread_id 测试批准、拒绝。记录暂停载荷与恢复结果。增加一个只在批准后运行的无副作用节点，并测试拒绝时该节点未执行。

## 四、小测

**暂停前执行一次写操作，恢复时会怎样？**

<details>
<summary>答案</summary>

恢复会重新从节点入口运行，写操作可能重复。把副作用放到批准后并设计去重。

</details>

[LangGraph Interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts)

<!-- 讲评：交作业后追加 -->
