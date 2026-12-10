---
kind: lesson
outline: [2, 2]
time: 60 分钟
uses: [FastAPI, lifespan, 推理契约, TestClient, 预处理一致性]
---

# 第 74 课：用 FastAPI 部署模型

把传统文本分类器包装成 HTTP 接口。

沿用第 73 课实测过的外卖评论 Pipeline。学完后，你能用测试确认模型在启动时加载、坏输入被拦下，以及同一条评论的本地预测和 API 返回相符。[推理效率课](lesson73_推理效率.md)

## 一、概念

预测时用训练阶段的同一预处理 Pipeline。在应用启动时加载一次模型，路由只负责校验输入和返回预测。本例用四条固定的合成评论演示接口流程。只加载来源可信的训练产物。

### 一条评论怎样走到类别？

输入 `"  配送太慢  "` 经过 `Review` 去掉首尾空白并检查长度。Pipeline 按训练时的分词器、词表与 IDF 转换。若概率是 `[0.8, 0.2]`，最大值出现在第 0 列，真正的类别 ID 还要用 `model.classes_[0]` 取出，最后用标签表显示成“差评”。

| 层 | 输入 | 职责 |
|---|---|---|
| HTTP | JSON 对象 | 验证字段、长度和类型 |
| Pipeline | 字符串列表 | 用训练时的分词、向量化和分类器 |
| 响应 | 类别 ID、概率、模型版本 | 为客户端提供稳定字段 |

## 二、演示

```python
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel, ConfigDict, Field
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

@asynccontextmanager
async def lifespan(app):
    model = make_pipeline(TfidfVectorizer(analyzer="char"), LogisticRegression())
    model.fit(["服务好", "味道好", "服务差", "味道差"], ["好评", "好评", "差评", "差评"])
    app.state.classifier = model
    yield

class Review(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    text: str = Field(min_length=1, max_length=200)

app = FastAPI(lifespan=lifespan)

@app.post("/predict")
def predict(review: Review):
    return {"label": str(app.state.classifier.predict([review.text])[0])}

with TestClient(app) as client:
    print(client.post("/predict", json={"text": "服务差"}).json())
    print(client.post("/predict", json={"text": ""}).status_code)
```

```text
{'label': '差评'}
422
```

四条样例用于验证最短的 HTTP 路径。实际课堂入口从第 36 课的训练产物加载，`lifespan` 检查类别表并记录文件版本，每次请求只做预测。[服务代码](../../../nlp/course74/review_api.py)

### 用真实分类 Pipeline 启动和请求

```powershell
uv run --with 'fastapi[standard]' uvicorn nlp.course74.review_api:app --host 127.0.0.1 --port 8000
```

另开一个 PowerShell 终端请求健康检查和预测。

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
$body = @{text = '等了两个小时，饭都凉了'} | ConvertTo-Json -Compress
Invoke-RestMethod http://127.0.0.1:8000/predict -Method Post -ContentType 'application/json; charset=utf-8' -Body ([Text.Encoding]::UTF8.GetBytes($body))
```

### 用 TestClient 与本地预测逐项对照

下面的代码可以在带 FastAPI 依赖的 Python 环境运行。`with TestClient(...)` 会进入和退出启动上下文。

```python
import joblib
from fastapi.testclient import TestClient
from nlp.course73.benchmark import MODEL_PATH
from nlp.course74.review_api import app

text = "等了两个小时，饭都凉了"
local = joblib.load(MODEL_PATH)
with TestClient(app) as client:
    response = client.post("/predict", json={"text": f"  {text}  "})
    assert response.status_code == 200
    item = response.json()
    assert item["label_id"] == int(local.predict([text])[0])
    assert abs(item["confidence"] - float(local.predict_proba([text])[0].max())) < 1e-9
    print(item["label"], f"{item['confidence']:.4f}")
    print(client.post("/predict", json={"text": " "}).status_code)
```

```text
差评 0.9968
422
```

| 进一步验证 | 本机实测 |
|---|---|
| 健康检查 | 200，模型版本 `c9648b870392` |
| “送得很快，包装也好” | 好评，概率 0.8662，与本地 Pipeline 一致 |
| 201 字、传错字段或类型 | 422 |
| 模型文件缺失 | 启动阶段出现 `FileNotFoundError` |

### 三个常见踩坑

1. 在请求里重新 `fit` 会改词表、特征列和 IDF，旧权重失去原本的输入含义。推理时加载整个可信产物。
2. 拿概率列下标直接当类别 ID，容易在换模型或多分类时对错标签。通过 `classes_` 映射再验证。
3. 把空白输入传给模型，Pipeline 有可能仍返回一个概率，因为分类器有截距。应用应在请求验证层决定如何处理空输入。

## 三、今天的作业

1. 跑两条不同方向的评论，提交状态码、类别、概率和版本。对每条都核对本地预测。
2. 在 `nlp/course74/` 写输入非法、启动失败和正常接口测试。正常用例应断言响应结构，并包含一条空白裁剪的对照。
3. 选做第 60 课模型部署时，登记 tokenizer、截断、mask、权重和标签表版本。用同一条评论核对本地和 HTTP 入口是否返回同样的类别。

## 四、小测

**为什么不能在接口用一份新词表、直接把向量发给旧模型？**

<details>
<summary>答案</summary>

训练时的特征维度和顺序绑定了模型权重。重新建词表会让同一列含义改变。

</details>

**打开 TestClient 后提示 `app.state` 没有模型，先查哪里？**

<details>
<summary>答案</summary>

先检查有没有用 `with TestClient(app)` 触发启动，再看模型路径和类标日志。这个测试需要覆盖应用真正的加载过程。

</details>

[FastAPI 生命周期](https://fastapi.tiangolo.com/advanced/events/)

<!-- 讲评：交作业后追加 -->
