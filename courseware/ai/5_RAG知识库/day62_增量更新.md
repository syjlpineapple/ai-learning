---
kind: lesson
outline: [2, 2]
time: 45 分钟
uses: [manifest, 内容哈希, 增量更新, 删除, 配置指纹]
---

# Day 62：增量更新

文档改一行，不应重做整个语料库。今天用 `manifest.json` 记录每个源文件的内容摘要和当前文档 ID。

## 一、理论：内容变了，ID 也会变

项目的 `Document.id` 包含 source 和内容 hash。源文件 `testing.md` 内容变更后会得到新的 document ID；旧块必须删除，否则同一资料会以新旧两个版本参与检索。

## 二、原理：manifest 是同步依据

manifest 记录索引配置、`source -> content_hash`、当前 `document_id` 与 `chunk_ids`。`update` 的步骤是：

1. 用相对 source key 读取语料。
2. 内容 hash 未变则 no-op。
3. 新增或变化的文件先写入新块，再删除旧 document ID。
4. 已消失的 source 删除旧块。
5. 重建词法索引，最后原子替换 manifest。

```powershell
uv run ai-app build samples/knowledge_base --store .rag-demo
uv run ai-app update samples/knowledge_base --store .rag-demo
```

第二次 `update` 应显示“写入 0，跳过 N”。

## 三、场景：配置不兼容时拒绝

切块大小、重叠量、嵌入器维度、后端和词法版本都写入配置。若用不同配置对同一 manifest 执行 `update`，命令拒绝执行，避免把不可比较的块混在一个索引里。

## 四、边界

- NumPy 和 Chroma 后端没有跨“写索引、删旧块、写 manifest”的统一事务。
- 中断时可能出现孤儿块或滞后的 manifest；教学项目建议使用新目录重建，而不是声称强一致。
- 内容 hash 相同但 source key 改名，按“删除旧、写新”处理。
- manifest 不是文件权限策略，权限在下一课单独解析。

## 五、总结

增量更新依赖稳定 source key、内容 hash 与配置指纹。no-op、删除和不兼容拒绝都应测试。

## 六、小测

**为什么不能只看 chunk ID 是否存在来判断文件未变？**

<details><summary>答案</summary>

chunk ID 随 document ID 和内容变化，无法告诉我们源文件是否被删除、改名或采用了不同切块配置。manifest 保留了按 source 的完整同步信息。

</details>

## 七、作业与答案

**作业：**修改公开语料的一段文字，运行一次 `update`，再运行第二次并记录两次摘要。

<details><summary>参考答案</summary>

第一次应写入改变的 source 并删除对应旧 document ID；第二次不再写入，显示 no-op。若修改切块参数，命令应拒绝并提示配置不兼容。

</details>
