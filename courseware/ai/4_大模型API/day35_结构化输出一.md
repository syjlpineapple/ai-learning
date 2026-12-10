---
kind: lesson
outline: [2, 2]
uses: ["JSON","Pydantic","输出校验"]
---

# Day 35：结构化输出（一）

把评论分类接到 Day 24 学过的 Pydantic。

## 一、概念

JSON 可解析只是第一步。类型、允许值和额外字段由业务 Schema 检查。即使供应商支持结构化输出，也在本地验证后再使用。

## 二、演示

```python
from typing import Literal

from pydantic import BaseModel, ConfigDict, ValidationError

class ReviewResult(BaseModel):
    model_config = ConfigDict(extra="forbid")
    label: Literal["positive", "negative", "unknown"]

for raw in ('{"label":"positive"}', '{"label":"great"}', '{"label":"unknown","debug":true}'):
    try:
        print(ReviewResult.model_validate_json(raw).label)
    except ValidationError as exc:
        print(exc.errors()[0]["type"])
```

```text
positive
literal_error
extra_forbidden
```

枚举控制合法标签，extra 控制额外字段。

## 三、今天的作业

把 Day 28 的模型响应接到校验函数，加入 JSON 语法错误、字段缺失、未知标签和额外字段四组测试。把失败类型返回给调用者，省略原始响应。

## 四、小测

**JSON 语法正确的 {"label":"great"} 能落库吗？**

<details>
<summary>答案</summary>

先走业务校验。Literal 校验会拒绝 great。

</details>

<!-- 讲评：交作业后追加 -->
