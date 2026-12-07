---
kind: lesson
outline: [2, 2]
time: 45 分钟
uses: [BERT, 上下文化表示, Transformer Encoder, BertModel, last_hidden_state, BGE]
---

# 第 54 课（一）：BERT 是什么与上下文化表示

第 53 课已经确认：预训练模型必须使用与它配套的 tokenizer，才能得到正确的 `input_ids`。这一页继续往后看：这些 ID 经过 BERT 型 Encoder 后，为什么会变成**随上下文变化的表示**。

## 一、理论概念：同一个 token，表示会随句子改变

**BERT（Bidirectional Encoder Representations from Transformers）**是一种先在大量无标注文本上学习语言规律、再迁移到下游任务的 Encoder 型模型。它的重点不是给每个词存一份永远不变的向量，而是让每个位置的向量同时参考句中其他有效 token。

例如“苹果”出现在下面两句时，token 本身可以相同，但它所处的语境不同：

| 句子 | “苹果”附近的线索 | 期望得到的表示倾向 |
|---|---|---|
| 这个苹果很甜 | 很甜、食物 | 水果语义 |
| 苹果手机续航不错 | 手机、续航 | 品牌与设备语义 |

Word2Vec 一类静态词向量会为同一个词表项查同一行向量；BERT 的最后一层会为“苹果”在两句话中产出不同的向量。这种“随上下文而变”的结果叫**上下文化表示**。它不是模型先判断出一个可读标签，而是供后续分类、检索、问答等任务继续使用的一组数。

## 二、原理：Encoder 为每个位置输出一条向量

BERT 型模型的单句输入通常形如：

```text
[CLS] token_1 token_2 ... token_n [SEP]
```

- `[CLS]` 位于开头，常被用作整句任务的汇总位置；
- 每个普通 token 都会经过多层 Encoder；
- 与只看左侧历史的因果语言模型不同，BERT 的 Encoder 在预训练和普通编码时可利用左右两侧的有效 token；
- `attention_mask` 仍负责标记补齐位置，补齐 token 不能成为有意义的上下文。

不重新展开第 50 课的 Q、K、V 计算，只看输出接口：若批量输入形状是 `(batch, seq_len)`，隐藏维度为 `hidden_size`，则每个位置都会有一条长度为 `hidden_size` 的表示：

```text
input_ids                    (batch, seq_len)
last_hidden_state            (batch, seq_len, hidden_size)
```

`last_hidden_state[:, 0, :]` 是 `[CLS]` 位置的最后一层表示。`pooler_output` 则是该位置再经过 BERT pooler 的输出；它的含义取决于模型结构和训练方式，不能自动当作所有任务的最佳句向量。

## 三、实际场景：离线查看本机 BGE 的 BERT 型输出

下面代码只读取本机已有的 BGE 快照，不会联网下载。它使用 `BertModel`，并在推理前调用 `eval()`、在 `torch.no_grad()` 中关闭梯度记录。

```python
import torch
from transformers import AutoTokenizer, BertModel

path = r"C:\Users\hubo\.cache\huggingface\hub\models--BAAI--bge-small-zh-v1.5\snapshots\7999e1d3359715c523056ef9478215996d62a620"

tokenizer = AutoTokenizer.from_pretrained(path, local_files_only=True)
model = BertModel.from_pretrained(path, local_files_only=True)
model.eval()

batch = tokenizer(
    ["手机续航很差", "这家店服务很好，会再来"],
    padding=True,
    return_tensors="pt",
)

with torch.no_grad():
    outputs = model(
        input_ids=batch["input_ids"],
        attention_mask=batch["attention_mask"],
    )

print(type(model).__name__)
print("hidden_size:", model.config.hidden_size)
print("num_hidden_layers:", model.config.num_hidden_layers)
print("num_attention_heads:", model.config.num_attention_heads)
print("input_ids:", tuple(batch["input_ids"].shape))
print("attention_mask:", tuple(batch["attention_mask"].shape))
print("last_hidden_state:", tuple(outputs.last_hidden_state.shape))
print("pooler_output:", tuple(outputs.pooler_output.shape))
```

本机实测输出：

```text
BertModel
hidden_size: 512
num_hidden_layers: 4
num_attention_heads: 8
input_ids: (2, 13)
attention_mask: (2, 13)
last_hidden_state: (2, 13, 512)
pooler_output: (2, 512)
```

两条样本都补齐到 13 个位置，所以 `input_ids` 与 `attention_mask` 是 `(2, 13)`。每个位置都变成 512 维向量，因此 `last_hidden_state` 是 `(2, 13, 512)`；每条样本的 pooler 输出则是 `(2, 512)`。

## 四、边界：这次实测证明了什么，没有证明什么

- 这次加载的是 BGE 的本地 **BERT 型 Encoder**，实测结构是 4 层、512 隐藏维、8 个注意力头；它不是原始 BERT-Base 的 12 层、768 隐藏维配置。
- 输出形状证明了 tokenizer、`BertModel` 和 mask 可以配套运行，也展示了“每个位置一条上下文化向量”的接口；它**不**证明某一维向量可以被人直接解释成“正面”或“负面”。
- BGE 常用于文本表示或检索。本页把它作为离线观察 Encoder 输出的实例，**不等同于原始 BERT 情感分类器**，更不表示已经完成情感分类微调。
- 不要把本页的 `pooler_output` 直接拿去和任意模型的句向量方案混用。具体应取哪个输出，取决于该模型的发布说明和下游训练方式。

## 五、总结

1. 静态词向量由词表项决定；BERT 的 token 表示还受同句其他 token 影响。
2. `last_hidden_state` 保留每个位置的表示，形状包含序列长度；`pooler_output` 只保留每条样本一条向量。
3. 输入 ID、`attention_mask`、tokenizer 和模型权重必须来自同一套模型文件。

## 六、小测

**1.** “苹果”在两句不同语境中的最后一层表示一定完全相同吗？

**2.** 本机 BGE 例子中，为什么 `last_hidden_state` 的第二维是 13？

**3.** 能否仅凭 `pooler_output` 的形状 `(2, 512)` 断言两条评论的情感类别？

<details><summary>答案</summary>

1. 不一定。BERT 会让该位置结合所在句子的上下文，因此语境不同通常会得到不同表示。
2. 这批输入按本批最长样本补齐，两个样本都变成了 13 个位置，包含特殊 token 和可能的补齐位置。
3. 不能。形状只说明每条样本得到了一条 512 维输出，没有分类头、标签和微调训练就没有情感类别结论。

</details>

## 七、作业

1. 运行本页代码，把两条输入各改成一句含“苹果”的中文句子：一句表示水果，另一句表示品牌或设备。
2. 保持 `local_files_only=True`、`model.eval()` 与 `torch.no_grad()` 不变，记录四个输出形状和模型的 `hidden_size`。
3. 用两三句话解释：为什么本次实验是“观察 BERT 型表示”，而不是“验证情感分类器准确率”？

## 参考资料

- [Google Research：BERT 原始仓库与说明](https://github.com/google-research/bert)
- [Hugging Face：BERT 模型与 `BertModel` 输出接口](https://huggingface.co/docs/transformers/model_doc/bert)

以上外部理论内容已为遵守许可限制而改写。
