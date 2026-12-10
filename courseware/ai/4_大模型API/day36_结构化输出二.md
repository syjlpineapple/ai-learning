---
kind: lesson
outline: [2, 2]
uses: ["重试上限","Pydantic","错误语义"]
---

# Day 36：结构化输出（二）

让助手在 JSON 格式不合格时有一次修复机会。

## 一、概念

只为输出校验失败发起修复。将错误转成简短字段说明，维持原任务约束。达到预算时返回明确失败，期间不提交消息或业务结果。

## 二、演示

```python
from typing import Literal

from pydantic import BaseModel, ValidationError

class Review(BaseModel):
    label: Literal["positive", "negative", "unknown"]

def ask_valid(complete):
    for prompt in ("判断评论标签并返回 JSON。", "再试一次，label 只能是 positive、negative、unknown。"):
        try:
            return Review.model_validate_json(complete(prompt))
        except ValidationError:
            continue
    raise ValueError("两次输出均未通过校验")

responses = iter(['{"label":"good"}', '{"label":"positive"}'])
print(ask_valid(lambda _: next(responses)).label)
```

```text
positive
```

替身先交一个非法值，再交一个合法值。

## 三、今天的作业

为首次通过、修复通过、两次失败、传输失败编写测试，并检查实际调用次数。把内容校验失败与 HTTP 错误交给不同处理路径。

## 四、小测

**允许修复一次时，最多调用模型几次？**

<details>
<summary>答案</summary>

首次请求加一次修复，共两次。

</details>

<!-- 讲评：交作业后追加 -->
