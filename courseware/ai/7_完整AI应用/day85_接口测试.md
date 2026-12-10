---
kind: lesson
outline: [2, 2]
uses: ["TestClient","依赖覆盖","pytest"]
---

# Day 85：接口测试

用替身验证状态码、响应体和流程约束。

## 一、概念

注入业务依赖测试 HTTP 接口，无需开端口或连接真实模型。覆盖依赖要在测试后恢复，避免不同用例互相影响。

## 二、演示

```python
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

app = FastAPI()

def answer():
    return "默认"

@app.get("/answer")
def route(value: str = Depends(answer)):
    return {"answer": value}

app.dependency_overrides[answer] = lambda: "固定测试输出"
try:
    with TestClient(app) as client:
        response = client.get("/answer")
        assert response.status_code == 200
        assert response.json() == {"answer": "固定测试输出"}
        print("HTTP contract OK")
finally:
    app.dependency_overrides.pop(answer)
```

```text
HTTP contract OK
```

已有应用生命周期时，建议在 with TestClient 范围内运行测试。

## 三、今天的作业

编写参数化接口测试，覆盖正常、无效消息、无身份和无权限。用会抛异常的业务替身测试错误映射，并确认没有发真实请求。

## 四、小测

**为什么测试模块要清理 dependency_overrides？**

<details>
<summary>答案</summary>

对象通常被多项测试共享，覆盖残留会改变后续用例的服务行为。

</details>

[FastAPI 测试依赖覆盖](https://fastapi.tiangolo.com/advanced/testing-dependencies/)

<!-- 讲评：交作业后追加 -->
