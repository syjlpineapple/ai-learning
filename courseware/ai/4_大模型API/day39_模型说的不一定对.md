---
kind: lesson
outline: [2, 2]
uses: ["事实校验","业务规则","来源"]
---

# Day 39：模型说的不一定对

合法 JSON 进入业务层后，还要验证里面的值有来源。

## 一、概念

结构校验回答“字段的形状对吗”。业务校验回答“这条记录是否存在，数量或范围是否合理”。对于无法从可靠来源核验的描述，应用可以保留未确认状态。

## 二、演示

```python
catalog = {"pkg-7": {"max_quantity": 2}}

def validate_action(item, quantity):
    if item not in catalog:
        return "unknown_item"
    if not 1 <= quantity <= catalog[item]["max_quantity"]:
        return "quantity_out_of_range"
    return "valid"

print(validate_action("pkg-7", 2))
print(validate_action("pkg-7", 3))
print(validate_action("pkg-8", 1))
```

```text
valid
quantity_out_of_range
unknown_item
```

即使三个请求都有合法字符串和整数，只有第一条满足业务条件。

## 三、今天的作业

给评论证据字段加校验：非空摘录必须原样出现在评论中。准备正确摘录、编造摘录、证据为空三类例子，解释通过摘录校验后，还需要怎样核实标签。

## 四、小测

**只要摘录出现在原文，预测标签就一定正确吗？**

<details>
<summary>答案</summary>

摘录对应原文只证明来源存在。还需要检查这段文字是否支持该标签。

</details>

<!-- 讲评：交作业后追加 -->
