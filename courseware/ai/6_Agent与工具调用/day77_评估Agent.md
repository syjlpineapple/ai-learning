---
kind: lesson
outline: [2, 2]
uses: ["成功率","平均步数","拒绝正确率"]
---

# Day 77：评估 Agent

同一任务集上比较手写流程和 Agent。

## 一、概念

两种流程共用任务与通过条件。分别报告任务成功率、禁止操作的正确拒绝率、步数和成本。拒绝是某些样例的预期成功，按同一个判定函数评分。

## 二、演示

```python
cases = [
    {"expected": "done", "actual": "done", "steps": 2},
    {"expected": "denied", "actual": "denied", "steps": 1},
    {"expected": "done", "actual": "limit", "steps": 3},
]
correct = sum(case["expected"] == case["actual"] for case in cases)
denials = [case for case in cases if case["expected"] == "denied"]
print(f"correct={correct}/{len(cases)}")
print(f"denied={sum(case['actual'] == 'denied' for case in denials)}/{len(denials)}")
print(f"mean_steps={sum(case['steps'] for case in cases)/len(cases):.1f}")
```

```text
correct=2/3
denied=1/1
mean_steps=2.0
```

整理报告时保留分母，并将失败的步骤耗用计入总体平均。

## 三、今天的作业

做 8 条小评测，覆盖计算、检索、无资料、越权、工具故障。用同一评测表记录两种流程的输出，分析至少一个失败而非只报平均。

## 四、小测

**把失败任务从平均步数中剔除，会遗漏什么？**

<details>
<summary>答案</summary>

高成本的超时和循环可能恰好集中在失败样例，剔除会低估整体资源消耗。

</details>

<!-- 讲评：交作业后追加 -->
