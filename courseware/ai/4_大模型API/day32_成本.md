---
kind: lesson
outline: [2, 2]
uses: ["token 计费","Decimal","使用量"]
---

# Day 32：成本

有了输入和输出计数，就能估算一次请求花费。

## 一、概念

分别用输入、输出 token 数乘各自的单价。示例使用每百万 token 计价，金额用 Decimal。若供应商另有缓存、批处理或额外计费项，按实际返回字段与价格表拆分，usage 缺失就记为未知。

## 二、演示

```python
from decimal import Decimal

def estimate(input_tokens, output_tokens, input_price, output_price):
    million = Decimal("1000000")
    return (input_tokens * input_price + output_tokens * output_price) / million

cost = estimate(800, 200, Decimal("2.00"), Decimal("8.00"))
print(f"{cost:.6f} 元")
```

```text
0.003200 元
```

这里每百万 token 的两个单价是假设值，仅验证计算。

## 三、今天的作业

用供应商文档中的当前价格和自己的 usage 记录一张小表。区分单次价格与 100 次使用的估算价格。用短历史重跑对照，记录花费与回答遗漏是否同时改变。

## 四、小测

**输入 800、输出 200，可以直接把总计 1000 乘输出单价吗？**

<details>
<summary>答案</summary>

输入和输出价格可能不同。分别乘各自单价后再相加。

</details>

<!-- 讲评：交作业后追加 -->
