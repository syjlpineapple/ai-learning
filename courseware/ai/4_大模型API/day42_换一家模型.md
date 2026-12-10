---
kind: lesson
outline: [2, 2]
uses: ["适配层","能力探测","模型配置"]
---

# Day 42：换一家模型

切换供应商时让业务层继续读同一种返回类型。

## 一、概念

配置显式选择服务商与模型。每个适配器把厂商协议转成业务契约，并声明自己支持的能力。某个端点兼容 Chat Completions 时，额外参数、流式事件和统计字段仍可能不同。

## 二、演示

```python
def provider_a(payload):
    return payload["choices"][0]["message"]["content"]

def provider_b(payload):
    return payload["text"]

fixtures = [
    (provider_a, {"choices": [{"message": {"content": "你好"}}]}),
    (provider_b, {"text": "你好"}),
]
print([normalize(payload) for normalize, payload in fixtures])
```

```text
['你好', '你好']
```

第二种响应是模拟格式，用来证明业务层可以共享一个文本接口。

## 三、今天的作业

给两组 fixture 各写正常、缺字段与空值测试。替换客户端配置运行同一评论任务，比较必需字段、流式支持与错误类别。先完成离线对照，再选做真实对接。

## 四、小测

**换供应商时可以原样传所有可选生成参数吗？**

<details>
<summary>答案</summary>

先按目标模型的协议和能力列表映射参数，未知能力应显式返回错误。

</details>

<!-- 讲评：交作业后追加 -->
