---
kind: lesson
outline: [2, 2]
time: 45 分钟
uses: [AutoTokenizer, BertModel, attention_mask, last_hidden_state, local_files_only]
---

# 第 56 课（二）：离线从文本到 Encoder 输出

本页只走一条可验证链路：中文文本 → BGE tokenizer → `BertModel` → 每个 token 的上下文化向量。所有加载都限制在本机 BGE 快照内。

> 参考：[Hugging Face BERT 模型文档](https://huggingface.co/docs/transformers/v5.3.0/zh/model_doc/bert) 与 [模型输出文档](https://huggingface.co/docs/transformers/main_classes/output)。以下内容为改写。

## 一、理论概念：Encoder 输出的是序列，不是类别

`last_hidden_state` 的形状是 `(batch_size, sequence_length, hidden_size)`。本机 BGE 的 `hidden_size=512`，所以每个有效 token 都得到一个 512 维向量。它不是“正面概率”，也不是句向量的唯一标准取法；下游任务必须说明如何池化、是否归一化、再接什么任务头。

## 二、原理：mask 让补齐位置不参与注意力

Tokenizer 为一批不同长度的文本补齐到同一长度。`input_ids` 中的 `[PAD]` 让张量可堆叠；`attention_mask` 的 1 表示真实 token、0 表示补齐。把 mask 传给模型，才能避免补齐位置参与有效注意力计算。

## 三、真实验证：两条文本到 3D 输出

```python
import torch
from transformers import AutoTokenizer, BertModel

path = r"C:\Users\hubo\.cache\huggingface\hub\models--BAAI--bge-small-zh-v1.5\snapshots\7999e1d3359715c523056ef9478215996d62a620"
tokenizer = AutoTokenizer.from_pretrained(path, local_files_only=True)
model = BertModel.from_pretrained(path, local_files_only=True).eval()

batch = tokenizer(["外卖很好吃", "配送太慢"], padding=True, return_tensors="pt")
with torch.inference_mode():
    hidden = model(**batch).last_hidden_state
print({name: value.tolist() for name, value in batch.items()})
print("shape", tuple(hidden.shape))
print("cls_first8", torch.round(hidden[:, 0, :8] * 10000).div(10000).tolist())
```

本机真实输出（小数已按代码保留四位）：

```text
input_ids: [[101, 1912, 1297, 2523, 1962, 1391, 102], [101, 6981, 6843, 1922, 2714, 102, 0]]
attention_mask: [[1, 1, 1, 1, 1, 1, 1], [1, 1, 1, 1, 1, 1, 0]]
shape (2, 7, 512)
cls_first8: [[-0.0519, -0.3826, 0.252, -0.0016, 0.1879, 0.0899, 0.3169, 0.4404], [0.0397, 0.1316, -0.1332, -0.0865, 0.0137, -0.3788, 0.0271, 0.4959]
```

第二条补了一个 ID 0，因此 mask 最后一位为 0。两条的序列长度都对齐到 7，输出第三维始终是 512。

## 四、真实场景：向量检索的特征提取阶段

将大量商品说明或投诉文本批量编码，存下与文本 ID 对应的向量；接到查询后用同一模型编码查询，再计算相似度。这只是检索流水线的一步，仍要处理分块、索引、版本一致性和相关性评测。

## 五、边界

1. 本页没有调用分类头，也没有用标签训练，因此不能据 `hidden` 判断“好评/差评”。
2. `[CLS]` 只是本页展示的一个位置。BGE 的实际句向量池化方式应以该快照的模块配置和模型卡为准。
3. 若传入手工错误的 `attention_mask`，输出仍有数值，却不再是可信实验。

## 六、总结

离线 Encoder 前向传播的可复现要点是：固定快照、`local_files_only=True`、同一 tokenizer、正确的 mask，并记录输入和输出形状。

## 七、小测

**1.** `(2, 7, 512)` 中的 7 表示什么？

<details><summary>答案</summary>

当前批次补齐后的序列长度，含特殊 token 和可能的 `[PAD]`；它不是词表大小。

</details>

## 八、课后练习与参考答案

1. 把两条文本换成长短差异更大的句子，打印 mask 与 `hidden.shape`。
2. 说明为什么批量补齐后仍要传 `attention_mask`。

<details><summary>参考答案</summary>

1. 预期 batch 维度仍为 2，序列维度变成本批最长编码长度；短句末尾会有 mask 0。\n2. `[PAD]` 只用于张量对齐，不是原始文本；mask 告诉注意力层哪些位置必须忽略。

</details>
