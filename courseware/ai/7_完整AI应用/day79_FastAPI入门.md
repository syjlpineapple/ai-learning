---
kind: lesson
outline: [2, 2]
uses: ["FastAPI","HTTP 路由","TestClient"]
---

# Day 79：FastAPI 入门

给 Day 78 的助手增加 HTTP 入口，先跑通健康检查。

## 一、概念

路径和方法共同定义一个接口。GET /health 是最小存活检查。可在 `ai_app` 下使用 `uv add 'fastapi[standard]'`，一次安装启动服务和运行 TestClient 所需的依赖。

## 二、演示

```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/health")
def health():
    return {"status": "ok"}

if __name__ == "__main__":
    from fastapi.testclient import TestClient

    with TestClient(app) as client:
        response = client.get("/health")
        print(response.status_code, response.json())
        print(client.post("/health").status_code)
```

```text
200 {'status': 'ok'}
405
```

保存为 `ai_app/src/ai_app/service.py`。在 `ai_app` 运行 `uv run uvicorn ai_app.service:app --host 127.0.0.1`，打开本机的 `http://127.0.0.1:8000/docs` 查看接口。

## 三、今天的作业

新增一个只返回服务版本的 GET /version。比较成功、路径不存在和方法不匹配的状态码。把启动命令和实际结果写进练习 README。

## 四、小测

**浏览器请求不存在的路径，与用错 HTTP 方法分别对应什么？**

<details>
<summary>答案</summary>

通常分别返回 404 和 405。

</details>

[FastAPI 测试指南](https://fastapi.tiangolo.com/tutorial/testing/)

<!-- 讲评：交作业后追加 -->
