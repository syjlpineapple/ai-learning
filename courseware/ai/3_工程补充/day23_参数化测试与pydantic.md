---
kind: lesson
outline: [2, 2]
time: 45 分钟
uses: [pytest.mark.parametrize, pydantic BaseModel, Field 约束, ValidationError, pytest.raises]
record:
  - text: 当时的代码 Day23/
    link: https://github.com/syjlpineapple/ai-learning/tree/main/python/Day23
---

# Day 23：参数化测试与 pydantic 入门

11-17 你提过一个问题：测试是不是学得太多了。确实多了。Day 21 学 Mock，Day 22 学 fixture，原计划 Day 23 还要继续学测试。我们的目标是做 AI 应用，不是当测试工程师，测试工具现在已经够用。

所以今天只花 10 分钟补一个小工具，剩下的时间学一个以后几乎每天都会用到的东西：**pydantic**。

先记住一句话，今天的两部分都围绕它：**pytest 验证代码，pydantic 验证数据。**

## 一、参数化测试（约 10 分钟）

假设有一个年龄校验函数：

```python
def validate_age(age: int) -> bool:
    return 0 <= age <= 120
```

想测 18、0、120、-1、121 这五种情况，你可能会这样写：

```python
def test_validate_age():
    assert validate_age(18) is True
    assert validate_age(0) is True
    assert validate_age(120) is True
    assert validate_age(-1) is False
    assert validate_age(121) is False
```

能用。但要测 30 组数据，就得写 30 行几乎一样的 `assert`。

pytest 提供了 `@pytest.mark.parametrize`：**测试函数只写一遍，数据单独列出来，每组数据各跑一次。**

```python
import pytest


@pytest.mark.parametrize(
    "age, expected",        # 参数名
    [
        (18, True),         # 每一组数据，按顺序对应上面的参数名
        (0, True),
        (120, True),
        (-1, False),
        (121, False),
    ]
)
def test_validate_age(age, expected):
    assert validate_age(age) is expected
```

用 `-v` 运行，你会看到 5 个独立的测试，方括号里就是那一组数据：

```text
test_validate.py::test_validate_age[18-True] PASSED                      [ 20%]
test_validate.py::test_validate_age[0-True] PASSED                       [ 40%]
test_validate.py::test_validate_age[120-True] PASSED                     [ 60%]
test_validate.py::test_validate_age[-1-False] PASSED                     [ 80%]
test_validate.py::test_validate_age[121-False] PASSED                    [100%]
============================== 5 passed in 0.05s ==============================
```

记住：**参数化不是把所有数据塞进一次测试，而是让 pytest 为每组数据单独跑一次测试函数。** 哪一组失败了，一眼就能看出来。

## 二、pydantic（约 25 分钟，今天的重点）

### 为什么需要它

假设用户向 AI 应用提交了一份数据：

```json
{
    "name": "jack",
    "age": 25,
    "email": "jack@gmail.com"
}
```

我们希望：`name` 是字符串，`age` 是整数而且不能小于 0，`email` 是字符串。

回想一下 Day 11 到 Day 14，你读历史记录文件时，是一个字段一个字段地写 `if` 检查的。数据一多，代码会被这些检查淹没。

pydantic 换了个思路：**你只用一个类写出「数据应该长什么样」，检查的事交给它。**

### 安装

```bash
python -m pip install pydantic
```

你仓库的 `.venv` 里已经装好了（2.14.3），不用再装。

### 第一个模型

```python
from pydantic import BaseModel


class User(BaseModel):
    name: str
    age: int
    email: str


user = User(
    name="jack",
    age=25,
    email="jack@gmail.com"
)

print(user.name)
print(user.age)
print(user.email)
```

```text
jack
25
jack@gmail.com
```

看起来和普通的类差不多。区别在于 `User` 继承了 `BaseModel`：创建对象的那一刻，pydantic 已经按每个字段的类型检查过一遍了。

### 数据不对的时候

```python
from pydantic import ValidationError

try:
    user = User(
        name="jack",
        age="hello",
        email="jack@gmail.com"
    )
except ValidationError as e:
    print(e)
```

```text
1 validation error for User
age
  Input should be a valid integer, unable to parse string as an integer [type=int_parsing, input_value='hello', input_type=str]
    For further information visit https://errors.pydantic.dev/2.14/v/int_parsing
```

`"hello"` 转不成整数，pydantic 抛出 `ValidationError`。这段报错说清了三件事：**哪个字段**（`age`）、**为什么不行**（不是合法的整数）、**收到的是什么**（`'hello'`）。比你自己写 `raise ValueError("格式错误")` 详细得多。

### 加上范围限制

光检查类型还不够。年龄是整数，但 -1 岁显然不合理。用 `Field` 加上规则：

```python
from pydantic import BaseModel, Field


class User(BaseModel):
    name: str = Field(min_length=2, max_length=20)
    age: int = Field(ge=0, le=120)
    email: str
```

| 参数 | 含义 |
|---|---|
| `min_length=2` | 最少 2 个字符 |
| `max_length=20` | 最多 20 个字符 |
| `ge=0` | 大于等于 0（greater than or equal） |
| `le=120` | 小于等于 120（less than or equal） |
| `gt=0` | 严格大于 0（greater than） |

传一个名字只有一个字、年龄 -1 的用户进去：

```text
2 validation errors for User2
name
  String should have at least 2 characters [type=string_too_short, input_value='j', input_type=str]
    For further information visit https://errors.pydantic.dev/2.14/v/string_too_short
age
  Input should be greater than or equal to 0 [type=greater_than_equal, input_value=-1, input_type=int]
    For further information visit https://errors.pydantic.dev/2.14/v/greater_than_equal
```

（演示时我给这个模型起名叫 `User2`，所以报错第一行是 `User2`。）两个字段都错了，它**一次全部列出来**，不会只告诉你第一个。

这样，数据的规则就集中写在模型里，不用散落在各处的 `if` 里。

注意：`email: str` 只检查它是不是字符串，`"不是邮箱"` 也能通过。邮箱格式的校验以后再学。

## 三、pydantic 在 AI 应用里站在哪（约 5 分钟）

假设我们在做 AI 电商文案生成系统，用户提交：

```json
{
    "product_name": "无线蓝牙耳机",
    "price": 199,
    "platform": "淘宝"
}
```

定义一个请求模型：

```python
from pydantic import BaseModel, Field


class ProductRequest(BaseModel):
    product_name: str
    price: float = Field(gt=0)
    platform: str
```

数据先过它这一关，合法的才交给大模型：

```text
用户提交产品信息 → 【pydantic 校验】 → 调用大模型 API → 处理大模型返回的结果
```

后面的 FastAPI、大模型结构化输出、Agent 都会用到它。

## 四、今天的作业

在 `python/Day23/` 下新建三个文件：

1. **`user_model.py`**：`User` 模型。`name` 字符串，长度 2～20；`age` 整数，0～120；`email` 字符串
2. **`product_model.py`**：`ProductRequest` 模型。`product_name` 字符串；`price` 浮点数，**必须大于 0**；`platform` 字符串
3. **`test_models.py`**：用 `@pytest.mark.parametrize` 测 `User` 的年龄：18、0、120 能创建成功；-1、121 要失败。失败的情况用 `pytest.raises(ValidationError)`

## 五、小测

**1.** `@pytest.mark.parametrize` 的作用是什么？

- A. 自动生成 Python 类
- B. 使用多组输入数据分别执行同一个测试函数
- C. 自动捕获异常
- D. 自动连接数据库

**2.** pydantic 模型为什么要继承 `BaseModel`？

- A. 为了让 Python 支持多线程
- B. 为了获得 pydantic 的数据校验和模型能力
- C. 为了自动连接 API
- D. 为了自动生成数据库

**3.** 数据不符合 pydantic 模型的校验规则时，通常会发生什么？

- A. 自动忽略错误字段
- B. 返回 `None`
- C. 抛出 `ValidationError`
- D. 自动修复所有错误

<details>
<summary>答案</summary>

1. B。
2. B。
3. C。它不会悄悄放过，也不会帮你改，直接抛异常，告诉你哪里不对。

</details>

## 讲评（11-19）

写作业之前，你先把课上的两段演示敲了一遍：`parametrize_test.py` 和 `pydantic_demo.py`，我重新跑过，都能正常运行。`parametrize_test.py` 里只写了 18、0、120 三组，-1 和 121 这两组「应该失败」的没写。这两组其实更重要：我把函数故意写坏成 `return True`，只测那三组的话，3 个测试照样全过。

11-19 你交了作业的三个文件和理解题。

**`user_model.py` 完全符合要求。**

**`product_model.py`** 写成了 `price: float = Field(ge=0)`。`ge` 是大于**等于**，价格为 0 也能通过。我把两种写法各做成一个模型（`ProductGe` 用 `ge=0`，`ProductGt` 用 `gt=0`），都传 `price=0`：

```text
product_name='无线蓝牙耳机' price=0.0 platform='淘宝'
1 validation error for ProductGt
price
  Input should be greater than 0 [type=greater_than, input_value=0, input_type=int]
    For further information visit https://errors.pydantic.dev/2.14/v/greater_than
```

第一行是 `ProductGe`，0 元的商品被收下了；后面是 `ProductGt`，被拦了下来。

要求是「必须大于 0」，所以要用 `gt=0`。仓库里的 `product_model.py` 现在还是 `ge=0`，记得改过来。

**`test_models.py`** 是这次最该讲的。第一版是这样：

```python
def test_model(age, expected):
    try:
        user = User(name="jack", age=age, email="jack@gmail.com")
    except ValidationError as e:
        print(e)
```

两个问题：`expected` 根本没用上；出错了只是打印，没有断言。**这样的测试永远不会失败。** 我把模型故意写错，上限从 120 改成 200，再用这个写法跑：5 个全部 PASSED，121 岁明明该被拦下却被放了进来，测试一声不吭。

改成断言的写法：

```python
def test_model(age, expected):
    if expected:
        user = User(name="jack", age=age, email="jack@gmail.com")
        assert user.age == age
    else:
        with pytest.raises(ValidationError):
            User(name="jack", age=age, email="jack@gmail.com")
```

同一个写错的模型，这次 121 那一组失败了：

```text
FAILED test_demo.py::test_with_assert[121-False] - Failed: DID NOT RAISE Vali...
```

这就是 `pytest.raises` 比自己写 `try/except` 好的地方：抛了 `ValidationError` 就通过；没抛、或者抛了别的异常，都算失败。

你后来按这个写法改好了，就是 `practice/test_models.py` 现在的样子。它开头导入的是 `dailypractice.Day23.practice.user_model`，练习目录后来改名成了 `python/`，这一行要跟着改成 `python.Day23.practice.user_model`。我按改名后的路径跑了一遍，5 个全部通过。

理解题你答的是 **1B、2B、3C**，全对。

这一天最重要的收获：**数据进入业务逻辑之前，先校验结构和类型。** 下一天在这个基础上，学怎么描述更复杂的数据：列表、可以为空的字段，以及模型里套模型。
