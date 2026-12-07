---
kind: lesson
outline: [2, 2]
time: 40 分钟
uses: [位置编码, 正弦, 余弦, positional encoding]
---

# 第 51 课（二）：位置编码

Self-Attention 会比较所有位置的向量，但公式里没有“这是第几个位置”的额外数字。交换输入的两行，输出也只会对应交换。模型看得到 token 向量，却不知道它在句首还是句尾。

位置编码的做法是：给位置 0、1、2……各准备一个位置向量，和 token 的 Embedding 相加：

$$Z=X+PE$$

相加不改变形状。若 `X` 是 `(L,E)`，`PE` 也是 `(L,E)`，结果仍是 `(L,E)`，后面的 Q、K、V 不用改维度。

## 1. 正弦余弦位置编码

原始 Transformer 使用固定公式：

$$PE(pos,2i)=\sin\left(\frac{pos}{10000^{2i/E}}\right)$$

$$PE(pos,2i+1)=\cos\left(\frac{pos}{10000^{2i/E}}\right)$$

偶数维用 sin，奇数维用 cos；不同维度变化快慢不同。

取 `E=4`：

$$PE(0)=[0,1,0,1]$$

$$PE(1)=[\sin(1),\cos(1),\sin(0.01),\cos(0.01)]\approx[0.84147,0.54030,0.01000,0.99995]$$

相同 token 的 Embedding 若是 $e=[1,2,3,4]$：

$$e+PE(0)=[1,3,3,5]$$

$$e+PE(1)\approx[1.84147,2.54030,3.01000,4.99995]$$

同一个 token 放在不同位置，交给注意力的输入已经不同。

## 2. 用代码生成

```python
import numpy as np

def positional_encoding(length, d_model):
    positions = np.arange(length)[:, None]
    even_dimensions = np.arange(0, d_model, 2)
    angles = positions / np.power(10000, even_dimensions / d_model)
    pe = np.zeros((length, d_model))
    pe[:, 0::2] = np.sin(angles)
    pe[:, 1::2] = np.cos(angles)
    return pe

pe = positional_encoding(2, 4)
e = np.array([1.0, 2.0, 3.0, 4.0])
print(np.round(pe, 5))
print(np.round(e + pe[0], 5))
print(np.round(e + pe[1], 5))
```

运行结果：

```text
[[0.      1.      0.      1.     ]
 [0.84147 0.5403  0.01    0.99995]]
[1. 3. 3. 5.]
[1.84147 2.5403  3.01    4.99995]
```

位置编码不是词义，也不是 token ID。它只提供位置线索。实际模型还可能使用可学习位置 Embedding 或相对位置方法，但目标相同：让注意力知道顺序。

## 3. 小测与作业

**1.** 为什么位置向量相加而不是拼接？

**2.** 同一个 token 出现在位置 0、1，为什么输入会不同？

<details><summary>答案</summary>

1. 相加保持 `(L,E)`，后续投影层不必改输入维度；拼接会变成 `(L,2E)`。
2. 它加上的 `PE(0)`、`PE(1)` 不同。

</details>

作业：运行 `positional_encoding(3,4)`，打印三行并说明第 0、1、2 个位置分别加上了什么。
