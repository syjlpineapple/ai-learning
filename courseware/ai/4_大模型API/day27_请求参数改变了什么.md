---
kind: lesson
outline: [2, 2]
uses: ["temperature","top_p","输出长度"]
---

# Day 27：请求参数改变了什么

沿用 Day 26 的请求函数，给它增加可选生成参数。

## 一、概念

`temperature` 改变候选 token 分布的尖锐程度，`top_p` 按累计概率保留候选集合。输出上限约束生成长度。每次只改变一种参数，先查当前模型是否支持它以及上限字段叫什么。统计长度终止比例时保留请求次数。

## 二、演示

```python
runs = [
    {"temperature": 0.2, "cap": 32, "finish_reason": "stop"},
    {"temperature": 0.2, "cap": 32, "finish_reason": "length"},
    {"temperature": 0.2, "cap": 128, "finish_reason": "stop"},
    {"temperature": 0.2, "cap": 128, "finish_reason": "stop"},
]
for cap in (32, 128):
    group = [row for row in runs if row["cap"] == cap]
    stopped_at_limit = sum(row["finish_reason"] == "length" for row in group)
    print(f"{cap}: {stopped_at_limit}/{len(group)}")
```

```text
32: 1/2
128: 0/2
```

这组固定记录只演示汇总，真实服务可能因模型或供应商不同返回其他终止原因。

## 三、今天的作业

固定中文问题、模型、`top_p` 和输出上限，低、高温度各收集 5 次。再固定温度，只改上限，每组各收集 5 次。提交参数、输出 token 数、终止原因和重复情况。有计费限制时使用离线记录练习汇总。

## 四、小测

**为什么不要同时把 temperature 调高、把 top_p 调低？**

<details>
<summary>答案</summary>

两项一起改时，无法从差异中判断各自影响。

</details>

[Chat Completions 参数与返回字段](https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create)

<!-- 讲评：交作业后追加 -->
