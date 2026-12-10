---
kind: lesson
outline: [2, 2]
uses: ["StreamingResponse","SSE","终止事件"]
---

# Day 81：流式接口

把 Day 33–34 的流接到 HTTP 响应。

## 一、概念

SSE 每条事件使用空行分隔。流开始发送后，服务端通常已经发出 HTTP 状态码。中途错误可用流内 error 事件表达，客户端只有收到完成事件才把回答标为成功。

## 二、演示

```python
import json

from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from fastapi.testclient import TestClient

app = FastAPI()

def frames():
    for text in ("你好", "！"):
        yield "event: delta\ndata: " + json.dumps({"text": text}, ensure_ascii=False) + "\n\n"
    yield "event: done\ndata: {}\n\n"

@app.get("/ask/stream")
def chat_stream():
    return StreamingResponse(frames(), media_type="text/event-stream")

with TestClient(app) as client:
    with client.stream("GET", "/ask/stream") as response:
        print(response.headers["content-type"].split(";")[0])
        print([line for line in response.iter_lines() if line.startswith("event:")])
```

```text
text/event-stream
['event: delta', 'event: delta', 'event: done']
```

TestClient 验证事件格式和顺序。首包耗时与客户端断开行为要在运行的服务上验证。

## 三、今天的作业

让流追加 delta、done 和 error 三种事件；对中途失败的用例只发 error。用客户端重组文本并验证失败不会存入历史，最后测一次本机首段延迟。

## 四、小测

**HTTP 200 能证明整个流完整吗？**

<details>
<summary>答案</summary>

200 只对应响应开始。应用应继续检查流内完成事件。

</details>

[FastAPI 流式响应](https://fastapi.tiangolo.com/advanced/custom-response/#streamingresponse)

<!-- 讲评：交作业后追加 -->
