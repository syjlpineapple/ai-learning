---
kind: lesson
outline: [2, 2]
time: 65 分钟
uses: [幻觉归因, 证据核验, 生成评估, 引用, Oracle 对照]
---

# 第 81 课：真实生成与幻觉归因

第 71 课验证了引用管线和拒答。今天换成本地语言模型，让它根据文本生成答案，再逐条检查回答是否被提供的证据支持。

今天要区分三个问题：证据送进去了多少，生成用了多少，以及答案标出了什么来源。练完以后，你能根据两份真实输出给出可核对的归因，而不是只写一句“模型幻觉”。

## 一、概念

同一问题送给同一个模型两遍，一遍用检索、重排和预算截断后的资料，另一遍用人工标注的完整证据（oracle）。固定模板和解码参数。对照组会去掉干扰项，也可能改变证据顺序，适合定位故障阶段。想分清是顺序还是干扰造成的，再追加只改变其中一项的对照。

| 看到的情况 | 优先检查 |
|---|---|
| 正确证据不在候选池 | 初检索、分块、权限与查询 |
| 候选齐全，实际上下文缺块 | 重排、K 和预算截断 |
| 实际上下文齐全，回答仍错或遗漏 | 生成对证据的理解与使用，另查是否到输出上限 |
| 答案有依据，引用缺失或指向别处 | 引用格式或主张与证据的对应 |
| 无资料题返回具体事实 | 资料不足时的拒答与生成约束 |

评审时把回答拆成最小可核验主张。给每条主张标记“支持”“矛盾”或“未支持”，另记“必要事实遗漏”和“引用缺失或错误”。

### 先给两块证据写一张标注纸

以客服题为例，问题同时问营业时间与紧急工单响应时限。先从原资料写出两项必要事实。`support-hours` 规定工作日 09:00–17:00 UTC，`support-response` 规定紧急工单 30 分钟内确认，并另有普通工单一个工作日内确认。评审时把“紧急”和“普通”当作两个不同条件。

| 模型说了什么 | 证据怎么写 | 记什么 |
|---|---|---|
| 工作日 09:00–17:00 UTC | 时段块直接支持 | 支持 |
| 紧急工单一个工作日内确认 | 响应块把一个工作日分配给普通工单 | 矛盾，混淆适用条件 |
| 每周最多提交 30 个工单 | 给定块未谈周限额 | 未支持 |
| 回答只写了营业时段 | 题目还要求紧急响应时限 | 必要事实遗漏 |

先按证据判定每条主张，再单独看它所引用的块和来源是否存在、能否支撑同一主张。比如主张文字正确但标了另一块的 ID，事实和引用给不同结果。

## 二、演示

选用 SmolLM2-135M-Instruct 对同一英文开发集做本地实验。通过 `--reranker-dir` 使用第 80 课的模型。省略这个参数会走词法排序，适合追加基线实验。首次下载生成模型后，可离线运行。

```powershell
$env:PYTHONUTF8 = '1'
$env:PYTHONPATH = (Resolve-Path ai_app/src).Path
$generator = '.venv/nlp-course-models/smollm2'
$reranker = '.venv/nlp-course-models/tinybert-reranker'
.\.venv\Scripts\hf.exe download HuggingFaceTB/SmolLM2-135M-Instruct `
  config.json generation_config.json merges.txt model.safetensors special_tokens_map.json `
  tokenizer.json tokenizer_config.json vocab.json `
  --revision 12fd25f77366fa6b3b4b768ec3050bf629380bac --local-dir $generator
.\.venv\Scripts\python.exe -m nlp.course81.course_81 --model-dir $generator `
  --reranker-dir $reranker --top-k 2 --budget 240 --output TEMP/rag-followup/generation.json
```

[实验脚本](../../../nlp/course81/course_81.py)把证据 ID 和原文放进提示词，禁用采样，每次最多生成 64 个新 token。只解码生成部分。日志保存候选、Top-K、实际上下文来源、输入与输出 token 数、原回答和是否到输出上限。实际检索为空时由应用返回资料不足，日志标为 `application_refusal`。资料不足题没有完整证据，日志只保留实际检索组。

本次 CPU 实测的部分人工判读如下。

| 题目 | 实际观察 | 标注 |
|---|---|---|
| `support` | 两组都给出营业时间，都漏掉 30 分钟内响应。两组上下文里都有这条证据 | 必要事实遗漏，引用缺失 |
| `access` | 实际检索组回答 `Yes, a viewer can download a support report.`。oracle 组第一句改答不能，后文加了无来源解释 | 实际检索组与证据矛盾。oracle 纠正核心判断，附加主张仍未支持 |
| `unknown` | 问每周工单上限，回答 `The weekly ticket limit is 30 minutes.` | 未支持，模型把响应时限错用到限额 |
| `retry` | 实际检索组和 oracle 组都达到 64 个新 token，输出都截在句中 | 单列输出截断，保留原始记录 |

小模型和 6 道合成题用于演练归因。评估部署场景时，应使用对应语种、模型与新的一组问题。

### 复跑只取一块，比较同一道客服题

```powershell
.\.venv\Scripts\python.exe -m nlp.course81.course_81 --model-dir $generator --reranker-dir $reranker --top-k 1 --budget 240 --output TEMP/rag-followup/generation-k1.json
```

| 配置 | 实际入模证据 | 原答复的关键信息 | 归因 |
|---|---|---|---|
| K=1 | `support-response` | 给出一个工作日，又把它用于客服时段问题 | 营业证据在 Top-K 丢失，同时生成混淆了响应条件 |
| K=2 | `support-response`、`support-hours` | 给出准确营业时段，漏答紧急响应时间 | 证据足够，输出遗漏 |
| Oracle | `support-hours`、`support-response` | 同样只给营业时段 | 去掉检索干扰后仍未用到响应证据 |

K=1 的输入为 100 tokens，K=2 与 oracle 都是 137 tokens。这里候选不变，改变的是实际入模的块。Oracle 里证据顺序不同，即使它改好了答案，也只能给出下一次只改顺序或干扰项的试验线索。

### 先读原文，再写分数

可把每道题记录成一张卡。

| 字段 | 客服题的一行例子 |
|---|---|
| `case_id / condition` | `support / retrieved(K=2)` |
| 必要事实与入模来源 | 营业时段和紧急响应时限对应的两块资料都已送入 |
| 原答复摘录 | “Monday through Friday, 09:00 to 17:00 UTC” |
| 主张判定 | 时段被 `support-hours` 支持 |
| 遗漏与引用 | 漏掉 30 分钟，时段句也未标出处 |
| 下一次对照 | 固定 K=2、模型不换，只改变答复格式，要求逐项作答 |

算题级“完整且有依据的回答率”时，对可回答题使用同一个分母，例如 5 道可回答题。按主张统计矛盾率时，分母改为实际输出的可核验主张数，必须注明。资料不足题单独报拒答，格式缺失和输出达到上限分别计数。

## 三、今天的作业

1. 对每题在两组结果中各拆出必要事实和实际回答主张。记录 `case_id`、组别、主张、证据 ID、证据摘录、判分与理由。对未回答的必要事实标记遗漏。
2. 改为 K=1 追加一次开发集实验，找一条因实际入模证据变少而失败的题。对一条两组结果都错的题给出下一次只改一个变量的验证方案。
3. 交付带分母的汇总。可回答题按必要事实和引用分别计数，资料不足题单报拒答，达到输出上限的回答单列。
4. 提交一个同伴复核样例。若两人对“矛盾”和“未支持”意见不同，记录使用的原文、争议条件和修订后的判定，保留原始生成文字。

## 四、小测

**某题搜索和上下文都包含全部正确资料，模型却给出与资料相反的答案。先增加 K 合适吗？**

<details>
<summary>答案</summary>

先检查生成如何使用已给证据。对照完整证据组，核对提示词、上下文顺序和实际输出，再决定是否修改生成设置或去除干扰块。

</details>

**回答没有引用，但正文碰巧正确，可以把它记为“事实错误”吗？**

<details>
<summary>答案</summary>

将事实与引用分开记录。有支持证据的主张可以判支持，引用缺失仍是独立缺陷。

</details>

[SmolLM2 模型卡](https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct) · [Transformers 对话模板](https://huggingface.co/docs/transformers/main/en/chat_templating)

<!-- 讲评：交作业后追加 -->
