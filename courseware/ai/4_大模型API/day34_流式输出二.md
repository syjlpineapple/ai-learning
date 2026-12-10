---
kind: lesson
outline: [2, 2]
uses: ["流状态","超时","会话历史"]
---

# Day 34：流式输出（二）

今天让流式界面区分回答完成与中途断开。

## 一、概念

流结束需要有协议规定的成功标记。连接结束、读取超时或达到输出上限应保留独立状态。可以向用户展示已有片段并标记中断，提交到会话历史前则需要确认成功。

## 二、演示

```python
def assemble(events):
    parts = []
    for kind, value in events:
        if kind == "text":
            parts.append(value)
        if kind in {"done", "error", "length"}:
            return kind, "".join(parts)
    return "interrupted", "".join(parts)

partial = [("text", "第一段")]
print(assemble([*partial, ("done", None)]))
print(assemble(partial))
print(assemble([*partial, ("length", None)]))
```

```text
('done', '第一段')
('interrupted', '第一段')
('length', '第一段')
```

同样的文字可以对应三种状态。网络层把读取异常转换为 error，并在流上下文退出时释放连接。

## 三、今天的作业

构造成功、首段前失败、首段后中断和长度终止四种输入。为每种写断言，确保重试从新缓冲区开始，失败回答不会进 Day 30 的历史。

## 四、小测

**流一断开就自动拼上下一次请求的输出，会发生什么？**

<details>
<summary>答案</summary>

重试可能从开头重新生成，拼起来会重复或矛盾。应建立新请求并保留独立状态。

</details>

<!-- 讲评：交作业后追加 -->
