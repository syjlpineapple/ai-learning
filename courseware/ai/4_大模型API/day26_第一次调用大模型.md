---
kind: lesson
outline: [2, 2]
uses: ["HTTP POST","环境变量","messages"]
---

# Day 26：第一次调用大模型

Day 25 搭好了项目骨架。今天在 `ai_app` 里发出一条对话请求，从响应中取出文本。

## 一、概念

Chat Completions 是一次 HTTP POST。请求体用 `model` 选模型，用 `messages` 传消息。`system` 定义这次任务的规则，`user` 放本轮问题。密钥随 Authorization 请求头发送。把脚本放在 `ai_app/src/ai_app/chat_first.py`，在 `ai_app/` 下用 `uv run python -m ai_app.chat_first` 运行。若尚无 httpx，可在该目录执行 `uv add httpx`。这里直接使用 HTTP 客户端，沿用前面所学的请求体、状态码和异常处理。

## 二、演示

```python
import json
import os

import httpx


def ask(client, base_url, key, model, question):
    response = client.post(
        base_url.rstrip("/") + "/chat/completions",
        headers={"Authorization": f"Bearer {key}"},
        json={
            "model": model,
            "messages": [
                {"role": "system", "content": "你是 Python 助教，用一句话回答。"},
                {"role": "user", "content": question},
            ],
        },
    )
    response.raise_for_status()
    choice = response.json()["choices"][0]
    content = choice["message"].get("content")
    if not isinstance(content, str) or not content.strip():
        raise ValueError("响应没有可用文本")
    return content


def fixture(request):
    body = json.loads(request.content)
    print(request.method, request.url.path)
    print([message["role"] for message in body["messages"]])
    return httpx.Response(200, json={
        "choices": [{"message": {"content": "列表有顺序，元素可以增删。"}}]
    })


if __name__ == "__main__":
    if os.environ.get("RUN_LIVE") == "1":
        from ai_app.config import load_settings

        settings = load_settings()
        with httpx.Client(timeout=settings.timeout) as client:
            print(ask(
                client,
                settings.base_url,
                settings.deepseek_api_key.get_secret_value(),
                settings.model,
                "Python 的列表是什么？",
            ))
    else:
        transport = httpx.MockTransport(fixture)
        with httpx.Client(transport=transport, timeout=15) as client:
            print(ask(client, "https://demo.invalid", "demo", "fixture", "列表是什么？"))
```

```text
POST /chat/completions
['system', 'user']
列表有顺序，元素可以增删。
```

默认输出来自本地模拟响应。联网加练沿用 [Day 25 的 load_settings](../3_工程补充/day25_给AI应用搭项目骨架.md)。在 Git 已忽略的 `ai_app/.env` 里填写 `DEEPSEEK_API_KEY` 和控制台支持的 `DEEPSEEK_MODEL`。在当前 PowerShell 设置 `$env:RUN_LIVE='1'` 并运行脚本，结束后执行 `Remove-Item Env:RUN_LIVE` 回到离线演示。

## 三、今天的作业

先运行离线示例并确认请求路径与消息顺序。再给模拟传输写一个 HTTP 401 分支，观察 `raise_for_status()` 的结果。有可用密钥时用公开问题运行一次，记录模型名、状态码和回答，省略请求头与密钥。

## 四、小测

**为什么把模型说明放在 system 消息，而把具体问题放在 user 消息？**

<details>
<summary>答案</summary>

两条消息承担不同职责。更换问题时可以保留系统说明，应用也可以检查实际发送的消息角色。

</details>

[DeepSeek Chat Completions API](https://api-docs.deepseek.com/api/create-chat-completion/)

<!-- 讲评：交作业后追加 -->
