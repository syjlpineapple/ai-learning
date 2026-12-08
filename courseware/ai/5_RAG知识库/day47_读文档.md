---
kind: lesson
outline: [2, 2]
time: 45 分钟
uses: [UTF-8, UTF-8 BOM, pathlib, DocumentReadError, 文档格式]
---

# Day 47：读文档

今天给离线底座规定入口：只读 UTF-8 或 UTF-8 BOM 的 TXT、Markdown。范围越小，错误信息越清楚，测试也越可信。

## 一、理论：文件内容不是天然可靠

同样叫“文本文件”，编码可能是 UTF-8、GBK 或其他格式；扩展名也不能保证内容可读。读文件属于外部输入边界，应明确支持什么、拒绝什么，而不是把解码异常留给后续逻辑。

## 二、原理：编码和格式先校验

`utf-8-sig` 可同时读取普通 UTF-8 和开头带 BOM 的 UTF-8。读取器先检查扩展名，再显式用该编码读取：

```python
raw = path.read_text(encoding="utf-8-sig")
```

`.txt`、`.md`、`.markdown` 会读成 `Document`；PDF 给出“先导出为 UTF-8 文本”的错误；未知扩展名和未知编码也给出下一步动作。这样没有隐式依赖 Windows 默认 GBK。

## 三、场景

执行下面命令可检查课程样本：

```powershell
uv run ai-app samples/offline_rag_notes.md --mode markdown
```

输出会包含文档标题、来源、文档 ID、内容摘要和切块数量。它是在本地检查文本，不会联网，也不会调用模型。

## 四、边界

- PDF 即使文件存在也会被拒绝，本阶段没有 PDF 依赖和解析器。
- GBK 等非 UTF-8 编码会被拒绝，先转换编码再重试。
- 文件可读不等于内容事实正确，也不等于已经建了检索索引。

## 五、总结

显式的类型和编码边界让调用方知道如何修复输入。读取成功的产物是 `Document`，不是模型答案。

## 六、小测

**1. 为什么使用 `utf-8-sig` 而不是依赖系统默认编码？**

- A. 它能把任意编码自动转换为 UTF-8
- B. 它兼容 UTF-8 与 UTF-8 BOM，且结果不随操作系统默认编码变化
- C. 它能解析 PDF

<details>
<summary>答案</summary>

B。它不支持任意编码，更不会解析 PDF。

</details>

## 七、作业与答案

**作业：**新建一个 UTF-8 Markdown 文件，写一个一级标题和一段中文，用 CLI 读取。再把副本保存成非 UTF-8 编码，记录错误信息。

<details>
<summary>参考答案</summary>

UTF-8 文件应输出标题和至少一个块。非 UTF-8 副本应返回“文档编码不是 UTF-8”，处理方式是转换为 UTF-8 或 UTF-8 BOM 后重试；不要悄悄把它当成成功读取。

</details>
