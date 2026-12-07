---
kind: lesson
outline: [2, 2]
time: 45 分钟
uses: [离线缓存, revision, model card, 可复现性, 模型治理]
---

# 第 56 课（三）：离线缓存、版本与模型卡

能加载模型不等于实验可复现。一次可追溯的加载至少要回答：读取了哪个快照、用了哪些文件、运行环境是什么、模型适用于什么任务和不适用于什么任务。

> 参考：[Hugging Face 模型卡文档](https://huggingface.co/docs/hub/en/model-cards)、[模型发布检查表](https://huggingface.co/docs/hub/model-release-checklist) 与 [固定 revision 的建议](https://huggingface.co/docs/transformers/v5.22.2/model_sharing)。内容为中文改写。

## 一、理论概念：缓存解决可用性，版本解决可追溯性

缓存把已下载的文件保存在本地，适合离线、受限网络和避免重复下载。版本固定则保证“下周再跑”仍读取同一份配置和权重。只写模型名如 `BAAI/bge-small-zh-v1.5` 还不够，因为远端分支可能变化；应记录具体 revision/快照标识或文件校验值。

## 二、原理：可复现实验的最小记录

| 要记录什么 | 本课做法 | 为什么 |
|---|---|---|
| 快照位置/版本 | 本机快照目录及固定 commit 目录名 | 确认读取对象 |
| 加载边界 | `local_files_only=True` | 不会暗中下载或变更版本 |
| 配置事实 | `bert`、512 隐藏维、4 层、8 头 | 核对结构 |
| 输入处理 | tokenizer、`max_length`、padding | 保证输入一致 |
| 任务限制 | BGE 是检索/表示案例 | 防止误称为分类 checkpoint |

模型卡是模型随附的说明文档，应读出训练用途、局限、许可证和推荐用法；它不是营销页，也不能替代本地评测。

## 三、真实场景：离线验收清单

在没有网络的课堂或 CI 环境中，使用：

```python
from transformers import AutoTokenizer, BertModel

snapshot = r"C:\...\snapshots\7999e1d3359715c523056ef9478215996d62a620"
tokenizer = AutoTokenizer.from_pretrained(snapshot, local_files_only=True)
model = BertModel.from_pretrained(snapshot, local_files_only=True)
print(model.config.model_type, model.config.hidden_size)
```

本机实测为 `bert 512`，且加载的模型有 4 个隐藏层、8 个注意力头。路径中的 `7999e1...` 是本机缓存快照标识；它应和运行日志、代码提交或实验记录一起保存。示例中的 `C:\...` 仅示意，不能复制后假设每台机器相同。

## 四、真实场景：交接给同事时要交什么

交接一个“评论检索”实验时，除代码外交付：数据版本/哈希、快照标识、tokenizer 配置、推理参数、向量池化规则、评测集与指标。只交付 `model.safetensors` 会使别人不知道它对应哪个词表、是否可用于商用、是否适合中文检索。

## 五、边界

- `local_files_only=True` 只保证不联网查找，不保证缓存文件本身完整或安全；加载失败应核验文件和依赖版本。
- 模型卡描述的是模型发布方的范围，不是本项目数据上的效果承诺。
- 本机 BGE 的离线快照用于教学验证；不要把用户缓存目录提交进仓库，也不要把绝对路径写成生产配置。

## 六、总结

可复现加载 = 固定版本 + 本地文件边界 + 完整输入配置 + 模型用途说明。模型卡帮助定义适用范围，本地实验才验证具体任务结果。

## 七、小测

**1.** 为什么只记录模型仓库名不足以保证复现？

<details><summary>答案</summary>

仓库的默认分支和文件可能更新。同名模型在不同时间可能对应不同文件；应固定 revision/快照或校验值。

</details>

## 八、课后练习与参考答案

1. 为本机 BGE 写一份不含绝对路径的加载记录模板，至少包含四项。
2. 写出模型卡中你会先检查的两类信息。

<details><summary>参考答案</summary>

1. 可含模型标识与快照 revision、`local_files_only` 设置、transformers 版本、tokenizer/最大长度、配置事实和数据版本。\n2. 训练/推荐用途与限制；许可证、偏差或安全说明。还应阅读示例的池化和查询格式。

</details>
