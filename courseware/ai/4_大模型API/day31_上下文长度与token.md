---
kind: lesson
outline: [2, 2]
uses: ["上下文窗口","token","历史裁剪"]
---

# Day 31：上下文长度与 token

对话越来越长时，先为新请求留出空间。

## 一、概念

窗口预算应纳入输入消息、包装开销和预留输出。用目标模型对应的 tokenizer 或服务商计数接口估算，并用实测 prompt token 数校准。示例给每个完整历史回合一个固定开销，优先保留连续的最近回合。

## 二、演示

```python
def keep_recent(turns, remaining):
    selected = []
    for label, cost in reversed(turns):
        if cost > remaining:
            break
        selected.append(label)
        remaining -= cost
    return list(reversed(selected))

context_limit = 100
system_and_question = 30
reserve_output = 20
turns = [("第一轮", 25), ("第二轮", 20), ("第三轮", 22)]
print(keep_recent(turns, context_limit - system_and_question - reserve_output))
```

```text
['第二轮', '第三轮']
```

预算剩 50，最近两轮合计 42。剪裁粒度是完整回合。

## 三、今天的作业

给无历史、最长历史和单条输入超窗三个场景写测试。为当前模型找一个计数方法，比较中文、英文与代码的计数。失败时提示用户缩短输入。

## 四、小测

**如果最后一轮单独就超过历史预算，能否跳过它继续塞更早的消息？**

<details>
<summary>答案</summary>

本策略保留连续后缀，遇到超限即停止。跳过去会留下时间上断开的上下文。

</details>

[OpenAI 的 token 计数说明](https://help.openai.com/en/articles/4936856-understanding-and-counting-tokens)

<!-- 讲评：交作业后追加 -->
