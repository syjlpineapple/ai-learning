---
kind: lesson
outline: [2, 2]
uses: ["批量推理","吞吐量","量化"]
---

# 第 73 课：推理效率

从前面做的分类和检索模型出发，比较同一组输入的逐条推理与批量推理。

## 一、概念

延迟按一次请求计量，吞吐量按每秒处理的样本数计量。批处理可以摊薄调用开销，也会增加排队或补齐成本。量化通过低精度表示减少参数存储，是否更快取决于硬件、内核和数据转换。

## 二、演示

```python
import numpy as np

features = np.array([[2, 0], [0, 1], [1, 1]], dtype=np.float32)
weights = np.array([[0.5, -0.5], [-0.25, 0.75]], dtype=np.float32)
single = np.stack([row @ weights for row in features])
batched = features @ weights
np.testing.assert_allclose(single, batched)
print(batched.argmax(axis=1).tolist())

scale = np.abs(weights).max() / 127
quantized = np.rint(weights / scale).astype(np.int8)
restored = quantized.astype(np.float32) * scale
error = np.abs(weights - restored).max()
print(weights.nbytes, quantized.nbytes, f"{error:.4f}")
```

```text
[0, 1, 0]
16 4 0.0020
```

前一行验证两个调用方式的分类一致。第二行依次给出原始权重与 int8 权重的字节数、反量化最大误差。字节数只统计矩阵，量化另需保存 scale，例子也没有使用 int8 推理内核。

## 三、今天的作业

在 `nlp/course73/` 选一个已训练分类器，在固定硬件、线程数、批量输入顺序和预热之后，比较 batch 1、8、32。重复计时，报告中位每条耗时、请求 p95、吞吐量和预测一致率。选做真实量化时，在同一开发集补充质量对照。

## 四、小测

**批处理的吞吐量更高，单个用户的等待时间也一定更短吗？**

<details>
<summary>答案</summary>

排队等批次和补齐都会增加等待，应分开报告吞吐量与端到端请求延迟。

</details>

<!-- 讲评：交作业后追加 -->
