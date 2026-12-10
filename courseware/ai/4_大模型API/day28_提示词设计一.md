---
kind: lesson
outline: [2, 2]
uses: ["提示词","消息角色","输出契约"]
---

# Day 28：提示词设计（一）

让 Day 26 的聊天脚本承担一个明确任务：标记外卖评论。

## 一、概念

角色交代背景，任务说明操作，格式约束下游要读的字段，示例明确容易歧义的情况。把用户评论作为单独的数据消息。可以先检查生成的消息，再通报模型结果。

## 二、演示

```python
import json

rules = (
    '你是评论标注员。按服务和送达情况判断分类。'
    '只返回 JSON 对象，label 为 positive、negative 或 unknown。'
    '示例：“很好吃，但迟到一小时”返回 {"label":"negative"}。'
)
messages = [
    {"role": "system", "content": rules},
    {"role": "user", "content": json.dumps({"review": "送得快，包装也好"}, ensure_ascii=False)},
]
print(messages[1])
```

```text
{'role': 'user', 'content': '{"review": "送得快，包装也好"}'}
```

输出显示评论已经按数据字段封装。后续仍需对模型输出做校验。

## 三、今天的作业

写三条评论，分别覆盖正面、负面、信息不足。为每条先写预期标签，再比较旧的模糊提示词与新提示词。记录格式合格率与标签正确率。

## 四、小测

**模型返回了合法 JSON，但把明显迟到的评论标成 positive。算格式问题还是任务问题？**

<details>
<summary>答案</summary>

格式合格，标签判断失败。分别计分可以定位是接口还是判断规则需要修改。

</details>

<!-- 讲评：交作业后追加 -->
