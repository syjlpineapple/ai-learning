---
kind: lesson
outline: [2, 2]
time: 45 分钟
uses: [uv, pyproject.toml, 依赖分组, uv.lock, src 布局, SecretStr]
---

# Day 25：给 AI 应用搭一个家

到今天为止，你的代码都住在 `python/DayNN/` 里：一天一个文件夹，写完就不再回头。

从明天起不一样了。后面 65 天，我们要做的是**同一个** AI 应用：Day 26 让它第一次调用大模型，Day 35 让它返回 JSON，Day 46 给它加知识库，Day 79 给它做成网页服务……每天都在昨天的代码上加东西，最后它是一个能部署、能写进简历的项目。

所以今天先给它搭一个家：仓库根目录下新建 `ai_app/`，它有自己的依赖、自己的虚拟环境、自己的测试，和 `python/` 互不干扰。

## 一、为什么不继续用根目录那个环境

你现在根目录的 `.venv` 里装着 jieba、scikit-learn、numpy，那是 NLP 课的；pytest、requests、python-dotenv，是练习用的。如果 AI 应用也装进去，过两个月你就说不清：**这个项目到底依赖哪几个包？换一台电脑，装哪些才能跑起来？**

Day 21 你已经吃过一次这个亏：练习代码放在 sell-gen 项目里，上一层的 `conftest.py` 一行 `import fastapi`，就让你的测试全部跑不起来。

记住：**一个项目，一个环境，一份依赖清单。**

## 二、认识 uv

以前装包用 `pip install`。今天换一个工具：**uv**。它做的事和 pip 一样，但多了三样 pip 没有的东西：

| 你想做的事 | pip | uv |
|---|---|---|
| 新建项目 | 手写 `pyproject.toml` | `uv init` 生成 |
| 装一个包，顺便记进清单 | `pip install` 只装不记 | `uv add` 装完自动写进 `pyproject.toml` |
| 记下每个包的**确切版本** | 没有 | 自动生成 `uv.lock` |
| 虚拟环境 | 自己 `python -m venv` 再激活 | 自动建，`uv run` 自动用 |

你的电脑上已经装了 uv（0.11.3），可以直接用。

第三行最重要，单独说一下。`pyproject.toml` 里写的是「我要 pydantic」，`uv.lock` 里写的是「装的是 pydantic **2.14.4**，它依赖的 pydantic-core 是 2.50.5……」，连间接依赖一起，一个不落。半年后在另一台电脑上运行 `uv sync`，装出来的版本和今天一模一样。这就是「锁版本」。

## 三、动手搭骨架

### 第一步：新建项目

在仓库根目录运行：

```powershell
uv init --package ai_app
```

`--package` 的意思是：这是一个可以被 import 的包，不只是一个脚本。它会生成：

```text
ai_app/
├── .python-version
├── pyproject.toml
├── README.md
└── src/
    └── ai_app/
        └── __init__.py
```

仓库根目录已经有 `.git` 了，uv 会发现这一点，不会在 `ai_app/` 里再建一个。

> 注意：打开生成的 `pyproject.toml`，`authors` 那一项会自动填上你 git 配置里的名字和**邮箱**。本仓库是公开的，不想公开邮箱就把 `authors` 那三行删掉。

### 第二步：加依赖

```powershell
cd ai_app
uv add openai pydantic python-dotenv
uv add --dev pytest ruff
```

第一行是**运行时依赖**：程序跑起来就需要的。openai 是调用大模型的库（DeepSeek 用的是和它兼容的接口，明天就用上），pydantic 和 python-dotenv 你都学过。

第二行加了 `--dev`，是**开发依赖**：只有写代码、跑测试时才需要，部署上线时不用装。

看看 `pyproject.toml` 变成了什么样：

```toml
dependencies = [
    "openai",
    "pydantic",
    "python-dotenv",
]

[dependency-groups]
dev = [
    "pytest>=9.2.0",
    "ruff>=0.17.6",
]
```

两组依赖分开记着。同时目录里多了 `uv.lock` 和 `.venv/`，用 `uv tree --depth 1` 看看装了什么：

```text
ai-app v0.1.0
├── openai v3.63.0
├── pydantic v2.14.4
├── python-dotenv v1.2.4
├── pytest v9.2.0 (group: dev)
└── ruff v0.17.6 (group: dev)
```

### 第三步：放进第一个模块，读配置

明天调用大模型要用密钥，今天先把读配置这件事做好。新建 `src/ai_app/config.py`：

```python
"""读配置：.env 文件 + 系统环境变量，用 pydantic 检查。"""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import dotenv_values
from pydantic import BaseModel, Field, SecretStr

PROJECT_ROOT = Path(__file__).resolve().parents[2]   # src/ai_app/config.py 往上两层


class Settings(BaseModel):
    deepseek_api_key: SecretStr = Field(min_length=1)    # 空的也不行
    base_url: str = "https://api.deepseek.com"
    model: str = "deepseek-flash"
    timeout: float = Field(default=30, gt=0)


def load_settings(env_file: Path = PROJECT_ROOT / ".env") -> Settings:
    values = {**dotenv_values(env_file), **os.environ}     # 系统环境变量优先
    return Settings(
        deepseek_api_key=values.get("DEEPSEEK_API_KEY") or "",
        base_url=values.get("DEEPSEEK_BASE_URL") or "https://api.deepseek.com",
        model=values.get("DEEPSEEK_MODEL") or "deepseek-flash",
        timeout=values.get("DEEPSEEK_TIMEOUT") or 30,
    )
```

这几十行里，几乎每一行都是你以前学过的：

- `Path(__file__).resolve().parents[2]`：Day 18，按文件位置找 `.env`，不受从哪里启动影响
- `dotenv_values` 加上 `**os.environ` 放在后面：Day 19 和加练第 11 题，系统环境变量优先，而且不往进程里写东西
- `BaseModel`、`Field(gt=0)`：Day 23-24

只有一个新东西：**`SecretStr`**。它装着密钥，但打印时只显示星号。加练第 10 题你见过，密钥最容易从 `print` 和日志里漏出去。用了 `SecretStr`，想漏也漏不出去；真要用的时候写 `settings.deepseek_api_key.get_secret_value()`，一眼就能看出「这里在取密钥」。

新建空项目时把下面的配置检查放进 `src/ai_app/__main__.py`。如果在已有知识库 CLI 的本仓库里做作业，把同一段代码放进 `src/ai_app/check_config.py`，并在下面的运行命令中用 `python -m ai_app.check_config` 调用。

```python
"""python -m ai_app：先确认配置读得到。"""

from ai_app.config import load_settings


def main() -> None:
    settings = load_settings()
    print(settings)


if __name__ == "__main__":
    main()
```

最后把 `pyproject.toml` 里 `[project.scripts]` 那一行改成指向它：

```toml
[project.scripts]
ai-app = "ai_app.__main__:main"
```

这样 `uv run ai-app` 就会调用 `main()`。

### 第四步：运行

还没有 `.env` 的时候：

```powershell
uv run ai-app
```

```text
deepseek_api_key
  Value should have at least 1 item after validation, not 0 [type=too_short, input_value='', input_type=str]
```

很好，没有密钥就**一启动就报错**，不会等到明天调用大模型时才莫名其妙地失败。

在 `ai_app/` 里新建 `.env`，先随便写一个假的：

```text
DEEPSEEK_API_KEY=sk-demo-123456
```

再运行：

```text
deepseek_api_key=SecretStr('**********') base_url='https://api.deepseek.com' model='deepseek-flash' timeout=30.0
```

密钥读到了，打印出来是一串星号。

`.env` 不会被提交：仓库的 `.gitignore` 里已经有 `.env` 这一行。同样，`ai_app/.venv/` 也已经被 `.venv/` 那一行忽略了。要提交的是 `pyproject.toml` 和 `uv.lock`。

> 注意：你的终端如果激活了根目录的 `.venv`（提示符前面有 `(.venv)`），uv 每次都会提醒一句 `VIRTUAL_ENV=... does not match the project environment path .venv and will be ignored`。意思是「你激活的那个环境我不用，我用 ai_app 自己的」。这正是我们要的，可以忽略；不想看到它，就先运行 `deactivate`。

## 四、今天的作业

1. 按上面四步，在仓库根目录建好 `ai_app/`，`uv run ai-app` 能打印出带星号的配置
2. 新建 `ai_app/tests/test_config.py`，至少测三件事：
   - 从 `.env` 文件读到密钥，而且 `repr(settings)` 里**看不到**密钥原文
   - 系统环境变量和 `.env` 里都有时，系统环境变量赢（用 Day 22 学的 `monkeypatch.setenv`）
   - `DEEPSEEK_TIMEOUT` 是 `0`、`-1`、`abc` 时都报 `ValidationError`（用 Day 23 学的参数化）
3. 运行 `uv run pytest` 和 `uv run ruff check .`，都通过

提示：测试里别读真的 `.env`，用 `tmp_path` 现写一个，传给 `load_settings(env_file)`。

把 `uv run pytest -v` 的输出和测试文件发给我。

## 五、小测

**1.** `uv add --dev pytest` 和 `uv add pytest` 有什么区别？

- A. 没区别
- B. 加了 `--dev` 的只在开发时需要，部署时可以不装
- C. 加了 `--dev` 的会装最新的测试版

**2.** 下面哪个文件**应该**提交到 git？

- A. `.env`
- B. `.venv/`
- C. `uv.lock`

**3.** `print(settings)` 时，`SecretStr` 类型的字段显示成什么？

- A. 密钥原文
- B. 一串星号
- C. 报错，不能打印

<details>
<summary>答案</summary>

1. B。依赖分两组记着：`dependencies` 是运行时要的，`dependency-groups.dev` 是开发时要的。
2. C。`uv.lock` 记着每个包的确切版本，别人拿到它才能装出一模一样的环境。`.env` 有密钥，`.venv/` 是装出来的东西，随时能用 `uv sync` 重建，都不提交。
3. B。显示 `SecretStr('**********')`。要拿原文得明确写 `get_secret_value()`。

</details>
