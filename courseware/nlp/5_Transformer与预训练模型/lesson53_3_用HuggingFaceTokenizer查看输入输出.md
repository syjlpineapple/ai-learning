---
kind: lesson
outline: [2, 2]
time: 45 分钟
uses: [Hugging Face, AutoTokenizer, BGE, WordPiece, input_ids, attention_mask, padding]
---

# 第 53 课（三）：用 Hugging Face Tokenizer 查看输入输出

前两页分别确定了两件事：自建按字词表只能配自建 Embedding，子词 tokenizer 要按训练期学到的规则编码。这一页直接检查本机 BGE tokenizer 的真实输入输出。

这里**只离线加载本机快照**，不下载模型。实测加载到的是 `BertTokenizer`，`is_fast=True`，词表大小为 21128。它实际使用的是 **WordPiece**，不能把 BGE 的 tokenizer 说成 BPE。

## 1. 离线加载与特殊 token

先确认本机快照路径，再用 `local_files_only=True` 限制只能从本地读取：

```python
from transformers import AutoTokenizer

path = r"C:\Users\hubo\.cache\huggingface\hub\models--BAAI--bge-small-zh-v1.5\snapshots\7999e1d3359715c523056ef9478215996d62a620"
tokenizer = AutoTokenizer.from_pretrained(path, local_files_only=True)

print(type(tokenizer).__name__)
print("is_fast:", tokenizer.is_fast)
print("vocab_size:", tokenizer.vocab_size)
print({token: tokenizer.convert_tokens_to_ids(token)
       for token in ["[PAD]", "[UNK]", "[CLS]", "[SEP]"]})
```

运行结果：

```text
BertTokenizer
is_fast: True
vocab_size: 21128
{'[PAD]': 0, '[UNK]': 100, '[CLS]': 101, '[SEP]': 102}
```

`[PAD]` 仍是补齐位置，但 ID 是 0；`[UNK]` 是 100，不是第 46-2 自建基线里的 1。`[CLS]` 和 `[SEP]` 是 BERT 系列 tokenizer 自动加到单句两端的特殊 token。

## 2. 一条文本怎样变成 token 和 ID

```python
text = "手机续航很差"
encoded = tokenizer(text)

print("tokens:", tokenizer.convert_ids_to_tokens(encoded["input_ids"]))
print("input_ids:", encoded["input_ids"])
print("attention_mask:", encoded["attention_mask"])
print("token_type_ids:", encoded["token_type_ids"])

for text in ["unhappiness", "𠮷野家"]:
    ids = tokenizer(text)["input_ids"]
    print(text, "->", tokenizer.convert_ids_to_tokens(ids))
```

运行结果：

```text
tokens: ['[CLS]', '手', '机', '续', '航', '很', '差', '[SEP]']
input_ids: [101, 2797, 3322, 5330, 5661, 2523, 2345, 102]
attention_mask: [1, 1, 1, 1, 1, 1, 1, 1]
token_type_ids: [0, 0, 0, 0, 0, 0, 0, 0]
unhappiness -> ['[CLS]', 'u', '##n', '##ha', '##pp', '##ine', '##ss', '[SEP]']
𠮷野家 -> ['[CLS]', '[UNK]', '野', '家', '[SEP]']
```

WordPiece 中 `##` 表示一个 token 接在前一个片段后面，不应把 `##n` 当作独立单词。罕见字“𠮷”没有被词表覆盖，所以成为 `[UNK]`；其余“野”“家”仍然可以保留。

`attention_mask` 的 1 表示真实 token。单句任务的 `token_type_ids` 全为 0；它主要用于成对句子时区分两段。

## 3. 一批文本的截断、补齐与 mask

`padding=True` 让同一批样本补到本批最长；`truncation=True,max_length=6` 让过长序列保留总共 6 个位置，包含 `[CLS]` 与 `[SEP]`。`return_tensors="pt"` 直接得到 PyTorch tensor。

```python
batch = tokenizer(
    ["手机续航很差", "好吃"],
    padding=True,
    truncation=True,
    max_length=6,
    return_tensors="pt",
)

for name, value in batch.items():
    print(name, value.tolist())
```

运行结果：

```text
input_ids [[101, 2797, 3322, 5330, 5661, 102], [101, 1962, 1391, 102, 0, 0]]
token_type_ids [[0, 0, 0, 0, 0, 0], [0, 0, 0, 0, 0, 0]]
attention_mask [[1, 1, 1, 1, 1, 1], [1, 1, 1, 1, 0, 0]]
```

第一句原本有 8 个位置（含两端特殊 token），限制到 6 后保留 `[CLS] 手 机 续 航 [SEP]`。第二句只有 4 个真实位置，补了两个 ID 0；对应 `attention_mask` 的末尾是两个 0。模型应根据 mask 忽略这些补齐位置。

## 4. 交给模型前的检查清单

| 检查项 | 这次 BGE 实测结果 |
|---|---|
| tokenizer 来源 | 本机 BGE 快照，`local_files_only=True` |
| 算法与类型 | WordPiece，`BertTokenizer` |
| 特殊 token | `[PAD]=0`、`[UNK]=100`、`[CLS]=101`、`[SEP]=102` |
| 模型输入 | `input_ids`、`attention_mask`、`token_type_ids` |
| ID 来源 | 必须由这一个 tokenizer 生成，不能混入自建词表 ID |

这样得到的 `input_ids` 才能安全交给 BGE 对应的 Embedding 和后续 Transformer。Tokenizer、词表、Embedding 表是一套不可拆开的契约。

## 5. 小测与作业

**1.** 为什么 BGE 的 `[UNK]` 是 100，不能替换成自建词表中的 1？

**2.** 批量结果中第二条 `attention_mask` 的后两个 0 表示什么？

**3.** `unhappiness` 中的 `##ine` 是一个完整英文词吗？

<details><summary>答案</summary>

1. ID 由 BGE 自己的 WordPiece 词表与 Embedding 表共同约定。改成自建 ID 会让模型查错行。
2. 它们对应为补齐加入的两个 `[PAD]` 位置，模型应忽略。
3. 不是。`##` 表示该子词连接在前面片段之后；它是一个 WordPiece 片段。

</details>

作业：在同一台机器运行本页代码，把输入改为一条中文短句和一条含英文、数字或罕见字的句子。分别记录 token、`input_ids` 和 `[UNK]` 出现的位置；再把 `max_length` 改成 4，解释被截掉的是哪些位置。
