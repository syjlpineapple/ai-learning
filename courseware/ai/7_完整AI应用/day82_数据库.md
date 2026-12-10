---
kind: lesson
outline: [2, 2]
uses: ["SQLite","参数化查询","事务"]
---

# Day 82：数据库

把成功的 user/assistant 两条消息保存到 SQLite。

## 一、概念

消息一轮两条应原子写入。用参数化查询保持语句和数据各自独立，读历史时显式指定排序。课堂用内存数据库保证每次重跑都有相同结果。

## 二、演示

```python
import sqlite3

db = sqlite3.connect(":memory:")
try:
    db.execute("CREATE TABLE message (id INTEGER PRIMARY KEY, session_id TEXT, role TEXT, text TEXT)")
    with db:
        db.executemany(
            "INSERT INTO message(session_id, role, text) VALUES (?, ?, ?)",
            [("chat-1", "user", "你好"), ("chat-1", "assistant", "请问需要什么帮助？")],
        )
    rows = db.execute(
        "SELECT role, text FROM message WHERE session_id = ? ORDER BY id", ("chat-1",)
    ).fetchall()
    print([role for role, _ in rows])
finally:
    db.close()
```

```text
['user', 'assistant']
```

`with db` 管事务，连接由 finally 关闭。

## 三、今天的作业

改用临时文件数据库，重新连接后验证历史仍在。加一条限制让一轮的第二次写入失败，确认事务回滚后两条都未保存。

## 四、小测

**为什么不把评论文字拼进 SQL 字符串？**

<details>
<summary>答案</summary>

参数绑定会把引号、换行等按数据处理，数据库按固定语句执行。

</details>

<!-- 讲评：交作业后追加 -->
