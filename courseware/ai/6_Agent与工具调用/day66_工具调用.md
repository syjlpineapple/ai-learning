---
kind: lesson
outline: [2, 2]
uses: ["工具调用","函数白名单","参数"]
---

# Day 66：工具调用

把 Day 45 的助手扩展到一个本地工具。模型返回工具名和参数，应用决定是否执行。

## 一、概念

工具描述让模型知道能请求什么。模型生成的调用只是数据。应用应按允许列表查找实现并校验参数，随后返回独立的成功或失败结果。今天只用两个整数求和。

## 二、演示

```python
import json

def dispatch(call):
    if call.get("name") != "add":
        return {"ok": False, "error": "unknown_tool"}
    args = json.loads(call["arguments"])
    if set(args) != {"a", "b"} or any(type(value) is not int for value in args.values()):
        return {"ok": False, "error": "invalid_arguments"}
    return {"ok": True, "value": args["a"] + args["b"]}

print(dispatch({"name": "add", "arguments": '{"a":2,"b":7}'}))
print(dispatch({"name": "missing", "arguments": "{}"}))
```

```text
{'ok': True, 'value': 9}
{'ok': False, 'error': 'unknown_tool'}
```

这里传入的 arguments 是本地构造的合法 JSON。第 67 天接住解析失败和错误形状。

## 三、今天的作业

写出加法工具的名称、用途和参数说明。给已知工具与未知工具补测试，确认未知名称没有调用任何实现。

## 四、小测

**模型返回了工具调用对象，工具已经运行了吗？**

<details>
<summary>答案</summary>

工具调用对象只是提案。应用通过校验并调用函数后，才会产生执行结果。

</details>

<!-- 讲评：交作业后追加 -->
