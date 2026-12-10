---
kind: lesson
outline: [2, 2]
uses: ["契约测试","提示词版本","回归集"]
---

# Day 43：用测试守住提示词

给 Day 44 的助手项目准备一组稳定回归测试。

## 一、概念

离线测试验证消息角色、调用次数与解析规则。真实模型评估固定样例及标签，分别统计格式和业务质量。避免用整句自由回答完全一致作为唯一断言。

## 二、演示

```python
import json

def score(raw, expected):
    try:
        value = json.loads(raw)
    except json.JSONDecodeError:
        return False, False
    valid = (
        isinstance(value, dict)
        and set(value) == {"label"}
        and value["label"] in ("positive", "negative", "unknown")
    )
    return valid, valid and value["label"] == expected

print(score('{"label":"positive"}', "negative"))
print(score('{"label":"negative"}', "negative"))
print(score("不是 JSON", "unknown"))
```

```text
(True, False)
(True, True)
(False, False)
```

返回值依次表示格式合格、标签正确。真模型评估还要记录模型版本与提示词版本。

## 三、今天的作业

建立至少 6 条固定回归样例，覆盖信息不足、冲突、坏格式和传输失败。用 mock 跑离线契约测试。更换提示词时，记录前后两个分数和具体退化样例。

## 四、小测

**为什么要求格式分数与标签分数分开？**

<details>
<summary>答案</summary>

合法格式可能包含错误判断。两类指标指导不同的修复动作。

</details>

<!-- 讲评：交作业后追加 -->
