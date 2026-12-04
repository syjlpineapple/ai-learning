---
kind: lesson
outline: [2, 2]
time: 45 分钟
uses: [list 与 dict 类型注解, str | None, 嵌套模型, model_validate, 静态检查与运行时校验]
record:
  - text: 当时的代码 day24/
    link: https://github.com/syjlpineapple/ai-learning/tree/main/python/day24
---

# Day 24：类型注解进阶与嵌套模型

昨天的 `User` 只有三个简单字段：字符串、整数、字符串。真实的数据没这么平：一个订单里有一个用户，还有好几件商品；有的字段可以不填。

今天先把类型注解写得更细，再用 pydantic 描述「数据里套着数据」。

## 一、类型注解进阶（约 15 分钟）

### `list[str]`：说清楚列表里装的是什么

你以前可能这样写：

```python
def get_users() -> list:
    return ["jack", "tom"]
```

`-> list` 只说了返回一个列表，没说列表里是什么。更推荐：

```python
def get_users() -> list[str]:
    return ["jack", "tom"]


def get_scores() -> list[int]:
    return [90, 85, 95]
```

方括号里写元素的类型：`list[str]` 是「字符串组成的列表」，`list[int]` 是「整数组成的列表」。

### `dict[str, str]`：键和值分别是什么

```python
def get_user() -> dict[str, str]:
    return {
        "name": "jack",
        "email": "jack@gmail.com"
    }
```

`dict[str, str]` 表示键是字符串，值也是字符串。如果值有字符串也有整数：

```python
def get_user() -> dict[str, str | int]:
    return {
        "name": "jack",
        "age": 25
    }
```

`str | int` 读作「字符串或整数」。

### `str | None`：可以为空

有的值允许不给：

```python
def get_username(name: str | None = None) -> str:
    if name is None:
        return "Anonymous"
    return name
```

`str | None` 表示可以是字符串，也可以是 `None`。在 Python 3.10 以前，同样的意思写成：

```python
from typing import Optional

name: Optional[str] = None
```

### `int | str`：几种类型都行

```python
from typing import Union

user_id: Union[int, str]

# Python 3.10 以后可以写成
user_id: int | str
```

我实测了一下，`Optional[str] == (str | None)` 和 `Union[int, str] == (int | str)` 都是 `True`，两种写法完全等价。你的 Python 是 3.10 以后的版本，直接用 `|` 就行。

### 注解是写给谁看的

有一件事要先弄清楚，讲评里会用到：**普通的类型注解，Python 运行时根本不检查。**

```python
def get_scores() -> list[int]:
    return ["九十", "八十五"]      # 注解说是整数列表，实际返回字符串


print(get_scores())
```

```text
['九十', '八十五']
```

照样运行，不报错。注解是写给人和编辑器看的：PyCharm、mypy 这类**静态检查**工具不运行代码，只读注解，发现对不上就在编辑器里给你画波浪线。我把这段放进 `check_types.py`，用 mypy（`.venv` 里装着）检查：

```text
check_types.py:43: error: List item 0 has incompatible type "str"; expected "int"  [list-item]
check_types.py:43: error: List item 1 has incompatible type "str"; expected "int"  [list-item]
```

那谁在运行时真正检查数据？昨天学的 pydantic。记住这个分工：**注解描述「应该是什么」，静态检查工具在写代码时提醒你，pydantic 在运行时把关。**

## 二、pydantic 嵌套模型（约 15 分钟，今天的重点）

一个订单包含一个用户和一组商品：

```text
Order
├── order_id
├── user        → 一个 User：name、email
└── products    → 很多个 Product：product_name、price
```

### 先定义基础模型

```python
from pydantic import BaseModel, Field


class User(BaseModel):
    name: str
    email: str


class Product(BaseModel):
    product_name: str
    price: float = Field(gt=0)
```

### 再把它们装进订单

```python
class Order(BaseModel):
    order_id: int
    user: User
    products: list[Product]
```

上一节学的注解在这里用上了：

- `user: User`：`user` 字段要符合 `User` 模型
- `products: list[Product]`：`products` 是一个列表，**里面每一项**都要符合 `Product` 模型

### 创建订单

```python
order = Order(
    order_id=1001,
    user={
        "name": "jack",
        "email": "jack@gmail.com"
    },
    products=[
        {"product_name": "iPhone", "price": 5999},
        {"product_name": "MacBook", "price": 12999}
    ]
)

print(order)
print(type(order.user))
print(type(order.products[0]))
```

```text
order_id=1001 user=User(name='jack', email='jack@gmail.com') products=[Product(product_name='iPhone', price=5999.0), Product(product_name='MacBook', price=12999.0)]
<class '__main__.User'>
<class '__main__.Product'>
```

这里最重要的一点：**你传进去的是普通字典，pydantic 会自动把它们转成对应的模型对象，并且逐个校验。** 所以 `order.user.name`、`order.products[1].price` 都能直接用点号取。顺便看一下，`price` 传的是整数 5999，存进去变成了 `5999.0`，因为字段声明的是 `float`。

如果第二件商品价格是负数：

```text
1 validation error for Order
products.1.price
  Input should be greater than 0 [type=greater_than, input_value=-100, input_type=int]
    For further information visit https://errors.pydantic.dev/2.14/v/greater_than
```

看第二行 `products.1.price`：`products` 列表里下标为 1（第二件）的那一项，它的 `price` 字段。数据套得再深，它都能一路指过去。

## 三、AI 应用里怎么用（约 5 分钟）

用户提交商品信息：

```python
{
    "product_name": "iPhone",
    "price": 5999,
    "platform": "JD"
}
```

用一个输入模型接住它：

```python
from pydantic import BaseModel, Field


class ProductRequest(BaseModel):
    product_name: str = Field(min_length=1)
    price: float = Field(gt=0)
    platform: str


request_data = ProductRequest(
    product_name="iPhone",
    price=5999,
    platform="JD"
)
```

只有通过校验的数据，才进入后面的 AI 处理流程。以后学 FastAPI，它也是用 pydantic 模型来校验请求、定义响应的。

## 四、今天的作业（约 10 分钟）

在 `python/day24/` 下新建 `models.py` 和 `test_models.py`。

**任务一**：在 `models.py` 里定义三个模型

| 模型 | 字段 | 约束 |
|---|---|---|
| `User` | `name: str` | 长度 2～20 |
| | `email: str` | |
| `Product` | `product_name: str` | |
| | `price: float` | 大于 0 |
| `Order` | `order_id: int` | |
| | `user: User` | 嵌套 User |
| | `products: list[Product]` | 商品列表 |

**任务二**：创建一个订单：编号 1001，用户 jack / jack@gmail.com，商品 iPhone 5999 元、MacBook 12999 元。打印 `order.user.name`、`order.products[0].product_name`、`order.products[1].price`。

**任务三**：用 pytest 测试三件事：

1. 正常订单创建成功
2. 商品价格为负数时，抛出 `ValidationError`
3. 用户名只有一个字符时，抛出 `ValidationError`

## 五、小测

**1.** `list[Product]` 表示什么？

- A. 列表中只能存放字符串
- B. 列表中存放 `Product` 类型的数据
- C. 创建一个 `Product` 类
- D. 自动连接数据库

**2.** 嵌套模型里，`user: User` 表示什么？

- A. `user` 必须是字符串
- B. `user` 必须是字典，不能是模型
- C. `user` 字段需要符合 `User` 模型的结构
- D. `user` 自动从数据库读取

**3.** 给 `Order` 的 `user` 字段传一个普通字典，pydantic 通常会怎样？

- A. 直接拒绝
- B. 自动转换成 `User` 模型并校验
- C. 自动删除 `user` 字段
- D. 返回 `None`

<details>
<summary>答案</summary>

1. B。
2. C。
3. B。pydantic 不只检查类型，还会把原始数据转换成结构化的模型对象。

</details>

## 讲评（12-02）

理解题你 11-19 当天就交了 **1B、2C、3B**，全对。代码作业隔了两个星期，12-02 晚上补上，又把理解题确认了一遍。

### `User("jack", "jack@gmail.com")` 为什么不行

写作业时你先问了这个。我跑了一下：

```text
TypeError: BaseModel.__init__() takes 1 positional argument but 3 were given
```

普通的类，`__init__` 是你自己写的，`def __init__(self, name, email)` 规定了按位置接收两个参数，所以 `User("jack", "jack@gmail.com")` 可以。继承 `BaseModel` 以后，`__init__` 是 pydantic 提供的，它只接收**关键字参数**，按字段名一一对上：

```python
user = User(name="jack", email="jack@gmail.com")
```

这样字段多的时候不会因为顺序写错而把值赋错，`User(email=..., name=...)` 换个顺序也没关系。

### 你交的代码

`models.py` 三个模型都对，嵌套写法也对。两处小地方：`name` 的长度上限写成了 50，要求是 20；`from typing import List` 配 `List[Product]` 没错，不过 Python 3.9 以后可以直接写 `list[Product]`，不用导入。你现在仓库里已经改成了 `max_length=20` 和 `list[Product]`，但 `from typing import List` 那行还留着，`ruff check` 会提示 `F401 typing.List imported but unused`，删掉就行。

`test_models.py` 当时只创建了订单再 `print`，没有 `assert`，也没有写那两个失败的测试。Day 23 讲过：**没有断言的测试永远不会失败。**

### 那个告警：「应该是 User 类型，但是给的是字典」

GPT 给你的改法是把 `User(...)`、`Product(...)` 换成字典，为的是练习字典自动转换。换完以后 PyCharm 就报了你看到的那个告警。

这正是第一部分说的分工：

- **PyCharm 只读注解。** `user: User` 写的是 `User`，你传了 `dict`，对不上，画波浪线
- **pydantic 在运行时转换。** 收到字典，按 `User` 的规则校验，再转成 `User` 对象，代码照样能跑

两边看的不是同一个阶段，所以「编辑器告警」和「运行正常」同时成立。PyCharm 我这里看不到，我用 mypy 检查了三种写法：

```python
# 写法一：传模型对象
Order(order_id=1001, user=User(name="jack", email="jack@gmail.com"),
      products=[Product(product_name="iPhone", price=5999)])

# 写法二：直接传字典
Order(order_id=1001, user={"name": "jack", "email": "jack@gmail.com"},
      products=[{"product_name": "iPhone", "price": 5999}])

# 写法三：model_validate
Order.model_validate({"order_id": 1001,
                      "user": {"name": "jack", "email": "jack@gmail.com"},
                      "products": [{"product_name": "iPhone", "price": 5999}]})
```

三种写法都放在同一个 `check_types.py` 里，只有写法二报错，两条分别指向它的 `user` 和 `products`：

```text
check_types.py:30: error: Argument "user" to "Order" has incompatible type "dict[str, str]"; expected "User"  [arg-type]
check_types.py:31: error: List item 0 has incompatible type "dict[str, object]"; expected "Product"  [list-item]
```

你最早交的就是写法一，本来没有告警。**怎么选：手里已经是模型对象，就直接传对象；数据是从 JSON、接口、大模型拿来的原始字典，就用 `Order.model_validate(字典)`。** `model_validate` 的参数类型本来就是「任意数据」，编辑器不会告警，转换和校验一样不少。

### 你现在的测试还差两步

你最后把 `test_order` 改成了 `model_validate`，方向对了。我在仓库里跑了一下 `python -m pytest python/day24 -v`：

```text
python/day24/test_models.py::test_order FAILED                           [ 33%]
python/day24/test_models.py::test_invalid_price PASSED                   [ 66%]
python/day24/test_models.py::test_invalid_username PASSED                [100%]
...
E       IndexError: list index out of range
```

`order_data` 里只放了 iPhone 一件商品，最后一行却断言 `order.products[1].price == 12999`，下标 1 的那件不存在。把 MacBook 加回 `products` 里就好。

另外两个失败测试还在用写法二 `Order(user={...}, products=[{...}])`，所以它们在 PyCharm 里应该还会报同样的告警（mypy 加上 `--check-untyped-defs` 检查，这两处一共报了 4 条）。把它们也改成 `Order.model_validate(...)`，告警就没了，`pytest.raises(ValidationError)` 照样能接住。

改完这两处，Day 24 就完成了。
