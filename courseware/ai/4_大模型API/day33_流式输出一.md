---
kind: lesson
outline: [2, 2]
uses: ["SSE","delta","流式输出"]
---

# Day 33：流式输出（一）

把完整回答改成收到一段就显示一段。

## 一、概念

Chat Completions 的流式响应通过 SSE 传输增量。数据片段可能只有角色或结束信息，也可能没有 choices。下面的输入是已经组帧的样例数据，不把网络字节块当成 SSE 事件。

## 二、演示

```python
import json

events = [
    '{"choices":[{"delta":{"role":"assistant"}}]}',
    '{"choices":[{"delta":{"content":"你好"}}]}',
    '{"choices":[{"delta":{"content":"！"}}]}',
    '{"choices":[]}',
    '[DONE]',
]
for data in events:
    if data == "[DONE]":
        break
    choices = json.loads(data).get("choices", [])
    if choices:
        fragment = choices[0]["delta"].get("content")
        if fragment:
            print(fragment, end="", flush=True)
print()
```

```text
你好！
```

角色事件与空 choices 都没有可显示文本。联网时使用 SDK 或经过测试的 SSE 解码器，并按服务文档取增量。

## 三、今天的作业

在模拟流中加入空内容与结束事件，确认界面只显示文本。联网选做时测首段文本耗时与总耗时，记录为两项。

## 四、小测

**为什么不能对每个 SSE 事件直接访问 choices[0].delta.content？**

<details>
<summary>答案</summary>

空 choices、角色或结束事件可能没有这一路径。先检查事件形状。

</details>

[OpenAI 流式响应指南](https://developers.openai.com/api/docs/guides/streaming-responses)

<!-- 讲评：交作业后追加 -->
