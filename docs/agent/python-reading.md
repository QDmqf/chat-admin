# 零 Python 基础的源码阅读入门

目标是让你能读懂本项目的智能助手后端：知道函数何时执行、数据是什么形状、请求在哪里等待、错误会传到哪里。可以先读一遍本篇，再对照 [功能详解](feature-walkthrough.md) 和 [后端源码逐段讲解](backend-walkthrough.md)。

以下示例是阅读用的局部代码，除明确标为实际代码的段落外，不应直接替换项目实现。

## 先认识 Python 在项目里的位置

浏览器运行 Vue 页面；Express 已经提供用户、角色、订单和日志接口。Python 是单独运行的第三个服务，负责把自然语言问题变成工具调用，把结果变成答案，以及保存会话和待确认操作。

| 目录 | 运行在哪里 | 做什么 |
| --- | --- | --- |
| `src/` | 浏览器 | 展示页面，发送问题，接收事件，提供确认按钮 |
| `agent-service/app/` | Python 服务进程 | 对话、模型、工具、会话数据、确认流程 |
| `server/src/` | Node.js 服务进程 | 业务校验、业务权限、正式业务数据写入 |

三个服务之间通过 HTTP 交换数据。前端不能直接调用 Python 文件里的函数，而是请求 FastAPI 注册的 URL。

## 文件是如何被执行的

启动命令中的 `uvicorn app.main:app --app-dir agent-service` 可以拆开理解：

- `--app-dir agent-service`：从这个目录寻找 Python 模块。
- `app.main`：导入 `app/main.py`；点号表示模块层级。
- `:app`：取该模块中名字为 `app` 的 FastAPI 实例。
- `--port 8000`：监听 8000 端口。

导入一个模块时，它最外层的代码会执行，因此 `settings = get_settings()`、`express = ExpressClient()`、`agent_service = AgentService()` 会创建对象。`def` 声明的函数体通常要等到调用时才执行。注册路由时会运行装饰器，但不会因此执行一次聊天。

同一进程通常缓存已导入模块，所以这些模块级对象会被请求复用。启动多个 worker 时，每个进程各有一套对象；MySQL 命名锁由服务器协调，因此与 Python 内存集合不同。

## 缩进就是代码块

```python
if action["status"] == "confirmed":
    return action
message = "准备执行"
```

冒号后下一层缩进是 `if` 的内部，类似其他语言大括号中的代码。`message` 恢复原缩进，已经不属于这个 `if`。

Python 文件通常用四个空格缩进，不混用 Tab。补注释时保持原代码缩进；改变缩进可能直接改变执行逻辑。

## 常用值与数据结构

| 写法 | 含义 | 项目例子 |
| --- | --- | --- |
| `None` | 没有值 | 没查到会话，或请求未传 conversationId |
| `True` / `False` | 布尔值 | 是否拿到锁、是否有权限 |
| `str` / `int` / `float` | 字符串、整数、小数 | 问题、动作 ID、金额 |
| `[]` | 列表，可按顺序存多项 | 消息列表、工具列表 |
| `{}` | 空字典，存键和值 | 空参数、空 metadata |
| `{"id": 7}` | 字典 | 一条用户/会话/动作记录 |
| `set()` | 集合，无重复元素 | 权限码、正在生成的会话 ID |
| `(action_id, user_id)` | 元组 | SQL 参数列表 |

`{}` 是字典，不是空集合。建立空集合要用 `set()`。

### 字典取值与对象取属性不同

```python
conversation["id"]       # 字典中必须存在 id，否则抛 KeyError
profile.get("name")      # 字典没有 name 时返回 None
profile.get("name", "")  # 没有该键时返回空字符串
principal.id             # 对象的 id 属性
```

在本项目中，数据库转换后的记录通常是字典，所以经常出现 `action["status"]`；身份和配置是对象，所以使用 `principal.id`、`settings.llm_mode`。

注意 `.get("name", "默认")` 的默认值只用于键不存在，不会把已有的 `None` 自动替换掉。项目常用 `profile.get("name") or ""` 同时处理空值。

### 空值判断

`None`、`False`、`0`、空字符串、空列表、空字典在 `if` 中都按假处理。

```python
if not action:
    raise ToolError("待确认动作不存在")
payload = action.get("payload") or {}
```

第一段表示“没有动作就报错”；第二段表示“payload 为假值时使用空字典”。`or` 返回选中的值，不一定返回布尔值。`is None` 则只判断是否为 `None`。

## 函数声明怎么读

这是项目实际函数声明的一部分：

```python
async def confirm_action(action_id: int, principal: AgentPrincipal, trace_id: str) -> Dict[str, Any]:
```

从左到右：`async def` 声明异步函数；函数名是 `confirm_action`；括号中有三个输入；`:` 后是各输入的类型提示；`->` 后是返回值类型提示；最后的冒号开始函数体。

`Dict[str, Any]` 表示“键是字符串、值可能是任意类型的字典”。它是给阅读者和工具看的类型说明，不会单凭这一行自动校验所有业务数据。请求校验主要由 Pydantic 模型及各处理函数完成。

| 常见类型提示 | 可以怎样理解 |
| --- | --- |
| `List[Dict[str, Any]]` | 由多条字典记录组成的列表 |
| `Optional[int]` | 整数或 None；是否允许省略还要看有没有默认值 |
| `Set[str]` | 字符串集合 |
| `Awaitable[Dict[str, Any]]` | 等待后可得到字典结果的对象 |
| `AsyncIterator[bool]` | 异步迭代时产出布尔值；本项目也用于上下文管理器的类型说明 |
| `AsyncGenerator[Dict[str, Any], None]` | 可以多次异步产出字典，供调用者逐项消费 |

### 位置参数、命名参数与星号

```python
await list_messages(conversation_id, limit=20, recent=True)
```

第一个是位置参数，后两个按名称传入。本项目函数中的单独 `*` 表示后面的参数只能按名称传：

```python
async def list_messages(conversation_id, limit=100, *, recent=False):
    ...
```

所以 `recent=True` 不能随意改成第三个位置参数。`...` 在此表示省略说明，不是要补入项目的业务代码。

`**options` 则把字典展开为多个命名参数。`db.py` 中的 `**self._connection_options()` 等价于把 host、port、user 等字段分别传给驱动。工具包装里的 `**kwargs` 是反方向：把接收到的多个命名参数收集成一个字典。

## async 和 await

同步函数用 `def`，直接调用后得到结果。异步函数用 `async def`，调用通常先得到协程对象，使用 `await` 等待它执行到结果。

```python
profile = await express.profile(token, trace_id=trace_id)
```

意思是“请求 Express 的身份接口，等待完成，把返回值赋给 profile”。等待网络或数据库时，事件循环可以处理其他任务；当前函数仍然要等这一句完成，才执行下一句。

**连续写两个 await 默认仍是先后执行，不是自动并行，也不等于创建新线程。** 项目测试中的 `asyncio.create_task` 才会把工作安排为独立异步任务。

## return 和 yield

`return` 给出结果并结束当前函数。`yield` 给出一项结果并暂停，调用方下次继续迭代时，从暂停处往下执行。

阅读示例：

```python
async def events():
    yield {"event": "tool_start", "data": "开始查询"}
    result = await query_business_api()
    yield {"event": "tool_result", "data": result}
```

前端可以先看到开始事件，然后才等业务查询结果。调用方用 `async for event in events():` 逐个接收。

`orchestrator.stream_chat` 就是这类异步生成器。它不是返回一个完整答案字符串；`EventSourceResponse` 持续迭代它，并把事件编码后发往浏览器。生成器中的裸 `return` 表示结束事件流，后面的代码不再执行。

## async with 和 finally

`with` 是“进入一段需要准备与收尾的作用域”；`async with` 允许准备和收尾包含异步等待。

```python
async with _action_lock(action_id, principal.id):
    action = await get_action(action_id, principal.id)
    # 这里继续校验、执行业务和保存状态
```

在本项目里，进入前尝试拿锁，块内持锁，退出时释放。不能只把读取动作的一句放在锁内、把写业务放在锁外，那样仍会发生竞争。

`@asynccontextmanager` 把含一次 `yield` 的异步函数变成可用于 `async with` 的管理器：

```python
@asynccontextmanager
async def resource():
    connection = await open_connection()
    try:
        yield connection  # 调用方的 with 内部代码在此期间运行
    finally:
        connection.close()
```

这里的 `yield` 交付资源给调用方，**不是发送 SSE**。是否发给浏览器取决于调用位置，不能看见 yield 就认定是流式消息。

## 错误处理

```python
try:
    result = await express.create_order(token, payload, trace_id)
except UpstreamError as exc:
    raise ToolError(exc.message) from exc
finally:
    connection.close()
```

`try` 放可能失败的操作；`except` 捕获指定异常；`as exc` 给异常起局部名字；`raise` 抛出异常并中断正常路径；`from exc` 保留原始原因；`finally` 负责无论成功、失败还是提前返回时的收尾。

本项目常见三层错误：

| 类型 | 谁抛出 | 谁处理 |
| --- | --- | --- |
| `UpstreamError` | ExpressClient 发现业务/网络错误 | 身份依赖、工具包装或动作执行层 |
| `ToolError` | 参数、工具权限、动作状态等检查 | 普通动作 API 转成 HTTP 400；聊天内转成工具失败结果或事件 |
| `HTTPException` | FastAPI 接口或依赖 | FastAPI 输出相应 HTTP 状态与 detail |

`asyncio.CancelledError` 表示任务被取消。对话中捕获后再次 `raise`，让框架知道取消，清理交给 `finally`。不要为让页面“正常”而吞掉所有取消信号。

## class 和 self

`class` 把有关的数据与方法放到一个对象里。`__init__` 在创建实例时初始化；`self` 表示当前实例。

```python
service = AgentService()  # 调用初始化方法
service.active           # 这个实例维护的会话 ID 集合
```

`self.active` 不属于 MySQL，也不由不同 Python 进程共享。与之对应，`Database.named_lock` 把互斥交给 MySQL，同一实例上的不同进程才能协调。

`@dataclass` 会按字段生成常用方法，本项目用它描述身份、工具和规则规划结果。不要把它理解成数据库表模型：声明 dataclass 不会自动建表。

## 装饰器与 FastAPI 依赖

以 `@` 开头的行修饰下一项定义。本项目重要的几种：

| 写法 | 用途 |
| --- | --- |
| `@router.post("/chat")` | 把函数注册为 POST 接口处理函数 |
| `@property` | 将方法作为属性读取，例如 settings.effective_llm_mode |
| `@staticmethod` | 方法不需要自动传入 self |
| `@lru_cache(maxsize=1)` | 缓存函数结果，本项目用于复用配置对象 |
| `@asynccontextmanager` | 定义可用于 async with 的资源生命周期 |

```python
principal: AgentPrincipal = Depends(get_principal)
```

不是让浏览器发送一个 principal 对象。FastAPI 在处理请求时先运行 `get_principal`，把结果注入路由参数；依赖报错时，路由的业务代码不会继续。

`ChatRequest(BaseModel)` 则让 FastAPI 按字段解析/校验 JSON 请求体。比如 message 太长会先被框架拒绝；message 是空白但长度合法，则到 `chat` 中 strip 后被拒绝。

## 容易卡住的简写

| 写法 | 读法 |
| --- | --- |
| `value if condition else other` | 条件成立用 value，否则用 other |
| `[item["id"] for item in rows]` | 逐条取 id，组成新列表 |
| `{str(value) for value in values}` | 转成字符串后放进集合，自动去重 |
| `rows.reverse()` | 原地反转列表，会改变 rows |
| `items[:-1]` | 取除最后一项外的部分，形成新列表 |
| `text[:160]` | 从开头取最多 160 个字符，不含索引 160 |
| `start, end = pair` | 将两项元组拆到两个变量 |
| `isinstance(value, dict)` | 判断值是不是字典 |
| `f"动作 {action_id}"` | 把变量格式化进字符串 |
| `Path(__file__).resolve()` | 找到当前 Python 文件的绝对路径 |

`json.dumps` 是把 Python 数据变成 JSON 文本；`json.loads` 是把 JSON 文本还原为 Python 数据。Python 字典不是一段 JSON 字符串；工具 arguments 在不同层可能处于不同形态，需留意类型。

## import 与前导下划线

`from .store import get_action` 的点号表示从当前包的同级模块导入。`from fastapi import ...` 则导入已安装依赖。

单个前导下划线通常表示内部帮助函数，例如 `_event`、`_request`；它是代码约定，不是权限机制。修改公开入口时先查调用方，内部函数也可能被多个文件复用。

## 现在可以怎样阅读项目

先打开 `api.py` 找 URL，找它调用的函数，再沿 `await` 进入下一层；遇到 `yield` 看调用者是谁，遇到 `return` 看返回的是字典、对象还是响应。先读通“查询待支付订单”和“确认创建订单”两条链，再看所有工具的参数表。

完成这一篇后，你应能说明：`principal.id` 与 `action["id"]` 的区别、为什么需要 await、聊天为何多次 yield、确认为什么用 async with，以及数据库记录和浏览器显示为什么不是同一个对象。
