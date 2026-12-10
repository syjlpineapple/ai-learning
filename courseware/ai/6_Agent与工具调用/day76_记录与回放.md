---
kind: lesson
outline: [2, 2]
uses: ["事件序列","回放","日志脱敏"]
---

# Day 76：记录与回放

让一条 Agent 请求能凭运行 ID 找到每一步。

## 一、概念

事件记录序号、阶段、工具名、安全参数摘要、耗时和状态。回放测试用已保存或手工合成的工具结果驱动编排，避免重复执行或泄露原始输入。

## 二、演示

```python
events = [
    {"step": 1, "type": "tool_request", "tool": "add"},
    {"step": 2, "type": "tool_result", "status": "ok", "value": 9},
    {"step": 3, "type": "final", "status": "done"},
]
assert [event["step"] for event in events] == [1, 2, 3]
print([event["type"] for event in events])
print(next(event["value"] for event in events if event["type"] == "tool_result"))
```

```text
['tool_request', 'tool_result', 'final']
9
```

合成事件只记录教学计算值。实际业务结果可能包含敏感信息，回放材料应使用合成或获准脱敏的数据。

## 三、今天的作业

给 Day 69 添加事件收集器。用一个会在真实执行时抛错的工具替身验证回放只读取录制结果。加入请求 ID 和终止原因。

## 四、小测

**为什么回放默认不再次执行原工具？**

<details>
<summary>答案</summary>

重执行会产生外部副作用或不同结果，无法忠实还原当时决策。

</details>

<!-- 讲评：交作业后追加 -->
