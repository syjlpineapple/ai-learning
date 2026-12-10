---
kind: lesson
outline: [2, 2]
uses: ["截止时间","并发预算","工具失败"]
---

# Day 70：防止失控

把循环上限扩展成可测试的运行预算。

## 一、概念

为每个任务定义模型回合数、工具调用次数和总期限。用单调时钟计算剩余时间，将它传给真正支持超时的调用。同步阻塞工具需要自身超时或隔离运行，单纯检查时钟无法打断正在运行的函数。

## 二、演示

```python
def before_call(turns, max_turns, now, deadline):
    if turns >= max_turns:
        return "step_limit", 0
    remaining = deadline - now
    if remaining <= 0:
        return "timeout", 0
    return "ready", remaining

for state in [(1, 3, 8, 10), (3, 3, 8, 10), (1, 3, 10, 10)]:
    print(before_call(*state))
```

```text
('ready', 2)
('step_limit', 0)
('timeout', 0)
```

传入固定时刻方便单测，无需真的等待。

## 三、今天的作业

在 Day 69 循环加入固定时钟和耗尽预算的测试。模拟一个工具超时和一个工具返回无效数据，确认下一轮模型不会被默默调用。

## 四、小测

**限制模型回合数能限制单次调用阻塞多久吗？**

<details>
<summary>答案</summary>

不能。每个调用需要单独超时或可取消机制，并遵守任务剩余时间。

</details>

<!-- 讲评：交作业后追加 -->
