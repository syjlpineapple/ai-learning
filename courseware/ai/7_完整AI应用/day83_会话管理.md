---
kind: lesson
outline: [2, 2]
uses: ["会话 ID","所有权","幂等"]
---

# Day 83：会话管理

给每个会话保存所有者并对每次读取做授权检查。

## 一、概念

会话 ID 用来找记录，身份决定访问范围。按 owner 和 session_id 同时查询。对写消息重试保留请求 ID 或轮次唯一键，防止成功写入后再次提交。

## 二、演示

```python
import sqlite3

db = sqlite3.connect(":memory:")
try:
    db.execute("CREATE TABLE session (id TEXT PRIMARY KEY, owner TEXT NOT NULL)")
    with db:
        db.execute("INSERT INTO session VALUES (?, ?)", ("demo-1", "alice"))

    def has_access(owner, session_id):
        row = db.execute(
            "SELECT 1 FROM session WHERE id = ? AND owner = ?", (session_id, owner)
        ).fetchone()
        return row is not None

    print(has_access("alice", "demo-1"))
    print(has_access("bob", "demo-1"))
finally:
    db.close()
```

```text
True
False
```

样例 ID 是固定教学值，真实创建可以使用 uuid4。知道 ID 仍需要所有权匹配。

## 三、今天的作业

增加创建会话与读取历史两个操作。测试两个用户各有独立历史，另一个用户拿到相同 ID 也不能读取。为同一请求重试加去重测试。

## 四、小测

**UUID 很难猜，读取数据还要查 owner 吗？**

<details>
<summary>答案</summary>

仍需检查。会话 ID 可能通过日志、链接或客户端状态传递，ID 只负责定位。

</details>

<!-- 讲评：交作业后追加 -->
