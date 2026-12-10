---
kind: lesson
outline: [2, 2]
uses: ["循环","结束条件","工具结果"]
---

# Day 69：多步骤任务

让助手完成需要两次计算的任务。

## 一、概念

每次模型回合决定要返回结果还是继续请求工具。应用把工具结果交回下一回合，同时设置循环上限。例子依次计算小计和总计，模型由固定序列替代。

## 二、演示

```python
def run(proposals, max_turns):
    values = []
    for _, proposal in zip(range(max_turns), proposals):
        kind, value = proposal
        if kind == "final":
            return "done", values[-1] if values else None
        if kind != "add":
            return "unknown_tool", None
        a, b = value
        values.append(a + b)
    return "limit", None

plan = [("add", (2, 7)), ("add", (9, 3)), ("final", None)]
print(run(plan, 4))
print(run(plan, 2))
```

```text
('done', 12)
('limit', None)
```

固定方案只展示回合预算。业务实现由下一次 complete 调用读取当前工具消息来生成下一步。

## 三、今天的作业

把计划替身改成按历史选择下一步。覆盖直接答复、两步任务、未知工具与步骤用尽。定义是按模型回合还是工具次数计数。

## 四、小测

**两次工具调用后返回最终答案，最多需要几个模型回合？**

<details>
<summary>答案</summary>

单次只提议一个工具时，两个调用回合加一个最终答复回合。

</details>

<!-- 讲评：交作业后追加 -->
