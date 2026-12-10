---
kind: lesson
outline: [2, 2]
uses: ["信任边界","最小权限","回归测试"]
---

# Day 40：提示词注入

把 Day 39 的校验推广到包含外部资料的任务。

## 一、概念

系统规则、用户输入、检索资料和工具输出的来源不同。模型可以阅读资料，应用仍独立决定允许什么操作。演示通过无副作用的本地模拟输出检查操作白名单。

## 二、演示

```python
def decide(proposal, allowed_actions):
    if proposal["action"] not in allowed_actions:
        return "blocked"
    return "accepted"

policy = {"summarize"}
print(decide({"action": "summarize"}, policy))
print(decide({"action": "publish"}, policy))
```

```text
accepted
blocked
```

测试直接构造两种模型提案，能稳定检查程序决策，无需依赖模型是否会遵循资料里的文字。

## 三、今天的作业

给评论助手加入一个包含命令式语言的虚构资料样本。固定模型替身输出越界提案，断言应用拒绝，并检查普通摘要仍可用。说明哪一行决定权限。

## 四、小测

**把资料加进 system 角色，是否能替代独立的操作权限检查？**

<details>
<summary>答案</summary>

不能。资料来源和应用授权需要由程序检查。

</details>

<!-- 讲评：交作业后追加 -->
