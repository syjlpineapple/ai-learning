---
kind: lesson
outline: [2, 2]
uses: ["项目验收","多轮对话","Pydantic"]
---

# Day 44：阶段项目：AI 助手（一）

把 Day 26–43 的能力组合成一个外卖评论分析助手。

## 一、概念

交互层读取命令行输入，服务层维护会话并校验结果，客户端提供离线替身和可选真实请求。每轮成功后保存消息，格式失败最多修复一次。显示结构化结果，用最小接口隔离底层供应商。

## 二、演示

```python
from typing import Literal

from pydantic import BaseModel, ValidationError

class Result(BaseModel):
    label: Literal["positive", "negative", "unknown"]

def assistant_turn(history, message, complete):
    candidate = [*history, ("user", message)]
    raw = complete(candidate)
    try:
        result = Result.model_validate_json(raw)
    except ValidationError:
        result = Result.model_validate_json(complete([
            *candidate, ("user", "请按约定返回含 label 的 JSON。")
        ]))
    history.extend([("user", message), ("assistant", result.model_dump_json())])
    return result

history = []
print(assistant_turn(history, "送得快", lambda _: '{"label":"positive"}').label)
print(assistant_turn(history, "如果迟到呢？", lambda _: '{"label":"negative"}').label)
print([role for role, _ in history])
```

```text
positive
negative
['user', 'assistant', 'user', 'assistant']
```

示例使用角色和内容组成的二元组。接入 Day 26 客户端时，把二元组转换成 role/content 字典。

## 三、今天的作业

交付一个可从命令行运行的助手。支持新建会话、连续两轮和打印结构化结果。写测试覆盖坏格式修复、失败时历史保持原样、两个会话互不影响。

## 四、小测

**第二次结构化校验仍失败，应该返回什么？**

<details>
<summary>答案</summary>

交互层显示明确失败；服务层抛出校验错误，历史留在调用前的状态。

</details>

<!-- 讲评：交作业后追加 -->
