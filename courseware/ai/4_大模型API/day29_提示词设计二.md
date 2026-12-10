---
kind: lesson
outline: [2, 2]
uses: ["少样本","任务分解","拒答"]
---

# Day 29：提示词设计（二）

上一课定义了标签，今天专门处理信息不足与评价冲突。

## 一、概念

少样本示例为决策规则提供具体边界。把任务拆成检查证据和作决定两步，输出可核验的短摘录或 unknown。评估样例保留在提示词之外，免得把照抄示例算作泛化。

## 二、演示

```python
examples = [
    {"review": "包装破了", "label": "negative", "evidence": "包装破了"},
    {"review": "下单了", "label": "unknown", "evidence": None},
]
evaluation = {"review": "正在配送", "expected": "unknown"}
assert evaluation["review"] not in {item["review"] for item in examples}
print([item["label"] for item in examples], evaluation["expected"])
```

```text
['negative', 'unknown'] unknown
```

这是提示样例与评估样例的分离检查。

## 三、今天的作业

写 2 条正反示例和 1 条 unknown 示例。另留 6 条不重叠的评估评论，用同一个模型比较加示例前后的正确率和误拒答数。标记每次误判所需的规则。

## 四、小测

**评论只写了“订单已提交”，能给出配送体验标签吗？**

<details>
<summary>答案</summary>

现有文字只支持下单状态。应返回 unknown，并让证据字段为空。

</details>

<!-- 讲评：交作业后追加 -->
