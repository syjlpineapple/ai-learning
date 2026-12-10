---
kind: lesson
outline: [2, 2]
uses: ["数据最小化","日志字段","密钥"]
---

# Day 41：敏感信息

先决定哪些数据可以进模型请求，以及哪些字段可以进日志。

## 一、概念

用字段白名单构造提示载荷，不把整个业务对象直接序列化。日志记录请求 ID、耗时、状态，省略密钥、个人信息和完整对话。调试时也沿用同一规则。

## 二、演示

```python
ticket = {"category": "物流", "email": "demo@example.invalid", "api_key": "demo-only"}
prompt_data = {"category": ticket["category"]}
event = {"request_id": "req-1", "status": "ok", "elapsed_ms": 12}
print(prompt_data)
print(sorted(event))
```

```text
{'category': '物流'}
['elapsed_ms', 'request_id', 'status']
```

两个输出都只包含各自用途需要的字段。

## 三、今天的作业

写一个白名单转换函数，为多余字段、缺少必需字段和异常路径加测试。检查 HTTP 客户端的异常、应用日志和调试输出中是否会出现虚构标记值。

## 四、小测

**删除日志里的 api_key 字段就足够了吗？**

<details>
<summary>答案</summary>

还应检查 Authorization、嵌套原始载荷与异常文本。白名单比逐个遗漏字段后再修补更可控。

</details>

<!-- 讲评：交作业后追加 -->
