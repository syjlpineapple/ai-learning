---
kind: lesson
outline: [2, 2]
time: 45 分钟
uses: [自回归生成, logits, 贪心解码, temperature, top-k]
---

# 第 55 课（二）：逐 token 生成机制

生成模型不会一次“写完整段答案”。它在已有前缀后计算一次词表分数，选出一个 token，追加到前缀，再重复。因为本机没有 GPT 权重，本页只验证**固定小词表 logits 的数学与代码**，不伪造 GPT 文本输出。

> 理论依据：[Hugging Face 生成策略文档](https://huggingface.co/docs/transformers/v5.9.0/generation_strategies) 与 [OpenAI 的 GPT-2 说明](https://openai.com/index/better-language-models)。以下解释和示例均为改写；固定 logits 是教学数据，不代表真实 GPT 推理。

## 一、理论概念：logits 不是概率

给定前缀 $x_{<t}$，语言模型输出词表中每个候选 token 的未归一化分数 $z$，即 logits。softmax 把它变成概率：

$$P(i\mid x_{<t})=\frac{e^{z_i}}{\sum_j e^{z_j}}$$

选出的 token 会成为下一步前缀的一部分。直到出现结束 token、达到最大长度或触发业务停止条件，循环才结束。

## 二、原理：三种常见选择规则

- **贪心（greedy）**：每步取最大 logits。可复现、速度快，但可能过早走入重复或局部最优。
- **temperature**：先算 $\operatorname{softmax}(z/T)$。$T<1$ 会使分布更尖锐；$T>1$ 会更平坦。$T$ 必须大于 0。
- **top-k**：只保留分数最高的 $k$ 个候选，在它们内部重新归一化；之后可采样，也可仍取最大值。

## 三、可运行验证：固定 logits，不调用 GPT

```python
import numpy as np

vocab = np.array(["我", "爱", "吃", "面", "。"])
logits = np.array([2.0, 1.0, 0.0, -1.0, -2.0])
softmax = lambda x: np.exp(x - x.max()) / np.exp(x - x.max()).sum()

print("greedy:", vocab[logits.argmax()])
print("T=1:", np.round(softmax(logits), 4).tolist())
print("T=0.5:", np.round(softmax(logits / 0.5), 4).tolist())
indices = np.argsort(logits)[-3:]
print("top_k=3:", list(zip(vocab[indices], np.round(softmax(logits[indices]), 4))))
```

真实运行输出：

```text
greedy: 我
T=1: [0.6364, 0.2341, 0.0861, 0.0317, 0.0117]
T=0.5: [0.8647, 0.117, 0.0158, 0.0021, 0.0003]
top_k=3: [('吃', 0.09), ('爱', 0.2447), ('我', 0.6652)]
```

低温没有改变最大项“我”，却把它的概率从 0.6364 提高到 0.8647。top-k 的输出按原索引展示；先过滤掉“面”“。”后，保留下来的三项概率会重新相加为 1。

## 四、真实场景：客服回复的生成控制

客服草稿可用较低 temperature 获得更稳定的措辞，再设 `max_new_tokens`、结束标记和敏感词/事实校验。创意文案可以允许较高温度或采样，但仍要记录生成配置，便于复现问题。

## 五、边界

1. 温度和 top-k 只改变**解码选择**，不能补齐模型没有学到的事实。
2. 贪心选择并不等于“最真实”，随机采样也不等于“更有创造力”。应以任务评测和人工抽检决定参数。
3. 这个小例子的 `vocab`、`logits` 是手工固定值，不能据此声称任何 GPT 模型输出过“我”。

## 六、总结

生成循环的最小单位是“前缀 → logits → 解码一个 token → 新前缀”。理解 logits、softmax 和停止条件，才能正确解释 temperature、top-k 和生成结果的差异。

## 七、小测

**1.** `temperature=0.5` 相比 `temperature=1` 通常会怎样？

- A. 让概率分布更尖锐
- B. 自动增加词表大小
- C. 让模型看到未来 token

<details><summary>答案</summary>

A。它缩小除以温度后的相对差异方向，使较大 logits 在 softmax 后占更大概率；词表和因果掩码不变。

</details>

## 八、课后练习与参考答案

1. 将例子改为 `top_k=2`，写出保留的 token 和重新归一化后概率的含义。
2. 为“最长生成 80 个 token”的客服草稿写出两个停止条件。

<details><summary>参考答案</summary>

1. 保留“我”“爱”；在这两个 token 内重新归一化，二者概率和为 1。\n2. 生成到结束 token 时停止；达到 80 个新增 token 时停止。生产中还可加入审核拒绝或重复检测停止。

</details>
