---
kind: lesson
outline: [2, 2]
time: 45 分钟
uses: [config.json, tokenizer, model weights, 本地加载, 模型契约]
---

# 第 56 课（一）：配置、Tokenizer 与权重的契约

第 53 课已经看过 BGE tokenizer 的 ID。本课进一步说明：`config.json`、tokenizer 文件和模型权重是一套契约，不能分别“看起来能加载”就随意拼接。

> 参考：[Hugging Face BERT 文档](https://huggingface.co/docs/transformers/v5.3.0/zh/model_doc/bert) 与 [模型共享的版本固定建议](https://huggingface.co/docs/transformers/v5.22.2/model_sharing)。内容为中文改写。

## 一、理论概念：三个文件组回答三个问题

| 文件组 | 解决的问题 | 本机 BGE 快照中的例子 |
|---|---|---|
| 配置 | 层数、隐藏维度、注意力头怎样搭模型 | `config.json` |
| tokenizer | 文本怎样变成 ID，特殊 token 是谁 | `vocab.txt`、`tokenizer.json`、映射文件 |
| 权重 | 每层参数的具体数值是什么 | `model.safetensors` |

加载时库先按配置创建网络结构，再把权重放进对应形状的参数，最后由 tokenizer 给出可被 Embedding 查表的 ID。任一部分错配，轻则报形状或 ID 错误，重则“能跑但语义全错”。

## 二、原理：契约中的不变量

1. `input_ids` 必须来自与权重配套的 tokenizer，且 ID 在词表范围内。
2. `config.vocab_size` 应与词表大小兼容，`hidden_size` 与每层权重形状一致。
3. 特殊 token 的含义也在契约内：本机 BGE 的 `[PAD]=0`、`[CLS]=101`、`[SEP]=102`，不能套用自建词表的约定。

## 三、真实验证：只读取本机快照

```python
from transformers import AutoTokenizer, BertModel

path = r"C:\Users\hubo\.cache\huggingface\hub\models--BAAI--bge-small-zh-v1.5\snapshots\7999e1d3359715c523056ef9478215996d62a620"
tokenizer = AutoTokenizer.from_pretrained(path, local_files_only=True)
model = BertModel.from_pretrained(path, local_files_only=True)

print(type(tokenizer).__name__, tokenizer.vocab_size)
print(model.config.model_type, model.config.hidden_size)
print(model.config.num_hidden_layers, model.config.num_attention_heads)
```

本机真实输出：

```text
BertTokenizer 21128
bert 512
4 8
```

`local_files_only=True` 是本页的运行边界：只允许读取已经存在的本地文件，不会下载或悄悄换用远端版本。

## 四、真实场景：为什么“换个 tokenizer 试试”会出错

若把自建按字词表的 ID 送给 BGE，`101` 不再必然代表 `[CLS]`，普通汉字的 ID 也会指向 BGE Embedding 的错误行。模型不会知道调用者的意图，只会按收到的整数查表。正确做法是：每个 checkpoint 连同对应 tokenizer、配置和固定版本一起保存与加载。

## 五、边界

- 当前模型类型是 `BertModel`，表示它输出 Encoder 表示；这**不等于**它是情感分类 checkpoint。
- 即使配置相同，两份权重也可能不同；“4 层、512 维”不是模型身份。
- 本机绝对路径只适用于此机器。移植时应改为受控的环境变量或部署配置，并先验证快照哈希。

## 六、总结

Tokenizer 负责文本到 ID，配置定义结构，权重提供参数。三者共同组成模型契约；加载成功只是第一步，还要确认任务头和评测数据匹配。

## 七、小测

**1.** 把自建词表的 `input_ids` 直接交给 BGE，最核心的问题是：

- A. Python 不能读取 list
- B. ID 与 BGE Embedding 行的语义不再对应
- C. BGE 自动转换成 GPT

<details><summary>答案</summary>

B。整数 ID 的含义由 tokenizer 与模型共同约定，混用会查到错误的 Embedding 行。

</details>

## 八、课后练习与参考答案

1. 打印本机 tokenizer 的 `pad_token_id`、`cls_token_id`、`sep_token_id`。
2. 说明“BertModel 能加载”为什么不能证明“能做情感分类”。

<details><summary>参考答案</summary>

1. 本机结果应为 0、101、102；若不同，应记录所用快照而不是硬编码本答案。\n2. `BertModel` 给出 Encoder 隐状态，没有训练好的正负分类头；还需要任务数据、分类器或微调与验证。

</details>
