---
kind: lesson
outline: [2, 2]
time: 45 分钟
uses: [固定窗口, chunk size, overlap, 字符偏移, Chunk]
---

# Day 49：切块（一）

今天先用最容易验证的固定字符窗口切块。它不理解语义，但规则稳定，适合成为长文本的兜底方案。

## 一、理论：为什么不能把整篇资料当一块

后续处理长文时，需要把正文拆成较小单元。块太大，携带的无关内容更多；块太小，句子和上下文容易被截断。`chunk_size` 是每块上限，`overlap` 是相邻窗口重叠的字符数。

## 二、原理：窗口如何前进

`chunk_size=4`、`overlap=1` 时，步长是 `4 - 1 = 3`：

```text
abcdefghij
[0:4] abcd
[3:7] defg
[6:10] ghij
```

每个 `Chunk` 记录 `start_offset` 和 `end_offset`，因此 `document.content[start:end]` 必须恰好等于块正文。重叠避免边界处的短语完全断开，但重叠不能大于等于块大小，否则窗口不会前进。

## 三、场景

一段没有明显段落、长度超过上限的日志说明或 Markdown 长段，可以固定窗口切分。CLI 可用：

```powershell
uv run ai-app samples/offline_rag_notes.txt --mode fixed --chunk-size 80 --overlap 10
```

## 四、边界

- 固定窗口可能从句子、词语甚至 Unicode 字符之间切开，不保证语义完整。
- 参数非法时会报错：`chunk_size` 必须大于 0，`0 <= overlap < chunk_size`。
- 当前偏移是 Python 字符索引，不是字节偏移，也不是原文件未经清洗的行列号。

## 五、总结

固定切块的优势是确定、容易测试且能处理任何长段落。它是兜底策略，不是对 Markdown 结构的理解。

## 六、小测

**1. `chunk_size=100`、`overlap=100` 为什么不合法？**

- A. 块会太短
- B. 步长为 0，窗口无法前进
- C. UTF-8 不能使用 100

<details>
<summary>答案</summary>

B。步长是 `chunk_size - overlap`，为 0 会导致无法正常推进。

</details>

## 七、作业与答案

**作业：**对 `abcdefghij` 用大小 4、重叠 1 切块，写出块内容和偏移，并写断言验证每块可从原文切片得到。

<details>
<summary>参考答案</summary>

结果是 `abcd(0:4)`、`defg(3:7)`、`ghij(6:10)`。对每个块断言 `content[start_offset:end_offset] == chunk.content`，能同时验证偏移和正文。

</details>
