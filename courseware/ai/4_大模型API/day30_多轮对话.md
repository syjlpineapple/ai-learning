---
kind: lesson
outline: [2, 2]
uses: ["会话历史","消息顺序","状态提交"]
---

# Day 30：多轮对话

在同一个进程里让应用记住上一轮消息。

## 一、概念

采用每次发送完整消息的 Chat Completions 接口时，应用自己保存历史。先创建候选历史，收到有效回答后再追加完整一轮。这样请求失败时，重试不会把同一条用户消息重复写入历史。

## 二、演示

```python
history = [{"role": "system", "content": "你是 Python 助教。"}]

def turn(question, complete):
    candidate = [*history, {"role": "user", "content": question}]
    answer = complete(candidate)
    history[:] = [*candidate, {"role": "assistant", "content": answer}]
    return answer

turn("记住变量叫 total。", lambda _: "好的。")
reply = turn("变量叫什么？", lambda messages: messages[1]["content"])
print([message["role"] for message in history])
print(reply)
```

```text
['system', 'user', 'assistant', 'user', 'assistant']
记住变量叫 total。
```

替身直接读历史中的第一个用户消息，便于确认调用者传了哪个上下文。

## 三、今天的作业

把 `turn` 接上 Day 26 请求函数，为两个会话保存不同列表。模拟一轮失败，确认原列表长度保持不变。按请求查看角色顺序，验证两个会话互相看不到历史。

## 四、小测

**为什么不能在请求开始前直接把 user 消息写入已提交历史？**

<details>
<summary>答案</summary>

请求失败后重试会重复添加同一句话。先构造候选列表可以在成功时一起提交一轮。

</details>

<!-- 讲评：交作业后追加 -->
