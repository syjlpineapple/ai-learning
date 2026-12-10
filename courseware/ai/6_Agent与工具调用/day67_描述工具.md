---
kind: lesson
outline: [2, 2]
uses: ["JSON Schema","Pydantic","严格校验"]
---

# Day 67：描述工具

把工具参数的描述与验证放在同一个类型定义里。

## 一、概念

用 JSON Schema 描述字段、类型与限制，交给模型作为候选工具说明。应用用 Pydantic 校验实际 arguments。严格模式会拒绝用字符串冒充整数，额外字段也应得到明确处理。

## 二、演示

```python
from pydantic import BaseModel, ConfigDict, Field, ValidationError

class AddArgs(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    a: int = Field(ge=-1000, le=1000, description="第一个整数")
    b: int = Field(ge=-1000, le=1000, description="第二个整数")

schema = AddArgs.model_json_schema()
print(sorted(schema["required"]), schema["additionalProperties"])
for raw in ('{"a":2,"b":7}', '{"a":"2","b":7}', 'broken'):
    try:
        args = AddArgs.model_validate_json(raw)
        print(args.a + args.b)
    except ValidationError as exc:
        print(exc.errors()[0]["type"])
```

```text
['a', 'b'] False
9
int_type
json_invalid
```

供应商可能只支持 JSON Schema 的部分关键字。发送前按支持范围适配，运行时仍保留完整校验。

## 三、今天的作业

把 AddArgs 接进 Day 66。补充超范围、额外字段、JSON 数组、布尔值和缺少参数五项测试。对外只报告错误类别。

## 四、小测

**服务商已经用 Schema 指导模型输出，应用为何还要验证？**

<details>
<summary>答案</summary>

外部响应可能缺失字段、返回非法值或不满足业务限制，应用必须在执行前确认。

</details>

<!-- 讲评：交作业后追加 -->
