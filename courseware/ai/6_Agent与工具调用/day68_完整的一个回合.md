---
kind: lesson
outline: [2, 2]
uses: ["tool_call_id","工具结果","消息顺序"]
---

# Day 68：完整的一个回合

把工具输出交回模型，让它用结果回答用户。

## 一、概念

以 Chat Completions 为例，在历史里保留带 tool_calls 的 assistant 消息，再为每个调用追加 role 为 tool 的消息，并用 tool_call_id 对应原调用。工具响应内容可以是序列化的 JSON。

## 二、演示

```python
import json

messages = [{"role": "user", "content": "2 加 7 是多少？"}]
call = {"id": "call-1", "type": "function", "function": {
    "name": "add", "arguments": '{"a":2,"b":7}'
}}
messages.append({"role": "assistant", "tool_calls": [call]})
messages.append({"role": "tool", "tool_call_id": call["id"], "content": json.dumps({"value": 9})})
print([message["role"] for message in messages])
print(messages[-1]["tool_call_id"], json.loads(messages[-1]["content"])["value"])
```

```text
['user', 'assistant', 'tool']
call-1 9
```

第二次请求传入完整 messages。真实调用把 value 换成已验证工具输出。

## 三、今天的作业

让替身第一次返回调用，第二次读取 tool 消息后返回答复。模拟一次返回两条调用，断言每条调用都有独立工具消息。

## 四、小测

**为什么工具消息里需要 tool_call_id？**

<details>
<summary>答案</summary>

同一轮可能有多个调用，ID 将每份结果和对应请求关联。

</details>

[Chat Completions 消息与工具调用格式](https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create)

<!-- 讲评：交作业后追加 -->
