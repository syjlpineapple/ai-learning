---
kind: lesson
outline: [2, 2]
time: 45 分钟
uses: [主体, 白名单, 默认拒绝, 检索前过滤, 引用安全]
---

# Day 63：权限与隐私

“结果页面不显示私有内容”不够安全。今天让权限在候选产生之前生效，并覆盖检索、重排、提示词和引用。

## 一、理论：主体到当前文档 ID

`access_policy.json` 是静态策略：主体映射到允许的相对 source key。`PolicyResolver` 再通过 manifest 解析出当前 document ID，因此文档内容更新后，权限不会因为 ID 变化失效。

## 二、原理：默认拒绝与最小可见集

未知主体和空授权都解析成空集合。`search` 与 `ask` 都把该集合传给稠密路、词法路和 RRF；空集合不调用聊天客户端。最终 prompt 和 Citation 只由已授权的 SearchResult 构建。

```powershell
uv run ai-app search "RRF" --store .rag-demo --principal tester --policy samples/access_policy.json
uv run ai-app ask "私有资料是什么" --store .rag-demo --principal no-access --policy samples/access_policy.json
```

第二条命令只会得到“资料不足”，不会列出不可访问的文件名、标题或分数。

## 三、场景：内容更新后仍受控

策略授予 `retrieval.md`，而不是一串会因内容变化而改变的 document ID。`update` 写入新版本后，下一次主体解析自动使用 manifest 中的新 ID。

## 四、边界

- 这是静态教学策略，不是登录、会话、审计、时间条件或多租户系统。
- JSON 策略文件本身必须由部署环境保护；本项目不提供管理界面。
- 空结果可能是无权、无匹配或资料不足，错误消息不应区分并泄露原因。
- 不能用手工 `--allow-document-id` 绕过项目 `search/ask` 的主体策略。

## 五、总结

权限过滤必须早于两路候选、重排序和提示词构造。source key 加 manifest 让 ACL 与可变 document ID 脱钩。

## 六、小测

**为什么只在生成回答前隐藏引用仍然不安全？**

<details><summary>答案</summary>

私有块已经影响候选、排名和提示词，回答文本或时延都可能泄露信息。正确做法是在所有检索分支打分前排除它。

</details>

## 七、作业与答案

**作业：**增加一个只允许访问 `testing.md` 的主体，验证它搜索“RRF”时不会输出 `retrieval.md`。

<details><summary>参考答案</summary>

在策略中写入 `testing.md`，使用该主体执行 `search`。断言输出没有私有 source，且 `ask` 的引用也只能来自允许文件。

</details>
