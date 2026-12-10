---
kind: lesson
outline: [2, 2]
uses: ["HTTP 状态码","退避","限流"]
---

# Day 37：大模型的错误处理

把 Day 15–16 的错误分类接进模型客户端。

## 一、概念

401 常意味着认证设置需要修正，400 常意味着请求需要修改。429 根据服务定义可能是暂时限速或配额耗尽。暂时错误可按 Retry-After 或退避重试，并设置尝试与时间预算。超时后服务端可能已经处理过请求，自动重试要考虑重复费用。

## 二、演示

```python
def next_action(status, attempt, retry_after=None):
    if status == 200:
        return "ok", None
    if status not in {429, 502, 503, 504} or attempt >= 3:
        return "stop", None
    delay = max(0, retry_after) if retry_after is not None else 2 ** (attempt - 1)
    return ("retry", delay) if delay <= 8 else ("stop", None)

for status, attempt, delay in [(401, 1, None), (429, 1, 3), (503, 2, None), (429, 3, 3)]:
    print(status, next_action(status, attempt, delay))
```

```text
401 ('stop', None)
429 ('retry', 3)
503 ('retry', 2)
429 ('stop', None)
```

本例把 Retry-After 预先转换成秒。实接时解析 HTTP 日期或秒数，若服务明确返回额度耗尽则直接停止。

## 三、今天的作业

用 mock 模拟 401、429 后成功、持续 503 与超时。注入等待函数，测试时只记录退避秒数。加上总截止时间和明确失败状态。

## 四、小测

**第三次仍返回 429 时，要继续等待到成功吗？**

<details>
<summary>答案</summary>

应按尝试预算停止，将可读错误返回给上层。

</details>

<!-- 讲评：交作业后追加 -->
