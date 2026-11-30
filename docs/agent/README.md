# 智能助手接手指南

本指南面向刚接手 ChatAdmin 的开发者，只覆盖智能助手页面、Python Agent 服务，以及它调用的 Express 接口。先理解一个边界：**模型负责选择工具和解释结果，Python 负责对话与确认流程，Express 负责业务权限、校验和正式写入。**

建议先看下面五张图，再沿着一条查询和一条写入路径读源码。图使用 Mermaid，可在支持 Mermaid 的 Markdown 预览器或 GitHub 中查看；详细字段见 [接口与工具对照](./contracts.md)，运行及排查见 [开发与排查](./development.md)。

## 查看部署配置

计划将前端、Express、Python 和 MySQL 全部放入本地 Docker，请先看 [全栈 Docker 实施方案](docker-fullstack-plan.md)，其中列出新增文件、容器地址变化、数据库接入选择和验收步骤。

[Python 服务与 Nginx 配置逐项详解](deployment.md)解释启动命令、环境变量、配置读取和代理，附未启用的 systemd/Nginx 模板；[Docker 文件详解](docker-explained.md)说明当前 MySQL 容器及工作区另一套 PostgreSQL 配置，避免把数据库环境与整套应用部署混淆；[ChatAdmin Docker 部署配置详解](../DOCKER_DEPLOYMENT.md)进一步给出从当前单 MySQL 容器到全栈容器化的完整配置蓝图。

## 按步骤重新开发

希望亲手从框架搭建到功能完成，请使用 [从零重建智能助手的分步开发手册](rebuild-workbook.md)。手册已扩展为二十四步开发与十二步部署：开发步骤补充具体编码顺序、输入输出、关键示例和验证方法，部署步骤覆盖镜像、Compose、Nginx、开发代理、更新回滚及独立备份恢复；复用现有 Vue/Express 基础，重新实现助手模块。

## 没有 Python 基础时的阅读路线

按以下顺序阅读，不需要先从完整 Python 课程学起：

1. [功能逐步详解](feature-walkthrough.md)：从打开页面、查询订单、生成预览到确认/取消，先明白用户在做什么、系统保存什么。
2. [Python 源码阅读入门](python-reading.md)：用项目实例认识缩进、字典、类型提示、async/await、yield、装饰器和 Depends。
3. [后端源码逐段讲解](backend-walkthrough.md)：从请求一路读到编排、工具、Express、数据库和共享锁，每段解释输入、执行步骤和输出。
4. 回到本页的五张导图，将刚读过的函数放回整体结构，再用 [接口工具对照](contracts.md) 查字段，用 [开发排查指南](development.md) 跑验证。

本次新增的源码注释分为模块入口说明、函数职责与输入输出、关键语法和状态变化说明。建议一边看讲解一边在编辑器搜索函数名，先读通查询与确认两条链，再看所有工具。

## 先理解这些术语

| 术语 | 在本项目里是什么意思 |
| --- | --- |
| Agent | 接收问题、选择工具、读取结果并形成回答的助手程序 |
| LLM | 大语言模型；本项目真实模式通过 DeepSeek 兼容接口请求模型 |
| 工具调用 | 模型输出工具名称和 JSON 参数，再由 Python 执行预先注册的函数；模型不能直接执行任意项目代码 |
| 编排 | 控制提问、调用工具、读取结果、继续分析和结束回答的顺序 |
| JWT | 登录后得到的身份令牌；浏览器和 Agent 都用它访问 Express |
| RBAC | 根据用户所属角色及角色权限，决定能否访问某个接口 |
| SSE | 服务端在一条 HTTP 连接中持续发送带名称的事件，前端边接收边更新页面 |
| payload 与 preview | payload 是实际执行参数；preview 是方便用户检查的展示摘要 |
| trace ID | 一次请求的追踪标识，用于关联工具调用、业务接口及日志 |
| 持久化 | 把内存里的消息或状态保存到 MySQL，刷新页面后仍可读取 |

## 功能导图

```mermaid
mindmap
  root((智能助手))
    会话管理
      首次发送自动创建
      列表与历史恢复
      按登录账号隔离
      删除及级联清理
    证据查询
      错误 操作 登录日志
      trace_id 关联诊断
      订单列表与详情
      用户列表与详情
      角色及权限树
    远程代码
      GitHub 快照缓存
      关键词搜索及行号
      文件区间阅读
    人工确认写入
      创建订单
      创建角色
      替换角色权限
      预览 确认 取消
    编排与展示
      mock 关键词规则
      DeepSeek 与 LangChain
      SSE 工具进度
      答案分片展示
    数据与权限
      Express JWT 身份
      agent use 入口权限
      工具级业务权限
      四张 Agent 数据表
```

mock 模式仍然读取真实业务数据、生成真实待确认动作，确认后也会真正写入。它只是不用模型 API，不代表模拟数据库。

## 服务架构图

```mermaid
flowchart LR
    U[登录用户] --> V[Vue 智能助手页面]
    V -->|普通 HTTP 与 POST SSE| P[Vite 开发代理]
    P -->|所有 /api| N[Docker Nginx 8080]
    N -->|/api/agent| A[FastAPI Agent 容器 8000]
    N -->|其余 /api| E[Express 容器 3000]
    A -->|用户 JWT 和追踪 ID| E
    A --> O[对话编排器]
    O --> M[mock 规则规划器]
    O --> L[LangChain AgentExecutor]
    L --> D[DeepSeek 兼容模型 API]
    M --> T[受权限约束的工具层]
    L --> T
    T -->|查询及确认后的写入| E
    T --> R[GitHub 远程缓存]
    A --> S[store 数据存取层]
    S --> AT[(Agent 四张表)]
    E --> BT[(用户 订单 角色 日志等业务表)]
```

两组表默认在同一个 MySQL 数据库，但代码职责分开：Agent 不直接修改订单/角色表。当前本地开发前端和 Docker 部署前端都使用新栈；DEV_* 代理目标可显式切回本机后端。Vite 代理只在开发时生效，部署时需为 `/api/agent` 和其余 `/api` 配置相应反向代理，聊天连接需要允许 SSE 并关闭响应缓冲。

代码工具在远程缓存中进行关键词检索，没有向量数据库或 embedding 流程；不会自动看到开发者刚修改的本地代码。

## 一次对话的时序图

```mermaid
sequenceDiagram
    actor U as 用户
    participant V as Vue 页面
    participant API as FastAPI
    participant E as Express
    participant O as 编排与工具
    participant DB as Agent 表
    U->>V: 输入 查询待支付订单
    V->>V: 添加用户消息与助手空占位
    V->>API: POST /chat 携带 JWT
    API->>E: GET /auth/profile
    E-->>API: 当前用户与权限
    API->>API: 检查 agent:use
    API->>O: stream_chat
    O->>DB: 检查或创建会话 保存用户消息
    O-->>V: session 会话 ID
    opt mock 模式
        O-->>V: notice
    end
    O->>O: 选择 mock 或 LangChain 编排
    O-->>V: tool_start
    O->>E: GET /business/orders 携带用户 JWT
    E->>E: 再次鉴权与权限校验
    E-->>O: 订单查询结果
    O->>DB: 保存工具参数 结果 耗时
    O-->>V: tool_result
    O->>O: 生成最终答案
    O->>DB: 保存完整助手消息
    O-->>V: delta 文本分片
    O-->>V: done 完整内容
    V->>API: 重新读取列表与当前会话详情
    API-->>V: 正式消息 ID 与动作状态
```

真实模型分支的工具循环由 `AgentExecutor` 执行；mock 分支在 `orchestrator.py` 中手工循环调用规则规划器。两条路径使用同一套工具实现和前端事件协议。

当前 `delta` 是**完整回复生成并保存后的文本切片**，不是逐 token 转发模型输出。工具进度会在执行期间发送。`thinking` 是模型在工具调用前给出的可见文本摘要，不能把它当作完整推理记录。

## 写操作流程与状态图

以创建订单为例：

1. 用户提出需求，模型或规则选择 `preview_create_order`。
2. 工具检查客户、手机号、产品、金额等字段，生成 `payload` 与可读 `preview`，插入动作表；状态为 `pending`。
3. SSE 发送 `action_preview`，页面显示待确认卡片。此时尚无正式订单。
4. 用户点击确认，页面弹窗再确认，然后调用 `/actions/{id}/confirm`。
5. FastAPI 重新取得当前身份，获取动作的 MySQL 命名锁后，重新核验归属、状态及权限。执行参数来自数据库动作记录，确认请求不重新提交订单字段。
6. `execute_pending_action` 调用 Express 创建订单；Express 再做权限和字段校验，在自己的事务中写订单。
7. 成功后 Agent 标记 `confirmed` 并写入会话提示消息，然后释放锁；页面刷新详情。

```mermaid
stateDiagram-v2
    [*] --> pending: preview 工具校验并落库
    pending --> confirmed: 用户确认且 Express 成功
    pending --> cancelled: 用户取消
    pending --> failed: 调用 Express 返回 UpstreamError
    confirmed --> confirmed: 顺序重复确认直接返回
    confirmed --> [*]
    cancelled --> [*]
    failed --> [*]
```

确认和取消使用相同的锁键。锁由 MySQL 管理，可协调连接同一 MySQL 实例的多个 Agent 进程；竞争请求立即返回“该操作正在处理中，请稍后刷新状态”，不会再次调用业务接口。锁使用独立短连接，避免持锁占满业务连接池；正常、异常或任务取消均执行释放与关闭。已成功的重复确认直接返回现有动作，不重复写业务或成功消息。

确认前因无权限等检查失败，动作可能仍为 `pending`；未知异常也不能一概理解为 `failed`。`failed`、`cancelled` 当前不能直接再次确认，需要重新生成预览。已执行动作不会因删除会话或取消聊天而回滚。

`pending_confirmation` 是工具返回值和前端进度状态；数据库动作使用 `pending`。`confirmed` 在此项目中表示业务接口已返回成功，不是“等待后续执行”。

## 数据关系图

```mermaid
erDiagram
    agent_conversations ||--o{ agent_messages : 保存消息
    agent_conversations ||--o{ agent_tool_calls : 保存工具记录
    agent_conversations ||--o{ agent_pending_actions : 保存动作
    agent_conversations {
        bigint id PK
        bigint user_id "逻辑关联业务用户"
        varchar title
        datetime updated_at
    }
    agent_messages {
        bigint id PK
        bigint conversation_id FK
        enum role
        mediumtext content
        json metadata
    }
    agent_tool_calls {
        bigint id PK
        bigint conversation_id FK
        varchar trace_id
        varchar tool_call_id
        json arguments
        longtext result
        varchar status
        int duration_ms
    }
    agent_pending_actions {
        bigint id PK
        bigint conversation_id FK
        bigint user_id
        varchar action_type
        json payload
        json preview
        enum status
        json result
        varchar error_message
    }
```

`user_id` 用于账号隔离，Agent 表没有指向业务用户表的外键。三张子表对会话设置 `ON DELETE CASCADE`。`store.py` 统一把 SQL 的下划线列名转换为前端驼峰字段，并转换日期及 JSON。

普通聊天保存用户消息、最终助手消息及工具执行记录，不保存完整 LangChain scratchpad。刷新会话会恢复消息与动作；当前接口不会恢复工具进度时间线。

## 源码阅读路线

以下路径均相对项目根目录 `chat-admin/`。按表格顺序读，避免先陷入页面样式或工具 schema 细节。

| 顺序 | 文件与入口 | 先理解什么 |
| --- | --- | --- |
| 1 | [页面](../../src/views/agent/index.vue) `send`、`handleEvent`、`executeAction` | 发送、事件更新、人工确认如何串起来 |
| 2 | [前端接口](../../src/api/agent.ts) `streamAgentChat`、`parseEventBlock` | JWT、POST SSE、跨网络分片缓冲 |
| 3 | [类型](../../src/types/agent.ts) | 会话、消息、动作、工具进度的字段区别 |
| 4 | [HTTP 路由](../../agent-service/app/api.py) | 身份依赖、请求校验、JSON 与 SSE 的边界 |
| 5 | [身份](../../agent-service/app/auth.py) `get_principal` | 向 Express 查询身份和权限 |
| 6 | [对话总入口](../../agent-service/app/orchestrator.py) `stream_chat` | 归属、落库、模式分流、异常清理 |
| 7 | [规则规划器](../../agent-service/app/llm.py) 或 [真实模型](../../agent-service/app/langchain_agent.py) | 哪段代码决定用什么工具和怎么回答 |
| 8 | [工具](../../agent-service/app/tools.py) `TOOLS`、`execute_tool` | 注册信息、业务参数、权限、查询与预览 |
| 9 | [确认取消](../../agent-service/app/actions.py) `_action_lock` 与 `tools.py` 的 `execute_pending_action` | 同一动作的确认与取消互斥，锁内执行正式写入 |
| 10 | [业务客户端](../../agent-service/app/express_client.py) `_request` | 转发 JWT、trace、统一错误及 data 解包 |
| 11 | [数据存取](../../agent-service/app/store.py)、[连接池](../../agent-service/app/db.py)、[表结构](../../agent-service/sql/schema.sql) | 记录如何存取、隔离与级联 |
| 12 | [远程代码检索](../../agent-service/app/repo_search.py) | 快照、缓存、关键词与行区间 |

配套入口：[启动生命周期](../../agent-service/app/main.py)、[配置](../../agent-service/app/config.py)、[开发代理](../../vite.config.ts)、[页面路由](../../src/router/routes.ts)。

## 沿具体例子追代码

查询待支付订单时，可以按以下调用链设置断点。真实模式由模型选择工具；mock 模式由关键词规则选择工具，最终都进入同一个 `search_orders`。

```text
页面 send()
  → src/api/agent.ts streamAgentChat()
  → api.py chat()，先通过 auth.py get_principal()
  → orchestrator.py AgentService.stream_chat()
  → mock: LLMClient.complete() → _mock_complete()
    或真实模式: LangChainAgent.stream() → AgentExecutor → StructuredTool
  → tools.py execute_tool("search_orders", ...) → search_orders()
  → express_client.py list_orders() → _request()
  → server/src/routes/orders.js GET /
  → SQL 查询 orders → 返回结果 → 工具记录落库 → 最终答案落库
  → SSE delta / done → 页面 handleEvent() → 刷新会话详情
```

确认创建订单时，入口已经不在模型循环中：

```text
页面 askConfirm() → executeAction(action, 'confirm')
  → confirmAgentActionApi(action.id)
  → api.py confirm()，重新获取当前身份
  → actions.py confirm_action() → _action_lock() 获取共享锁
  → tools.py execute_pending_action()
  → express_client.py create_order()
  → server/src/routes/orders.js POST /
  → Express 校验并提交业务事务
  → Agent 更新动作 confirmed，保存结果提示消息
  → 页面刷新详情和历史列表
```

## 页面状态与代码逻辑

| 状态或方法 | 作用与生命周期 |
| --- | --- |
| `meta` | `/meta` 返回模型、当前用户、可用工具与仓库信息 |
| `conversations` / `activeId` | 当前账号历史列表 / 当前会话；新建只清空 ID，首次发送自动建库记录 |
| `messages` | 用户和助手文本；发送时负数临时 ID 占位，完成后从详情替换 |
| `actions` | 持久化动作卡片，既可由 SSE 加入，也可从详情恢复 |
| `tools` | 仅本轮工具进度，按工具调用 ID 更新，actionId 关联预览卡 |
| `sending` / `streamController` | 防重入和浏览器中止；不代表服务端事务状态 |
| `streamNotice` / `streamStatus` / `streamError` | 模式提示 / 当前进度 / 生成错误 |
| `processingActionId` | 正在确认或取消的动作 |
| `renderMarkdown` | 先转义模型文字，再生成有限标签，供 `v-html` 展示 |

`send` 的 `finished` 只在收到 `done` 时置真；流关闭不等于成功。HTTP 401 在 fetch 路径由页面重置登录并跳转，普通 JSON 接口的错误由 Axios 拦截器处理。`stop` 只 abort 连接，不保证服务端工具立即停止。输入法合成期间 Enter 不发消息，Shift+Enter 换行。

## 权限如何形成闭环

页面路由声明 `agent:use`；实际 API 以 `get_principal` 为准，它用 JWT 向 Express `/auth/profile` 查询当前身份，要求 `agent:use`。工具定义按业务权限过滤；`execute_tool` 再检查一次，防止调用未暴露工具。确认动作再次检查当前权限，最终 Express 用同一用户 JWT 再查账号和角色授权。

当前创建角色与替换角色权限都复用 `system:role:list`，与 Express 实现一致，不能按权限名称自行推断它们只允许读取。模型提示词只是行为引导，服务端代码才负责强制边界。

## 现有边界与后续建议

模型上下文现在使用 `list_messages(..., recent=True)`：先按 ID 倒序选取最近 N 条，再恢复时间顺序。两个编排分支共用这一窗口；当前用户消息位于窗口末尾，LangChain 在独立传入当前问题前将其从历史中去重。会话详情不传 `recent`，保持原有读取范围。

下表列出仍然存在的行为边界与后续建议。

| 现状 | 接手影响 | 可讨论的后续改动 |
| --- | --- | --- |
| 模型读取最近 N 条，默认 20 条；详情仍默认读取最早 100 条 | 模型只保留有限上下文；超过 100 条的会话详情仍不能完整展示 | 详情分页或加载更多 |
| 确认与取消由 MySQL 连接级命名锁互斥 | 可阻止正常持锁期间的并发执行；连接丢失或进程崩溃后锁释放，不能据此推断跨服务恰好执行一次 | 业务幂等键、执行结果对账与恢复策略 |
| Express 写入和 Agent 状态更新分开提交 | 业务成功但状态保存失败时，页面可能误认为未执行；盲目重试有风险 | 设计跨服务结果对账与补偿流程 |
| `self.active` 为单进程集合 | 多 worker 无法共同防止同会话并发生成 | 共享锁或数据库约束 |
| 最终答案生成完才发送 delta | 看起来逐字输出，但不能缩短模型首字等待 | 转发模型文本流并处理落库、中断语义 |
| 前端可发送任意字符串 trace ID；mock 只识别 UUID | 并非粘贴任意 trace ID 都能触发规则诊断 | 更明确的输入格式或专用诊断入口 |
| 工具记录单独存表，详情不返回 | 刷新后没有上次工具步骤和原始证据列表 | 按权限展示历史工具证据 |
| 审计在 Express 响应后异步写入 | 成功回复不保证审计最终写入成功；动作成功提示的审计措辞强于实际保证 | 加强审计可靠性或调整提示文案 |

以上属于可选后续工作，需要单独确定范围与验收标准。
