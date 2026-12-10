---
kind: lesson
outline: [2, 2]
uses: ["权限","人工确认","请求绑定"]
---

# Day 71：工具权限

设计一个能预览导出摘要的本地工具，加一道人工确认。

## 一、概念

工具是否可见由身份和权限决定。审批要绑定主体、操作和完整参数，执行时重验，确认只消费一次。用无副作用的返回状态演示匹配检查。

## 二、演示

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class Proposal:
    owner: str
    action: str
    summary_id: str

def check(request, approved):
    if request.action != "preview_export":
        return "denied"
    if approved is None or request != approved:
        return "needs_approval"
    return "approved"

request = Proposal("learner", "preview_export", "summary-1")
print(check(request, None))
print(check(request, request))
print(check(Proposal("learner", "preview_export", "summary-2"), request))
```

```text
needs_approval
approved
needs_approval
```

真实应用应在同一个事务里消费批准记录，并检查有效期和当前权限。

## 三、今天的作业

为审批过期、换人、换参数和重复提交写用例。把高影响动作换成终端打印，验证这些用例都不会到达执行入口。

## 四、小测

**确认了 summary-1 后，能沿用确认去预览 summary-2 吗？**

<details>
<summary>答案</summary>

不能。摘要 ID 属于已确认的参数，变更后应再次确认。

</details>

<!-- 讲评：交作业后追加 -->
