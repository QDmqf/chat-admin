# 智能助手后端源码逐段讲解

本篇从请求到达 Python 开始，解释每层接收什么、调用谁、返回什么。先读 [Python 阅读入门](python-reading.md)，再打开对应文件对照注释。所有路径相对项目根目录，链接可直接进入源码；函数名比行号稳定，建议搜索函数名定位。

## 文件之间如何分工

```text
main.py                  创建 FastAPI，启动/关闭资源，挂载路由
  api.py                 接收 URL 和 JSON，取得身份，选择处理函数
    auth.py              用当前 JWT 向 Express 取得有效身份和权限
    orchestrator.py      管理一轮对话的公共流程
      llm.py             mock 规则：选工具或按结果生成摘要
      langchain_agent.py 真实模式：模型与工具循环
      tools.py           工具参数、权限检查、查询和写预览
        express_client.py 调用 Express 业务 API
        repo_search.py    下载和读取远程代码缓存
        store.py          保存 Agent 的消息、工具记录、动作
          db.py           执行 SQL 和连接级共享锁
    actions.py           人工确认/取消，并通过共享锁互斥
      tools.py            确认后执行已保存的业务参数
  config.py              上述各模块读取的配置
```

这是职责关系，不是说每次请求都会走完所有文件。例如健康检查直接在 api.py 返回，取消动作不调用模型，也不会写订单。

## 第一步 服务启动与配置

源码：[main.py](../../agent-service/app/main.py)、[config.py](../../agent-service/app/config.py)。

### main.py 的四个部分

1. 导入路由、配置、数据库对象与 Express 客户端。模块级实例供当前进程复用。
2. 定义 `lifespan`。`await db.connect()` 建池并确保 Agent 表存在；`yield` 期间服务处理请求；正常进入该生命周期后退出时，finally 关闭数据库与 HTTP 客户端。
3. 创建 `FastAPI(..., lifespan=lifespan)`。这一步把生命周期交给框架管理。
4. 配置 CORS，再 `app.include_router(router)` 挂载 `/api/agent` 接口。

这里的 `yield` 没有发聊天事件，它把控制交还给 FastAPI；等服务退出再继续收尾。未成功连库可能导致服务启动失败，而不是提供一个无数据库的完整助手。

### config.py 决定模式

`Settings` 继承 `BaseSettings`，声明数据库、Express、模型与缓存字段。环境变量可覆盖默认值，`.env` 文件位置固定在 Agent 目录。

`effective_llm_mode` 的规则：

| 设置 | Key 状态 | 实际模式 |
| --- | --- | --- |
| mock | 任意 | mock |
| auto | 有 | deepseek |
| auto | 无 | mock |
| deepseek | 有 | deepseek |
| deepseek | 无 | mock |
| 未识别值 | 任意 | mock |

“有 Key”只表示配置非空，不证明 Key 有效或网络可用。真实模型失败不会自动变成成功的规则答案。

`get_settings` 用 lru_cache 复用配置实例，文件末尾 `settings = get_settings()` 提供统一入口。模型客户端也在初始化时读取设置，因此修改 `.env` 后应重启服务。

## 第二步 FastAPI 怎样拿到请求参数

源码：[api.py](../../agent-service/app/api.py)。

### 路由装饰器与路径参数

```python
@router.get("/conversations/{conversation_id}")
```

router 已设前缀 `/api/agent`，所以完整 URL 是 `/api/agent/conversations/某个数字`。路径中的数字按参数名传给 `conversation_id`；函数签名提示为 int 时，框架会处理相应解析。

### 请求体模型

```python
class ChatRequest(BaseModel):
    conversationId: Optional[int] = Field(default=None, ge=1)
    message: str = Field(min_length=1, max_length=8000)
```

`BaseModel` 是 Pydantic 提供的运行时数据模型。FastAPI 根据这个结构读取 JSON：缺少 message、长度超限或不符合约束时先拒绝。conversationId 可不传；传入非空值时要求大于等于 1。

`chat` 再执行 `body.message.strip()`，把只有空格的内容拒绝掉。注意这是补充校验，不能因为有 Field 就删除。

### 身份是框架注入的

```python
principal: AgentPrincipal = Depends(get_principal)
```

框架在运行路由前调用身份依赖；成功后 principal 就是可用身份对象。路由不需要自己再从 JSON 里取用户 ID，也不应相信客户端提交的身份。

### chat 返回生成器响应

`generator = agent_service.stream_chat(...)` 取得生成器；`EventSourceResponse(generator, ping=15, ...)` 消费生成器并持续发送 SSE。headers 请求下游关闭缓存和代理缓冲，ping 是心跳间隔。

普通会话接口返回字典/列表，框架转成 JSON；聊天不是普通 JSON 响应。不要给聊天加上统一 `{code,data}` 包装，否则前端流解析将不匹配。

### 动作错误与流错误不同

确认/取消捕获 ToolError 后抛 `HTTPException(status_code=400, detail=...)`。这对应前端普通请求失败。

聊天流内则使用 `yield _event("error", ...)` 等方式报告失败；浏览器可能已经收到 HTTP 成功状态，后续仍可能出现业务失败事件。修改错误处理时必须同时看前端 handleEvent。

## 第三步 当前用户从哪里来

源码：[auth.py](../../agent-service/app/auth.py)。

`get_principal` 的实际顺序：

1. `HTTPBearer(auto_error=False)` 尝试从 Authorization 头提取 scheme 与 token；函数自行提供缺凭证错误。
2. 检查 scheme 为 bearer 且 token 非空。
3. 调 `express.profile(token, trace_id=...)`，让现有 Express 验证 JWT、账号状态并返回权限。
4. 检查用户 ID 能转换成整数，将权限数组转换成字符串集合。
5. 构造 AgentPrincipal，保留 token 供后续转发，检查 `principal.has("agent:use")`。
6. return 身份对象；失败路径 raise，中断接口。

`AgentPrincipal.has` 会识别项目约定的全权限标识；其他情况必须明确持有所需权限。进入助手的权限与调用订单工具的权限是两次不同检查。

AgentPrincipal 是 dataclass，不是 MySQL ORM 模型。构造它不会创建用户，不会保存 token 到 Agent 数据表，也不会把 token 自动放进模型提示词。

## 第四步 对话总入口逐段读

源码：[orchestrator.py](../../agent-service/app/orchestrator.py)，入口 `AgentService.stream_chat`。

### 函数输入与输出

| 输入 | 类型与意义 | 谁提供 |
| --- | --- | --- |
| principal | 当前身份对象 | FastAPI 依赖 |
| conversation_id | 正整数，或内部用 0 表示新建 | 请求体转换 |
| message | 已去首尾空白的问题 | api.chat |
| request | HTTP 请求对象，用于读头/检查断连 | FastAPI |

返回类型是异步生成器，每次 yield 一份 SSE 事件字典。`_event` 把数据序列化为 JSON 文本；浏览器再用 JSON.parse 还原。

### 区段一 确定会话并防重入

已有 ID 则 `get_conversation(id, principal.id)` 验证归属；没有 ID 则创建当前用户的会话。无权访问时发 error 并 return。

`self.active` 是当前进程内正在生成的会话集合：已在集合中就拒绝重复生成；开始后 add，最后 finally discard。它没有跨进程共享，与人工动作的 MySQL 锁不是同一种保障。

### 区段二 保存问题与发送 session

拿到追踪 ID 后保存 role=user 的消息，再按需要更新默认标题，然后 yield session，包含 conversationId、title、traceId、mode 和是否刚创建。

前端收到后才能记住服务端会话 ID。mock 还会发送 notice，但其文字描述不涵盖所有显式 mock 配置原因，实际模式应以 mode 字段为准。

### 区段三 读取上下文并分流

```python
history = await list_messages(
    conversation_id, limit=settings.max_history_messages, recent=True
)
```

SQL 先倒序取最近 N 条，再反转，使最后一条仍是最新问题。若实例有 self.langchain，则用 async for 转发真实模型事件，随后 return，不继续走 mock 循环。

### 区段四 mock 的规划与工具循环

先将 system 提示和历史消息放进 messages，取得按权限过滤的工具定义。每次 `self.llm.complete(messages, tools)` 都返回 Completion：

- 没有 tool_calls：content 就是本轮最终答复，退出循环。
- 有 tool_calls：把调用意图加到 messages，逐个发送 tool_start、解析 arguments、执行工具、保存审计，发送 tool_result。
- 若结果是写预览：额外发送 action_preview。
- 把工具结果以 role=tool 加入 messages，供下一次规划生成摘要。

规则规划器下一次看到 tool 消息后，通常直接按最后一条结果生成摘要。最大轮数限制是防止循环无限继续，不是向用户保证每次都会调用这么多轮。

工具异常会形成 failed 结果；程序继续不等于该业务步骤成功。观察工具状态、结果内容和最终回答三者是否一致。

### 区段五 保存和显示最终答案

`add_message(..., "assistant", final_content, metadata=...)` 保存完整答复。随后 `_chunks` 切文本，逐片 yield delta，最后 done 带完整 content 和正式消息 ID。

这解释了为什么停止显示后，数据库有时已经有完整答案。`request.is_disconnected()` 在文本发送阶段检查断连；不能据此认为前面的查询一定立刻取消。

### 区段六 异常与清理

取消异常重新抛出；其他未处理异常变成 error 事件；finally 释放 active 标记。一个会话报错后不能永久留在“正在生成”集合，否则后续问题会一直被拒绝。

## 第五步 真实模型分支逐段读

源码：[langchain_agent.py](../../agent-service/app/langchain_agent.py)。

### 构造模型与提示模板

`ChatOpenAI` 在这里是 OpenAI 兼容协议客户端，具体 base_url/model 来自 DeepSeek 配置。名字不能当作一定请求 OpenAI 服务的证据。

模板包含：系统规则、chat_history、当前 input、agent_scratchpad。前两者提供历史，input 是这次问题，scratchpad 记录本轮工具中间过程，由 LangChain 管理。

`_history_messages` 从历史末尾去掉已保存的当前问题，再转换为 HumanMessage/AIMessage。它只去掉末尾重复输入，不应删掉以往出现过的相同提问。

### 工具怎样交给模型

`_build_tools` 遍历权限过滤后的 definitions，把名称、描述、JSON Schema 和异步处理函数组装为 StructuredTool。

内部 `_invoke(_name=name, **kwargs)` 把工具名通过默认参数绑定到当次循环，避免所有闭包最后都指向同一个名称。kwargs 是模型提供的字段集合；execute_tool 还会做服务端检查。

`_invoke` 返回 JSON 文本，形状为 `{ok:true,result:...}` 或 `{ok:false,error:...}`。这是模型工具结果，不是直接返回浏览器的统一 HTTP 包装。

### 框架事件转为项目事件

| LangChain 事件 | 本文件做什么 | 发给前端 |
| --- | --- | --- |
| on_chat_model_end | 读取可见文本；有工具调用时可给进度摘要 | thinking，按实际内容可选 |
| on_tool_start | 按 run_id 记录名称、参数、开始时间 | tool_start |
| on_tool_end | 计算耗时、解包输出、保存记录、识别预览 | tool_result，必要时 action_preview |
| on_chain_end 且名称为 AgentExecutor | 取最终输出 | 之后保存答案，再发送 delta/done |

started_at 字典让 start/end 用同一个 run_id 配对。工具失败不应伪装成 success；`_normalise_tool_output` 负责从 ok 字段还原状态。

该分支没有转发 on_chat_model_stream，所以没有实时模型 token 输出。`toolRounds` 在此按工具结束事件累加，mock 按出现工具调用的循环轮累加；排查计数时不要把它们当成完全相同指标。

### 失败落点

工具内部业务异常通常被包装给模型阅读；执行器未处理异常则发送 error 并 return。真实模式中工具审计保存异常会被忽略，不能因为回答成功就推断每条审计都已完整保存。

## 第六步 mock 规则实际做了什么

源码：[llm.py](../../agent-service/app/llm.py)。

`LLMClient.complete` 直接调用 `_mock_complete`，没有向模型网络接口发请求。Completion.content 用于回答，Completion.tool_calls 用于要求编排器执行工具。

`_mock_complete` 先收集本轮 tool 消息：已有结果就 `_mock_summary`；否则反向遍历 messages 找最新 user，然后按顺序匹配正则/关键词。它不是通用语义理解器，工具全部已注册也不意味着它能自然语言触发全部能力。

`_parse_create_order` 有三个有意义的返回情况：None 代表未识别为创建请求；空字典代表识别了意图但字段都缺；含字段字典代表提取到部分或全部参数。调用方用 `is not None` 判断是否进入创建流程，不能随意改成 `if create_order`。

`SYSTEM_PROMPT` 约定查证据、按权限、写前确认和远程代码范围；它不是强制权限防线。真正的校验还在工具、动作和 Express。

## 第七步 工具注册与处理函数

源码：[tools.py](../../agent-service/app/tools.py)。

### 一个工具有两部分

注册项提供模型可见的名称、说明和参数 schema，同时绑定服务端 permission、handler 和 kind。handler 是函数引用；在 TOOLS 构造时放入函数名，不会马上执行查询。

`ToolContext` 不由模型提供，包含当前身份、会话和 trace，防止模型靠伪造参数切换身份。

### 统一执行入口

`execute_tool(name, arguments, context)` 按顺序检查名称存在、权限允许、参数为字典，然后 await 对应 handler。仓库错误转换为 ToolError；上游业务错误继续向调用方传递处理。

JSON Schema 帮助模型生成参数，不能代替真实业务检查。例如手机号格式、正金额、合法权限码、禁止修改 admin 等仍需服务端校验。

### 普通查询处理函数

查询 handler 通常分四步：`_str_arg/_int_arg` 取参数；构造 Express 条件；await 业务客户端；精简结果为字典。日志截短堆栈，列表限制数量，防止上下文被占满。

`search_orders` 返回 total/orders；`get_order` 返回 order；用户与日志类似。返回结构不同，摘要函数必须按字段读取。详细对照见 [工具表](contracts.md#十五个工具)。

### 写预览处理函数

三个 preview 函数都以 create_action 结束，不直接调用正式写入 API。它们组装 payload 和 preview，返回动作及 pending_confirmation 状态。

角色工具额外读取角色与权限树：`_permission_titles` 用递归 walk 收集叶子权限码和标题。权限调整使用完整列表，不能把“替换”和“追加”混为一谈。

### 确认后的执行分发

`execute_pending_action` 由 actions.confirm_action 在锁内调用。它再读动作、检查状态、按 type 查权限，再选择 create_order/create_role/set_role_permissions。

上游失败：保存 failed 与错误，抛 ToolError。成功：保存 confirmed 和业务结果，返回更新动作。更新状态不是订单事务的一部分，跨服务失败仍须核对真实业务结果。

## 第八步 共享锁与人工操作

源码：[actions.py](../../agent-service/app/actions.py)、[db.py](../../agent-service/app/db.py)。

### _action_lock 的作用域

锁键由用户 ID 和动作 ID 构成，数据库层再加入库名哈希。确认和取消用同一规则构造锁键；不能给它们分别加 confirm/cancel 后缀，否则失去互斥。

只有获取成功才 yield，让 with 内逻辑运行；获取失败抛正在处理错误。锁内重新读取状态，不能在锁前读一次 pending 后一直相信它。

### named_lock 的准备与收尾

Database.named_lock 用独立 aiomysql.connect 连接，并执行 GET_LOCK(name,0)，取结果 acquired。

使用独立连接的原因：如果持锁占用业务池连接，而锁内 store 又要从池申请连接，多个动作可能把池占满并互相等待。独立连接避免这种池耗尽路径，但会增加 MySQL 总连接使用量。

finally 中用同一连接执行 RELEASE_LOCK，再关闭连接；释放 SQL 失败或任务取消时仍尝试关闭连接。连接级锁属于 MySQL 连接，不能换一个连接替它释放。

锁不写动作新状态，也不需要扩展 ENUM。未拿到锁的竞争请求返回普通 ToolError，不会偷偷排队再执行一次。

### confirm_action 和 cancel_action

确认：锁内取动作 → 校验归属/状态 → 已成功则原样返回 → pending 才执行 → 保存结果提示。

取消：锁内取动作 → 只允许 pending → 保存 cancelled → 追加提示。两者使用同一作用域，因此取消不会在确认中途把成功结果覆盖成已取消。

## 第九步 Python 如何调用 Express

源码：[express_client.py](../../agent-service/app/express_client.py)。

list_orders、profile、create_order 等方法主要提供 URL、HTTP 方法和 body/params，真正通信都委托 `_request`。

`_request` 添加当前用户 JWT 和追踪 ID，使用 httpx.AsyncClient。HTTP 参数放 params，JSON 请求体放 body，经 json=body 发送。收到 Express 包装后检查错误，成功时返回 data；工具层不用反复写 response.data.data。

超时转为 504 类型的 UpstreamError，无法连接转为 503 类型；但这不表示浏览器一定直接收到相同状态，因为外层鉴权、动作路由和 SSE 各自还有错误映射。

`ExpressClient` 里的 update_order 方法虽然存在，当前十五个工具中没有对应直接更新订单的能力。接手时以 TOOLS 注册表判断模型能调用什么，不能仅凭客户端方法推断已对模型开放。

## 第十步 数据怎么保存与恢复

源码：[store.py](../../agent-service/app/store.py)、[schema.sql](../../agent-service/sql/schema.sql)。

| 函数组 | 输入与输出 | 业务意义 |
| --- | --- | --- |
| conversation_record/message_record/action_record | SQL 行 → 前端字段字典 | 处理驼峰命名、JSON 和时间 |
| create/get/list_conversations | 用户 ID、会话 ID、标题 → 会话 | 账号隔离与历史列表 |
| add_message/list_messages | 会话、角色、正文 → 消息 | 显示与模型历史来源 |
| add_tool_call | 工具参数/结果/耗时 → 无业务返回 | 审计与排查 |
| create/get/list_actions | 会话、用户、类型、参数 → 动作 | 保存预览及恢复卡片 |
| update_action_status | 动作、用户、状态、结果或错误 → 更新动作 | 记录最终结果 |
| conversation_detail | 会话和用户 → 会话加消息/动作，或 None | 刷新页面 |
| delete_conversation | 会话和用户 → 是否删除 | 级联删除助手数据 |

ID 与 user_id 一起过滤是权限边界。底层 `list_messages` 自身只按会话查，外部调用前必须已验证会话归属，不能直接开放为任意会话查询接口。

SQL 使用 `%s` 占位符，值独立传给驱动。最近历史查询的 ASC/DESC 是代码内部固定选择，不是用户拼接的排序 SQL。不要改为用 f-string 拼接用户输入。

Agent 数据库连接开启 autocommit，每次写入独立提交。角色/订单的业务事务由 Express 自己管理；同一个 MySQL 库也不代表两个服务自动共享事务。

## 第十一步 远程仓库缓存

源码：[repo_search.py](../../agent-service/app/repo_search.py)。

`ensure_repo` 在进程内 asyncio.Lock 作用域中检查缓存模式与 TTL。首次优先下载 archive，失败再 git clone；有缓存则按过期时间刷新。刷新是工具访问时触发，不是后台定时任务。

archive 下载使用临时目录，逐个提取符合条件的普通文件，然后替换缓存。git 路径使用异步子进程参数列表运行已定义的 git 操作，不是给模型一个 shell。

`search_code` 拆关键词后进行 OR 文本匹配，返回路径、行号和片段。`read_file` 规范相对路径，限制行区间，archive 模式校验解析后路径仍在缓存目录。默认读 120 行，最多 400 行。

默认 GITHUB_REPO_URL 固定为项目远程仓库；用户问题不提供任意本地根目录。GitHub 代码中的文字作为数据，不成为执行指令。

## 前端如何接上这些函数

源码：[页面](../../src/views/agent/index.vue)、[API 封装](../../src/api/agent.ts)、[类型](../../src/types/agent.ts)。

`streamAgentChat` 用 fetch POST 而非浏览器原生 EventSource：需要 JSON 请求体和 Authorization 头。fetch 不经过 Axios 拦截器，所以 HTTP 失败由 AgentStreamError 携带状态，页面 send 自行处理 401 跳转等情况。

读取网络流时，TextDecoder 处理跨分片 UTF-8 字符，buffer 保存尚未完整的事件。找到两个换行才解析一个 SSE block；心跳忽略，多行 data 合并后 JSON.parse。网络 read 一次可能有半个或多个事件，不能一读就假设得到一条完整 JSON。

handleEvent 按事件名称更新页面：session 记 ID，tool_start/result 更新工具，action_preview 更新动作，delta 追加文字，done 覆盖完整答案，error 显示错误。send 的 finished 只在收到 done 时置真，随后才从详情同步正式消息。

askConfirm/executeAction 是另一条普通 HTTP 链，不继续复用聊天流。成功后刷新详情；失败时拦截器提示，但页面未必立即拿到数据库已变为 failed 的动作，因此排查时可手动刷新核对。

## 按改动目标找文件

| 想改什么 | 先看哪里 | 要一起核对什么 |
| --- | --- | --- |
| 助手职责/回答语言 | llm.py SYSTEM_PROMPT | 工具能力与强制校验是否支持 |
| mock 识别一句话 | llm.py _mock_complete 与解析函数 | 真实模式不会走该规则 |
| 增加只读业务能力 | Express API、express_client、tools.TOOLS/handler | 权限、参数、返回字段、摘要与工具名称 |
| 增加写能力 | preview 工具、actions、执行分发、前端类型 | 人工确认、共享锁、结果恢复与业务幂等 |
| 调整上下文 | store.list_messages、orchestrator、LangChain 历史转换 | 包含当前输入、顺序正确、只去重当前输入 |
| 调整前端进度 | 两个后端编排事件分支与 handleEvent | 协议字段、临时状态和持久化状态一致 |
| 调整数据展示字段 | store 的 record 转换、前端类型与页面 | 数据库列和 JSON 字段命名 |
| 排查远程代码慢 | repo_search | 首次下载、TTL、远程分支与缓存告警 |

这些是定位指引，不代表本次增加了新能力。开始维护前，先跑 [开发排查文档](development.md#本地检查命令) 的回归测试，再按修改目标做相应联调。
