---
kind: lesson
outline: [2, 2]
uses: ["Pydantic","请求体","响应模型"]
---

# Day 80：请求与响应模型

给助手入口加上明确的 JSON 输入和输出。

## 一、概念

请求模型定义客户端可以交什么。响应模型定义客户端能收到什么，并过滤额外内容。对文本输入先裁剪再检查长度，拒绝空白消息。

## 二、演示

```python
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel, ConfigDict, Field

class AskIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    text: str = Field(min_length=1, max_length=200)

class AskOut(BaseModel):
    status: str
    answer: str

app = FastAPI()

@app.post("/ask", response_model=AskOut)
def ask(body: AskIn):
    return {"status": "fixture", "answer": body.text, "debug": "internal"}

with TestClient(app) as client:
    print(client.post("/ask", json={"text": "  你好  "}).json())
    print(client.post("/ask", json={"text": "  "}).status_code)
```

```text
{'status': 'fixture', 'answer': '你好'}
422
```

示例显示未知输出字段被过滤，纯空白输入被拒绝。正式实现把 answer 换成助手服务结果。

## 三、今天的作业

给响应增加可选引用列表和明确状态枚举。测试空白、超限、额外输入字段和合法结果。检查响应里不会出现业务内部调试字段。

## 四、小测

**请求模型让未知输入失败，默认客户端会收到什么状态码？**

<details>
<summary>答案</summary>

FastAPI 的请求体验证错误默认返回 422。

</details>

[FastAPI 响应模型](https://fastapi.tiangolo.com/tutorial/response-model/)

<!-- 讲评：交作业后追加 -->
