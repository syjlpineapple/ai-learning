---
kind: lesson
outline: [2, 2]
uses: ["Streamlit","会话状态","界面测试"]
---

# Day 86：界面

用一个聊天界面展示 AI 助手的消息与错误状态。

## 一、概念

Streamlit 交互会让脚本重新运行。用 session_state 保留当前浏览器会话的展示历史，持久历史仍使用 Day 83 的服务。先以离线响应验证用户输入只追加一次。练习环境可以安装 `streamlit`。

## 二、演示

```python
from streamlit.testing.v1 import AppTest

def ui():
    import streamlit as st

    if "messages" not in st.session_state:
        st.session_state.messages = []
    if text := st.chat_input("输入消息"):
        st.session_state.messages.extend([("user", text), ("assistant", "离线演示")])
    for role, content in st.session_state.messages:
        with st.chat_message(role):
            st.text(content)

test = AppTest.from_function(ui).run()
test.chat_input[0].set_value("你好").run()
print([node.text[0].value for node in test.chat_message])
```

```text
['你好', '离线演示']
```

要手工运行，把 ui 函数放到 `ui.py` 并调用 `ui()`，再执行 `uv run streamlit run ui.py`。接真实应用时通过服务端配置提供 API 地址和凭据。

## 三、今天的作业

把离线回复替换成 Day 80 的响应。在界面显示状态与引用，测试请求失败仍能重新输入。多开一个浏览器会话，检查两段历史的隔离。

## 四、小测

**在脚本顶层每次都把 messages 设为空，重新运行会怎样？**

<details>
<summary>答案</summary>

交互触发重跑后历史消失。只在对应会话首次初始化时设置空列表。

</details>

[Streamlit Session State](https://docs.streamlit.io/develop/api-reference/caching-and-state/st.session_state)

<!-- 讲评：交作业后追加 -->
