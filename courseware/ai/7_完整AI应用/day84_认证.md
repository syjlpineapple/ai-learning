---
kind: lesson
outline: [2, 2]
uses: ["API Key","认证","授权"]
---

# Day 84：认证

让服务先确定调用方，再调用 Day 83 的所有权逻辑。

## 一、概念

认证解析请求凭据得到身份，授权判断该身份能访问的资源。示例带本地测试密钥、恒定时间的比对，以及一致的未认证响应。真实部署需要通过安全渠道配置密钥和 HTTPS。

## 二、演示

```python
from secrets import compare_digest

from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import APIKeyHeader
from fastapi.testclient import TestClient

app = FastAPI()
header = APIKeyHeader(name="X-API-Key", auto_error=False)
demo_key = b"local-fixture"

def authenticate(key: str | None = Depends(header)):
    if key is None or not compare_digest(key.encode("utf-8"), demo_key):
        raise HTTPException(status_code=401, detail="invalid credentials")
    return "learner"

@app.get("/me")
def me(principal: str = Depends(authenticate)):
    return {"principal": principal}

with TestClient(app) as client:
    print(client.get("/me").status_code)
    print(client.get("/me", headers={"X-API-Key": "local-fixture"}).json())
```

```text
401
{'principal': 'learner'}
```

固定密钥仅用于测试夹具。把真实服务的凭据从配置注入，并避免打印请求头。

## 三、今天的作业

把认证依赖接到读取会话和检索接口。测试无密钥、错误密钥、正确密钥访问自己的会话，以及正确密钥访问别人的会话。

## 四、小测

**认证已经通过，能跳过会话所有权检查吗？**

<details>
<summary>答案</summary>

认证只给出身份。资源访问权限还要按会话、文档或操作分别确认。

</details>

[FastAPI Security Reference](https://fastapi.tiangolo.com/reference/security/#fastapi.security.APIKeyHeader)

<!-- 讲评：交作业后追加 -->
