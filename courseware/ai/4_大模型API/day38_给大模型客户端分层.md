---
kind: lesson
outline: [2, 2]
uses: ["依赖注入","适配器","业务边界"]
---

# Day 38：给大模型客户端分层

继承 Day 20 的分层，把请求协议从产品规则中移开。

## 一、概念

配置层读取模型、地址与密钥，客户端负责传输和响应转换，业务层只接收消息到文本的接口。给业务注入替身，就能在没有网络时测试评论规则。

## 二、演示

```python
from collections.abc import Callable

class ReviewService:
    def __init__(self, complete: Callable[[list[dict[str, str]]], str]):
        self.complete = complete

    def review(self, text: str) -> str:
        if not text.strip():
            raise ValueError("评论不能为空")
        return self.complete([{"role": "user", "content": text}])

service = ReviewService(lambda messages: f"已接收 {len(messages)} 条消息")
print(service.review("送达很快"))
```

```text
已接收 1 条消息
```

实际项目还要把 Day 35 的输出校验放进业务层，客户端只返回文本。

## 三、今天的作业

在 `ai_app/src/ai_app/` 拆出配置、客户端和助手三个模块，选择当前已有的入口。分别测试配置缺失、响应解析和空评论，验证业务测试无需环境变量。

## 四、小测

**业务层需要知道 API Key 的环境变量名吗？**

<details>
<summary>答案</summary>

配置层读取变量并传给客户端。业务层只依赖已经构造好的调用接口。

</details>

<!-- 讲评：交作业后追加 -->
