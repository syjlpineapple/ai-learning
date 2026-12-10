---
kind: lesson
outline: [2, 2]
uses: ["FastAPI","推理服务","预处理一致性"]
---

# 第 74 课：用 FastAPI 部署模型

把传统文本分类器包装成 HTTP 接口。

## 一、概念

预测时用训练阶段的同一预处理 Pipeline。在应用启动时加载一次模型，路由只负责校验输入和返回预测。本例用四条固定的合成评论演示接口流程。只加载来源可信的训练产物。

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

四条样例用于验证 HTTP 和 Pipeline 的连接。真实服务从已保存的可信权重或 Pipeline 加载，并用单独的报告验证模型质量。可将代码保存为 `nlp/course74/course_74.py`，在仓库根目录用 `uv run --with 'fastapi[standard]' python nlp/course74/course_74.py` 运行。

## 三、今天的作业

把演示替换成第 36 或 60 课的可信模型产物，保留其预处理和标签表。为非法输入、正常预测、加载失败写测试。比较同一条评论本地模型和 HTTP 入口的输出。

## 四、小测

**为什么不能在接口用一份新词表、直接把向量发给旧模型？**

<details>
<summary>答案</summary>

训练时的特征维度和顺序绑定了模型权重。重新建词表会让同一列含义改变。

</details>

[FastAPI 生命周期](https://fastapi.tiangolo.com/advanced/events/)

<!-- 讲评：交作业后追加 -->
