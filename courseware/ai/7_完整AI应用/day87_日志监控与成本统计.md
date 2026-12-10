---
kind: lesson
outline: [2, 2]
uses: ["结构化日志","延迟","usage"]
---

# Day 87：日志、监控与成本统计

给每次助手调用记一条可汇总的事件。

## 一、概念

计时用单调时钟，日志记录状态、请求 ID、模型和 usage。计数缺失应标成未知，错误分类应兼顾重试次数与最终状态。计算成本前记录价格版本与单位。

## 二、演示

```python
import json

def event(request_id, start, end, status, usage):
    return {
        "request_id": request_id,
        "elapsed_ms": round((end - start) * 1000),
        "status": status,
        "output_tokens": None if usage is None else usage["completion_tokens"],
    }

for row in (
    event("r1", 0, 0.125, "ok", {"completion_tokens": 12}),
    event("r2", 0, 0.5, "timeout", None),
):
    print(json.dumps(row, sort_keys=True))
```

```text
{"elapsed_ms": 125, "output_tokens": 12, "request_id": "r1", "status": "ok"}
{"elapsed_ms": 500, "output_tokens": null, "request_id": "r2", "status": "timeout"}
```

计时输入固定，便于验证事件结构。实际调用用 perf_counter 获取时刻。

## 三、今天的作业

汇总一次固定测试会话的请求次数、错误率、延迟和已知费用。给未知 usage 单列数量；增加一项测试，确保密钥和提示词没有出现在日志中。

## 四、小测

**超时响应没有 usage，应当按零 token 计费吗？**

<details>
<summary>答案</summary>

记录未知。服务商可能已处理请求，不能用缺失数据推断零消耗。

</details>

<!-- 讲评：交作业后追加 -->
