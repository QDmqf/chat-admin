# 从零重建智能助手的分步开发手册

这份手册带你在一个独立练习项目中，重新开发 ChatAdmin 的智能助手前后端。适合没有 Python 基础、希望通过实际编码理解项目的开发者。每步先做一个看得见、能检查的功能，再进入下一步。

**开发范围：复用现有 Vue 管理台、Express 登录及业务接口，在此基础上从空目录搭建 Python Agent，并重新实现助手页面。** 订单、用户、角色等管理系统本身不从零重写。最终目标与当前助手一致：会话、业务查询、日志诊断、远程代码、真实模型、写前预览、人工确认和并发保护。

本文是操作手册，示例命令供你在练习副本执行；本次整理没有替你创建副本、初始化数据库或生成业务数据。路径和终端命令按本项目的 macOS/Linux 环境编写。

## 如何使用这份手册

每一步都按“功能目标 → 文件 → 动手操作 → 检查方式 → 完成标准 → 常见问题”执行。没有达到完成标准，先定位当前步骤，不继续堆后面的功能。建议完成一步就记录一次运行结果并提交练习项目代码。

代码块分为两类：标注“完整示例”的可以在指定阶段放进对应新文件；标注“实现顺序”“接口约定”的用于指导你编码，并非已经完成的整套代码。阶段性示例会被后续步骤替换，尤其是临时 JSON 聊天接口；不要把所有示例堆在同一文件。

不熟悉语法时查 [Python 阅读入门](python-reading.md)；想对照最终实现时查 [源码逐段讲解](backend-walkthrough.md)。先自己实现当前步骤，再读原项目同名函数，会更容易判断每行代码的用途。

## 开发路线和阶段成果

| 阶段 | 步骤 | 做完后能看到什么 |
| --- | --- | --- |
| 一 跑通基础框架 | 1 至 6 | Vue 页面能调用自己的 Python 健康接口 |
| 二 让会话有身份有记录 | 7 至 10 | 登录用户能新建、切换和删除自己的会话 |
| 三 跑通一轮对话 | 11 至 13 | 发问题、保存消息、接收事件、刷新恢复 |
| 四 让助手真正查询业务 | 14 至 18 | 规则规划器调用受权限约束的业务和代码工具 |
| 五 接上真实模型 | 19 | 模型自主选工具，页面继续使用原事件协议 |
| 六 安全完成业务写入 | 20 至 24 | 预览、确认、取消、并发防重、角色写入和交付验证 |

```mermaid
flowchart TD
    A[空 Python 服务能启动] --> B[前端能调用健康接口]
    B --> C[当前身份与个人会话]
    C --> D[固定回答与消息存储]
    D --> E[SSE 对话事件]
    E --> F[一个真实订单查询工具]
    F --> G[工具目录与规则规划器]
    G --> H[其他查询和远程代码]
    H --> I[真实模型选择工具]
    I --> J[写操作只生成预览]
    J --> K[共享锁内确认或取消]
    K --> L[更多写能力与最终验收]
```

## 第 1 步 准备独立练习项目

**功能目标：** 建立可重新编码的工作目录，保留原项目作为参考；练习项目拥有 Vue/Express 基础，但没有已经写好的助手模块。

**涉及文件：** 新练习项目的根配置、`src/`、`public/`、`server/`、空的 `agent-service/app/`。

**动手操作：** 先在原 `chat-admin` 根目录执行以下命令。目标目录应是尚未存在的 `../chat-admin-learning`；已存在时换一个新名字，避免混入旧文件。

```bash
# 在原项目 chat-admin 根目录执行
mkdir ../chat-admin-learning
cp package.json package-lock.json index.html vite.config.ts tsconfig.json tsconfig.app.json .gitignore ../chat-admin-learning/
mkdir -p ../chat-admin-learning/src ../chat-admin-learning/server
# 复用管理台基础，排除要亲自重写的助手页面/API/类型
rsync -a --exclude '/views/agent/' --exclude '/api/agent.ts' --exclude '/types/agent.ts' src/ ../chat-admin-learning/src/
rsync -a public/ ../chat-admin-learning/public/
# 不复制数据库凭据和已安装依赖
rsync -a --exclude node_modules --exclude .env server/ ../chat-admin-learning/server/
mkdir -p ../chat-admin-learning/agent-service/app ../chat-admin-learning/src/views/agent
cp agent-service/requirements.txt ../chat-admin-learning/agent-service/
cd ../chat-admin-learning
```

现有路由已经引用助手页面，所以马上创建一个完整占位页 `src/views/agent/index.vue`：

```vue
<script setup lang="ts">
defineOptions({ name: 'AgentAssistant' })
</script>

<template>
  <section>
    <h1>我的智能助手</h1>
    <p>先搭建服务，再逐步接入对话。</p>
  </section>
</template>
```

新建 `.env.development`，填写：

```dotenv
VITE_USE_MOCK=false
VITE_API_BASE_URL=/api
# 练习手册亲自重写本机后端，显式覆盖原项目现在默认的 Docker 入口
DEV_API_PROXY_TARGET=http://127.0.0.1:3000
DEV_AGENT_PROXY_TARGET=http://127.0.0.1:8000
```

**检查方式：** 目录中有占位页，没有旧的 `src/api/agent.ts`、`src/types/agent.ts` 和整套 Agent Python 实现。原项目的文件保持原样。

**完成标准：** 明确现在终端位于 `chat-admin-learning`，后续未特别说明的命令都在这里执行。

**常见问题：** 直接复制旧 Agent 会失去逐步练习的意义；保留 Node 业务接口则是本手册有意限定的基础范围。

## 第 2 步 启动练习数据库和 Express

**功能目标：** 先让已有登录和订单 API 工作，后续 Python 才有真实业务接口可调用。

**涉及文件：** 练习副本的 `server/docker-compose.yml`、`server/.env`。

**动手操作：** 用下面的完整开发示例替换练习副本的 compose 文件，使用独立容器、数据卷和 3307 端口：

```yaml
services:
  mysql:
    image: mysql:8.4
    container_name: chat-admin-learning-mysql
    environment:
      MYSQL_ROOT_PASSWORD: learning_root_only
      MYSQL_DATABASE: chat_admin
      MYSQL_USER: chat_admin
      MYSQL_PASSWORD: learning_dev_only
      TZ: Asia/Shanghai
    ports:
      - "3307:3306"
    volumes:
      - chat_admin_learning_data:/var/lib/mysql
    command:
      - --character-set-server=utf8mb4
      - --collation-server=utf8mb4_unicode_ci
      - --default-time-zone=+08:00
    healthcheck:
      test: ["CMD", "mysqladmin", "ping", "-h", "127.0.0.1", "-u", "chat_admin", "-plearning_dev_only"]
      interval: 5s
      timeout: 5s
      retries: 30
volumes:
  chat_admin_learning_data:
```

这些账号和密码仅为本地练习示例。复制 `server/.env.example` 为练习副本的 `server/.env`，设置：

```dotenv
PORT=3000
DB_HOST=127.0.0.1
DB_PORT=3307
DB_USER=chat_admin
DB_PASSWORD=learning_dev_only
DB_NAME=chat_admin
JWT_SECRET=在此填入生成的随机字符串
JWT_EXPIRES_IN=2h
JWT_REFRESH_EXPIRES_IN=7d
CORS_ORIGIN=http://localhost:5173,http://127.0.0.1:5173
TZ=Asia/Shanghai
```

用 `openssl rand -hex 32` 生成 JWT_SECRET 并填入，不要保留中文占位值。准备后执行：

```bash
npm ci
npm --prefix server ci
npm run db:up
docker compose -f server/docker-compose.yml ps
# 等 mysql 状态为 healthy 后，再初始化这个新的练习数据库
npm run server:db:init
npm run server:dev
```

**检查方式：** 另开终端请求业务健康接口：

```bash
curl http://127.0.0.1:3000/api/health
```

**完成标准：** health 返回数据库 up，能使用[项目 README](../../README.md)所列的本地演示账号登录并查看订单。前端运行 `npm run dev`；访问 `/agent` 能看到占位页。

**常见问题：** 原项目的 3000/5173 服务还在运行会冲突，先停止对应旧开发进程，或同步修改启动与代理端口。数据库必须指向 3307 的练习实例；Docker 首次初始化完成前不要反复重置。

## 第 3 步 准备 Python 环境

**功能目标：** 让练习项目有自己独立的 Python 解释器和依赖，不依赖系统里碰巧装过哪些包。

**涉及文件：** `agent-service/requirements.txt`、`agent-service/.venv/`、`agent-service/app/__init__.py`。

**动手操作：**

```bash
python3 --version
python3 -m venv agent-service/.venv
agent-service/.venv/bin/python -m pip install -r agent-service/requirements.txt
touch agent-service/app/__init__.py
agent-service/.venv/bin/python -m pip show fastapi uvicorn httpx aiomysql
```

依赖版本先沿用本仓库的固定清单，避免边学业务边处理升级差异。Python 版本要求及环境问题可对照 [Agent README](../../agent-service/README.md)。

**检查方式：** pip show 能显示依赖，编辑器选择 `agent-service/.venv/bin/python` 作为解释器。

**完成标准：** 明白 `.venv` 放运行环境，`app` 放自己写的源码；以后所有 Python 命令明确使用虚拟环境路径。

**常见问题：** 系统 pip 安装成功不代表虚拟环境可导入。先不用 LangChain，也不用填写模型 Key。

## 第 4 步 写第一个 Python HTTP 接口

**功能目标：** 浏览器请求一个 URL，Python 返回 JSON，建立最小后端框架。

**涉及文件：** `agent-service/app/main.py`。

**动手操作：** 放入以下完整的阶段示例：

```python
from fastapi import FastAPI

app = FastAPI(title="Learning Agent")

@app.get("/api/agent/health")
async def health():
    return {"status": "ok", "mode": "mock", "engine": "mock"}
```

在练习项目根目录启动：

```bash
agent-service/.venv/bin/python -m uvicorn app.main:app --app-dir agent-service --reload --port 8000
```

**检查方式：** 另开终端请求刚写的 Python 接口：

```bash
curl http://127.0.0.1:8000/api/agent/health
```

**完成标准：** 得到 `{status:ok, mode:mock, engine:mock}` 对应 JSON，修改返回文字后 reload 能生效。

**常见问题：** `app.main:app` 是“模块里的变量”，不是文件系统路径。此时不要导入还没创建的数据库、工具或编排器。

## 第 5 步 拆分路由和配置

**功能目标：** 避免把所有代码塞进 main.py；把“应用创建”“接口定义”“配置读取”分开。

**涉及文件：** `main.py`、新建 `api.py`、新建 `config.py`。

**动手操作：** 在 `api.py` 中定义 `router = APIRouter(prefix="/api/agent")`，把 health 从 app 装饰器迁移为 router 装饰器。在 main 中 `from .api import router` 并 `app.include_router(router)`，删除旧 health 定义，避免重复注册。

`config.py` 的完整起步示例：

```python
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[1]

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )
    express_api_base: str = "http://127.0.0.1:3000/api"
    request_timeout_seconds: float = 12.0
    llm_mode: str = "mock"
    db_host: str = "127.0.0.1"
    db_port: int = 3307
    db_user: str = "chat_admin"
    db_password: str = "learning_dev_only"
    db_name: str = "chat_admin"

settings = Settings()
```

创建练习副本 `agent-service/.env`，使 DB_* 与第 2 步相同，并显式设置 `LLM_MODE=mock`。后续需要模型和仓库配置时再添加字段。最终配置字段可对照原项目 [config.py](../../agent-service/app/config.py)。

**检查方式：** health 仍然可用，地址不变。改 `.env` 后重启 Agent，并检查设置生效，勿把含密码的整个 settings 打印到日志。

**完成标准：** 知道增加接口看 api，修改配置看 config，启动资源看 main。

**常见问题：** 相对导入 `.api` 要通过 uvicorn 的模块方式启动，不直接 `python app/main.py`。

## 第 6 步 让 Vue 页面调用 Python

**功能目标：** 不再只用 curl；在助手占位页里看到 Python 返回的数据。

**涉及文件：** `vite.config.ts`、`src/views/agent/index.vue`。

**动手操作：** 检查 proxy 中 `/api/agent` 指向 8000，并位于通用 `/api` 规则之前；业务 `/api` 指向 3000。占位页换成以下完整阶段示例：

```vue
<script setup lang="ts">
import { ref } from 'vue'
defineOptions({ name: 'AgentAssistant' })
const result = ref('尚未检查')
async function check() {
  try {
    const response = await fetch('/api/agent/health')
    if (!response.ok) throw new Error(`HTTP ${response.status}`)
    result.value = JSON.stringify(await response.json())
  } catch (error) {
    result.value = error instanceof Error ? error.message : '连接失败'
  }
}
</script>
<template>
  <section>
    <h1>我的智能助手</h1>
    <button @click="check">检查 Python 服务</button>
    <pre>{{ result }}</pre>
  </section>
</template>
```

**检查方式：** 打开 `/agent` 点击按钮，在浏览器 Network 看请求路径及返回。

**完成标准：** 页面能显示健康 JSON；停止 Agent 后点击能显示错误。阶段一完成。

**常见问题：** 访问 8000 成功、访问 5173 下同一路径失败，优先查 Vite 代理；修改代理后重启 Vite。此步的健康接口按设计不需要登录令牌。

## 第 7 步 复用登录身份并实现 meta

**功能目标：** Python 知道“谁在用助手”，让普通助手接口具备登录与入口权限检查。

**涉及文件：** 新建 `express_client.py`、`auth.py`、`api.py`、新建 `src/api/agent.ts` 与 `src/types/agent.ts`。

**动手操作：** 先写 ExpressClient 的 `_url`、`_request`、`profile` 和 `close`。这一步只需支持 profile，后面再加订单方法。

```text
_request(method, path, token, params/body, trace_id)
  拼接 EXPRESS_API_BASE 与 path
  添加 Authorization: Bearer token，必要时转发 X-Request-Id
  await httpx.AsyncClient.request(...)
  网络/超时/业务错误统一抛 UpstreamError
  成功返回 Express 的 data 字段
```

接着按 [auth.py](../../agent-service/app/auth.py) 的字段建立 AgentPrincipal，写 get_principal：取 Bearer → 调 `/auth/profile` → 整理 ID/权限 → 要求 agent:use → return 身份。不要在 Python 重新签发一套登录令牌。

api 增加 `/meta`，使用 `Depends(get_principal)`，先返回 mode、engine、model、user、空 tools、repo、maxToolRounds，字段与 [前端契约](../../src/types/agent.ts) 一致。页面通过已有 http 封装请求，自动带登录 JWT。

**检查方式：** 登录后在页面请求 meta；用不带 Authorization 的 curl 请求 meta 应为 401；用无 agent:use 的有效账号应为 403。health 仍公开。

**完成标准：** 页面能显示真实当前用户与模式；缺凭证时不会进入后续业务函数。

**常见问题：** `VITE_USE_MOCK=true` 会使用前端模拟登录令牌，不能交给真实 Express 验证；Depends 注入的 principal 不来自前端 JSON。

## 第 8 步 连接 MySQL 并创建助手表

**功能目标：** 让助手有独立于订单/角色表的持久化记录。

**涉及文件：** 新建 `agent-service/sql/schema.sql`、`app/db.py`，修改 `main.py`。

**动手操作：** 按原项目 [schema.sql](../../agent-service/sql/schema.sql) 建四张 Agent 表。DDL 属于字段契约，可直接复用后逐列阅读：

| 表 | 保存什么 | 以后在哪一步使用 |
| --- | --- | --- |
| agent_conversations | 会话归属与标题 | 第 9 步 |
| agent_messages | 用户/助手正文与元信息 | 第 13 步 |
| agent_tool_calls | 工具输入、结果、耗时 | 第 15 步 |
| agent_pending_actions | 预览参数及执行状态 | 第 20 步 |

实现 Database 的 connect、fetchone、fetchall、execute、close。连接池使用 DictCursor，SQL 返回字典；execute 返回 lastrowid 和 rowcount。用参数化 SQL 传值，不拼接用户输入。

在 main 的 lifespan 中启动前 `await db.connect()` 并执行建表，yield 后 finally 关闭 db 与 express；将 lifespan 传给 FastAPI。此时才导入并使用这些已经实现的对象。

**检查方式：** 启动 Agent，使用数据库客户端执行 `SHOW TABLES LIKE 'agent_%';`；重复启动不重复建表。故意写错练习 DB 端口，应明确启动失败。

**完成标准：** 四张表存在，没有改动订单/角色表。停止服务能走资源清理。

**常见问题：** 练习配置必须是 3307；`CREATE TABLE IF NOT EXISTS` 只是初始化，不会自动升级已有表的字段。

## 第 9 步 实现当前用户的会话接口

**功能目标：** 先独立实现“个人文件夹”一样的会话容器，还不涉及模型。

**涉及文件：** 新建 `store.py`，修改 `api.py`。

**动手操作：** 先写 conversation_record，将 SQL 列名和日期转换成前端字段。依次实现：

| 函数 | 输入 | 要执行的工作 | 输出 |
| --- | --- | --- | --- |
| create_conversation | user_id、title | INSERT 后按新增 ID 读回 | 会话对象 |
| get_conversation | conversation_id、user_id | 同时按两个条件查 | 会话或 None |
| list_conversations | user_id | 只查本人，最近更新时间优先 | 会话列表 |
| delete_conversation | conversation_id、user_id | 同时按两个条件删 | 是否删除成功 |

路由依次开放 GET/POST `/conversations`、GET/DELETE `/conversations/{id}`。每个接口依赖 get_principal；客户端只提交标题或会话 ID，不提交任意 user_id。详情此时可返回空 messages/actions。

**检查方式：** 在 FastAPI `/docs` 的 Authorize 中填写当前有效 Bearer 令牌，再创建/列出会话。换另一个账号读取前一个会话应 404。

**完成标准：** 刷新或重启后会话仍存在；跨账号不可访问。

**常见问题：** 仅 `WHERE id=%s` 不足以校验归属。可复用现有前端登录流程取令牌，不把开发用固定用户 ID 留在正式接口里。

## 第 10 步 在 Vue 展示与切换会话

**功能目标：** 用户可以操作自己刚实现的会话接口，形成第一个完整前后端功能。

**涉及文件：** `src/types/agent.ts`、`src/api/agent.ts`、页面。

**动手操作：** 先定义 AgentConversation 与 detail 类型，再封装 list/create/detail/delete API。页面先保留朴素布局即可：左侧列表、右侧标题和空消息区。

```text
挂载：并行加载 meta、会话列表
新建按钮：此阶段显式 POST 创建，拿 ID 后选择会话
点击会话：读取详情，设置 activeId，替换 messages/actions
删除按钮：确认后 DELETE，再刷新列表
```

前端这一步先显式建会话，方便看懂接口。第 13 步再改成与原项目一致的“新建只清空，首次发送自动建库记录”。

**检查方式：** 创建两段会话、切换、删除一段、刷新浏览器，检查结果一致。

**完成标准：** 页面状态来自后端，删除当前会话后能回到未选择状态。阶段二完成。

**常见问题：** 增删完成后只修改 DOM、未刷新数据源，会出现重刷后“又回来了”的错觉；所有 HTTP 错误都应有可见反馈。

## 第 11 步 做最简单的固定回答

**功能目标：** 先理解发送消息的请求/响应，不把模型、数据库消息和流式解析一起引入。

**涉及文件：** `api.py`、前端 API 与页面。

**动手操作：** 定义 ChatRequest，包含可选 conversationId 和必填 message。临时实现 POST `/chat`，先返回普通 JSON：

```text
收到 message → strip 检查非空 → 返回 {content: "收到你的问题：" + message}
```

接口保留 Depends 身份检查。前端输入框绑定 question；发送时添加一条用户消息，await HTTP，再添加助手回复。设置 sending 阻止重复点击，finally 恢复按钮状态。

**检查方式：** 输入一段中文，点击发送能看到原文和固定回复；空白不发送；接口失败能恢复按钮。

**完成标准：** 一问一答通了，但你知道它暂未存库、未查询业务、未接模型。

**常见问题：** 此步的 content 是临时接口形状，第 12 步整体替换为 SSE，不能让最终前端继续把聊天当普通 JSON 请求。

## 第 12 步 把固定回答改成 SSE 事件

**功能目标：** 学会一条请求里分多次发事件，前端边接收边显示。

**涉及文件：** `api.py`、`src/api/agent.ts`、页面 handleEvent。

**动手操作：** 删除第 11 步临时 JSON 的 chat 实现，改为 EventSourceResponse。以下是可放在 api.py 的完整阶段函数；依赖第 7 步已实现的身份函数：

```python
import asyncio
import json
from fastapi import Depends
from pydantic import BaseModel, Field
from sse_starlette.sse import EventSourceResponse
from .auth import get_principal

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=8000)

def event(name, data):
    return {"event": name, "data": json.dumps(data, ensure_ascii=False)}

@router.post("/chat")
async def chat(body: ChatRequest, principal=Depends(get_principal)):
    async def generate():
        text = "收到你的问题：" + body.message.strip()
        for piece in text:
            yield event("delta", {"content": piece})
            await asyncio.sleep(0.02)
        yield event("done", {"content": text})
    return EventSourceResponse(generate(), ping=15)
```

本段只演示事件，暂时不持久化；第 13 步恢复 conversationId 字段、空白校验并加入正式 session 等信息。

前端实现 streamAgentChat：fetch POST 带 JWT → response.body.getReader → TextDecoder → buffer → 按空行分事件 → JSON.parse data → onEvent。SSE 完整解析方法可对照 [前端 API](../../src/api/agent.ts)，先理解“网络分片不等于事件”，再移植。

页面先处理 delta 追加与 done 覆盖完整内容，停止用 `http.post` 等待聊天 JSON。

**检查方式：** 页面看到文本逐步出现。Network 中 response 为 text/event-stream，事件按空行分隔；强制中断后页面不永久处于 sending。

**完成标准：** 中文不乱码，多个事件与跨分片事件都能处理。

**常见问题：** fetch 不经过 Axios 拦截器，需自己携带 Authorization 并处理 HTTP 错误；原生 EventSource 不适合本项目的 POST 请求体和自定义认证头。

## 第 13 步 为聊天加入保存与恢复

**功能目标：** 从临时聊天升级为刷新后仍可继续的真实会话。

**涉及文件：** 新建 `orchestrator.py`，扩展 store、api、页面。

**动手操作：** 把 generate 的流程移到 AgentService.stream_chat。先只保留固定回答，但执行顺序改为：

```text
有会话 ID：验证当前用户归属；无 ID：创建当前用户会话
保存 user 消息 → 默认标题按首条问题生成 → session 返回 ID
读取最近 N 条历史 → 生成固定答案 → 保存 assistant 消息
发送 delta → 发送 done（完整 content、conversationId、messageId）
finally 释放当前进程的 active 会话标记
```

store 增加 message_record、add_message、touch_conversation、ensure_title_from_message、list_messages、conversation_detail。模型用途的历史查询必须这样实现：

```sql
SELECT * FROM agent_messages
 WHERE conversation_id = %s
 ORDER BY id DESC
 LIMIT %s;
```

再在 Python 中 `rows.reverse()`。详情用途保留原有默认范围；不要在长会话里始终把最早 20 条给模型。

前端改回最终规则：新建只清空选择，首次发送不传 conversationId；收到 session 更新 activeId，收到 done 后刷新详情，用正式 ID 替换临时消息。生成中禁止切换会话。

**检查方式：** 连续发消息超过 20 条，确认最新问题仍在上下文末尾；刷新可恢复消息；不同账号访问会话被拒绝。

**完成标准：** 一段会话的消息、标题、归属和生命周期完整。阶段三完成。

**常见问题：** 浏览器停止连接不代表消息已回滚。先存答案再发分片时，停止后数据库可能已存在完整答复，这与原项目一致。

## 第 14 步 写一个真实订单查询函数

**功能目标：** 让助手第一次拿到业务数据；先不让模型决定工具。

**涉及文件：** express_client、准备新建 tools.py、orchestrator。

**动手操作：** ExpressClient 增加 list_orders，调用现有 GET `/business/orders`。查询参数示例 `status=pending`、`pageSize=6`；复用 `_request`，不在 Python 查订单表。

写 `search_orders(args, ctx)`：从 args 取 keyword/status/pageSize → await ExpressClient → 返回 `{total, orders}`。ctx 先用简单数据对象携带 principal、conversation_id、trace_id。

暂时在固定回答流程里，对于明确的订单演示请求直接调用该函数，把得到的数据组织成订单号、客户、金额列表；这段硬编码分发在第 16 步替换。

**检查方式：** 页面结果与订单管理页筛选待支付后的记录一致；停掉 Express 后得到错误，不显示编造的订单。

**完成标准：** 从浏览器到 Python 再到 Express 的真实只读链路通了，令牌和追踪 ID 被转发。

**常见问题：** 别用管理员固定 token 替代当前用户；业务接口返回 total 大于当前数组长度是正常分页行为。

## 第 15 步 建立统一工具目录

**功能目标：** 将“调用某个函数”变成可扩展、可校验、可展示进度的工具机制。

**涉及文件：** tools.py、store、orchestrator、前端类型与进度列表。

**动手操作：** 建立 ToolContext 和 Tool。每个工具包含下列内容：

| 字段 | 订单工具例子 | 作用 |
| --- | --- | --- |
| name | search_orders | 稳定的程序标识 |
| description | 按条件查询订单 | 让模型知道何时用它 |
| parameters | status/pageSize 等 JSON Schema | 说明参数结构 |
| permission | business:order:list | 服务端授权 |
| handler | search_orders 函数引用 | 真正执行的代码 |
| kind | read | 区分查询与写预览 |

实现 tool_definitions 按身份过滤；实现 execute_tool 按 name 找工具并再次校验权限、字典参数，再 await handler。此时 TOOLS 先注册一个订单工具就够了。

编排器在执行前发送 tool_start，执行后保存 add_tool_call 并发送 tool_result，含工具调用 ID、成功/失败、耗时与摘要；页面按 ID 更新同一条进度。

**检查方式：** 有订单权限可执行；无业务权限工具不出现在 meta，猜工具名称直接调用也被 execute_tool 拒绝。出现一次开始和对应结束事件。

**完成标准：** 新能力能通过注册项接入，身份与业务参数分开，工具运行留痕。

**常见问题：** schema 是输入说明，不是完整的业务校验；不要因模型说参数合法就略过后端检查。

## 第 16 步 让规则规划器选择工具

**功能目标：** 把第 14 步写死的分发替换成可追踪的“规划 → 执行 → 结果 → 回答”循环。

**涉及文件：** 新建 llm.py，扩展 orchestrator。

**动手操作：** 先定义 ToolCall（id/name/arguments）和 Completion（content/tool_calls）。写最小规则：问题含“订单”就选择 search_orders，含“待支付”则 status=pending；其余返回帮助文字。

```text
complete(messages, tools)
  本轮已有 tool 消息 → 根据最后结果生成中文摘要
  否则找末尾 user 问题 → 按关键词生成 ToolCall 或直接回答

stream_chat
  将 system 与最近历史放进 messages
  循环 complete，限制最大轮数
  无工具调用 → 取 content 结束
  有工具调用 → 解析 JSON → execute_tool → 将结果追加为 role=tool
  继续 complete，直到有最终答案或达上限
```

arguments 在 ToolCall 中为 JSON 文本，执行前 loads 还原字典；错误结果也要回到上下文，让摘要明确失败。

**检查方式：** 同一会话第一次问订单、后面问帮助，回复跟随最新问题，不重复执行旧问题。达到轮数上限能停止，工具失败不会显示“创建成功”等无关话术。

**完成标准：** mock 模式有一个完整工具循环，不用模型 Key，也不再在页面写业务分发。

**常见问题：** 关键词规则不等同通用理解，不要求它完成任意复杂提问；不要把模型 API 接入问题混到这里排查。

## 第 17 步 扩展其他只读业务工具

**功能目标：** 沿着已通的订单查询方式，逐个接入日志、用户、角色和权限。

**涉及文件：** express_client、tools、llm 的规则与摘要、工具显示名称。

**动手操作：** 按以下顺序实现，每完成一组就检查一次，不一次性加完：

1. get_order：传 orderId 读取详情。
2. search_error_logs/search_operation_logs/search_login_logs：各自映射现有日志接口，精简字段和堆栈。
3. diagnose_trace：输入同一 traceId，查错误与操作日志，合并证据。
4. search_users/get_user：查询列表及详情。
5. list_roles/get_permissions：读角色和有效权限树。

每个工具补齐名称、参数、权限、handler、返回结构和可见摘要。注册表可用 [接口工具对照](contracts.md#十五个工具) 核对；自然语言规则只覆盖明确场景，单个 handler 可独立验证其他参数。

**检查方式：** 结果与业务页面/接口一致；非法 ID、空结果、无权限都有明确表现。诊断用已有日志 trace，区分“被诊断请求 ID”和“当前查询请求 ID”。

**完成标准：** 共有十个业务只读工具，权限分别对应订单、日志、用户和角色。

**常见问题：** mock 的 UUID 提取不覆盖所有自定义 trace 字符串；总数与本次展示数不要混用。

## 第 18 步 加入远程代码检索

**功能目标：** 助手能查项目实现，并返回可核对的路径、行号与代码片段。

**涉及文件：** 新建 repo_search.py，扩展 config、tools 和规则分发。

**动手操作：** 先做最小 archive 路径，再加缓存和 git 兜底：

```text
固定 GitHub 仓库/分支配置
ensure_repo：有缓存且未过期就使用，否则下载快照
下载到临时目录，过滤路径/大小/文件类型，成功后替换缓存
search_code：拆关键词，OR 文本匹配，返回路径/行号/片段
read_file：只接收缓存内相对路径，返回限制行数的正文
```

注册 search_repo_code 与 read_repo_file，权限为 agent:use。缓存默认在 Agent 目录，TTL 默认 300 秒，读取默认 120 行/最多 400 行。最后再按原项目补同进程刷新锁、git fallback、stale/warning 元信息。

**检查方式：** 查 order 能返回远程文件；按返回路径读附近行可找到内容；`../` 非法路径被拒绝；断网时明确失败或注明旧缓存。

**完成标准：** 十二个只读工具齐备，代码来源是远程缓存而非宿主机工作区。阶段四完成。

**常见问题：** 只修改本地文件不会出现在远程搜索中；TTL 是访问时检查，不代表后台每隔一段时间必然刷新。

## 第 19 步 接入真实模型与 LangChain

**功能目标：** 用模型代替关键词规则决定工具和参数，保持工具、权限、前端事件不变。

**涉及文件：** 新建 langchain_agent.py，扩展 config、llm 提示词与 orchestrator 分流。

**动手操作：** 先让模型用同一个订单工具，再扩展其他工具。按以下顺序写：

1. config 增加 Key、base_url、model、实际模式计算；无 Key 时保持 mock。
2. 将身份、证据规则、写前确认范围写入 SYSTEM_PROMPT。
3. `_build_tools` 将权限过滤后的定义包装成 StructuredTool，内部仍调用 execute_tool；不要另建一套不校验权限的 handler。
4. `_history_messages` 将 user/assistant 转成框架消息，去掉历史末尾已保存的当前输入，再以 input 单独传入。
5. 创建提示模板、create_tool_calling_agent 与 AgentExecutor，设置迭代上限。
6. 消费 astream_events，将模型/工具事件转成已有 thinking/tool_start/tool_result 等协议。
7. 取最终文本，保存后发送 delta/done；发生模型错误明确返回 error。

字段和包装可对照 [LangChain 源码讲解](backend-walkthrough.md#第五步-真实模型分支逐段读)。在 `.env` 配置模型 Key 后重启 Agent；不把 Key 交给浏览器。

**检查方式：** health/meta 的 mode=deepseek、engine=langchain；尝试不同表达的订单问题，观察真实工具调用；移除 Key/显式 mock 后规则分支仍可用。

**完成标准：** 两条编排分支共享一套工具、一套权限和同一前端协议。阶段五完成。

**常见问题：** 工具闭包要绑定当次 name，避免全部指向最后一个工具；项目当前答案仍是完成后切片显示，不把“看起来逐字输出”误认为实时 token 转发。

## 第 20 步 只实现创建订单预览

**功能目标：** 让助手能准备写操作，但暂时没有正式执行入口，先验证参数和展示是否可靠。

**涉及文件：** store 的 create/get/list_actions、tools 的 preview_create_order、前端动作类型与卡片。

**动手操作：** 编写字段校验：客户、手机号、产品、正金额、状态/支付方式/渠道枚举。通过后组装 payload 与 preview，调用 create_action 保存 pending。

注册为 kind=write，权限为 business:order:add；其 handler 只能生成预览。编排器识别 `pending_confirmation` 后发送 action_preview，前端渲染标题、字段和“待确认”状态。

```text
用户提需求 → 规则或模型选择 preview_create_order
校验参数 → INSERT agent_pending_actions
返回 action → 前端展示
此时没有 POST /business/orders
```

**检查方式：** 记录练习订单数量，生成预览后数量不变。刷新详情能恢复卡片；手机号或金额错误时不产生可执行预览。

**完成标准：** 动作数据中 payload/preview/状态分开，工具进度 pending_confirmation 与数据库 pending 不混用。确认按钮这一步保持未接入或禁用。

**常见问题：** 不为了展示“成功”而在 preview handler 中偷偷写订单；这是接手时必须守住的业务边界。

## 第 21 步 实现共享锁内确认和取消

**功能目标：** 用户确认后才创建真实订单，同时防止连点或多进程并发重复执行。

**涉及文件：** db.named_lock、新建 actions.py、tools.execute_pending_action、动作 API、前端确认按钮。

**动手操作：** **先完成锁，再开放确认接口**，按下列顺序写：

1. db.named_lock 用独立 MySQL 短连接执行 GET_LOCK(name,0)，finally 用原连接释放并关闭。锁键加入库名、用户 ID、动作 ID，哈希控制长度；不占业务池连接等待另一条池内连接。
2. actions._action_lock 将未拿到锁转换成 ToolError“该操作正在处理中，请稍后刷新状态”。
3. confirm_action 在锁内 get_action 校验归属/状态；confirmed 原样返回；pending 才继续。
4. execute_pending_action 再核验类型对应权限，用数据库 payload 调 Express POST 创建订单；上游失败保存 failed，成功保存 confirmed/result。
5. confirm_action 保存助手结果提示，然后释放锁。
6. cancel_action 使用同一锁，只允许 pending，更新 cancelled 并追加提示，不调用业务写 API。
7. api 新增 confirm/cancel 路径，ToolError 转 HTTP 400；前端确认弹窗后发请求，再刷新详情和列表。

锁的读写范围与测试可对照 [actions.py](../../agent-service/app/actions.py)、[db.py](../../agent-service/app/db.py) 与 [竞争回归测试](../../agent-service/tests/test_actions.py)。确认接口只收动作 ID，不接收前端重新提交的订单字段。

**检查方式：** 在练习数据库执行一笔测试订单；同时确认同一 action，只允许一次业务调用；确认执行中取消应提示处理中；先取消后确认应被拒绝；已成功重复确认不新增订单或成功消息。

**完成标准：** 单进程和连接同一 MySQL 的多进程都互斥；异常、取消任务及释放失败时连接得到关闭。不需要新增 executing 数据库枚举。

**常见问题：** Python asyncio.Lock 只管单进程；GET_LOCK 属于连接，不能换连接 RELEASE_LOCK。锁也不提供跨服务事务，业务已成功但状态保存失败时必须先对账，不能盲目重试。

## 第 22 步 增加角色创建和权限调整

**功能目标：** 复用已经验证的预览/确认骨架扩展写能力，而不是再写一套执行流程。

**涉及文件：** tools、express_client、actions 成功提示、前端 AgentActionType 与卡片。

**动手操作：**

1. preview_create_role 校验名称、code、说明、颜色；读取已有角色和权限树，构造待创建角色预览。
2. preview_set_role_permissions 校验 roleId、有效权限码，禁止改 admin，展示当前权限与替换后的完整列表。
3. 注册两项写预览，沿用现有 system:role:list 权限。
4. execute_pending_action 按类型调用 Express create_role/set_role_permissions；仍处于第 21 步同一锁内。
5. 补齐前端类型、状态文案和动作执行后的结果说明。

**检查方式：** 在练习库创建测试角色；重复 code 被拒绝；非法权限码和修改 admin 被拒绝；取消不写业务；空权限列表按全量替换语义检查。

**完成标准：** 十五个工具齐备，三种写动作共用人工确认和锁机制。

**常见问题：** “设置权限”在这里是替换，不是追加；客户端方法存在不代表允许模型直接调用该写方法。

## 第 23 步 补齐页面状态与中断处理

**功能目标：** 让功能在失败、停止、切换和刷新时仍然可理解，避免只在顺利场景中能用。

**涉及文件：** Vue 页面、streamAgentChat、前端类型。

**动手操作：** 按以下清单逐项补齐，并在两种编排模式都检查：

| 需要处理的情况 | 页面应怎么做 |
| --- | --- |
| 发送中 | 禁用重复发送和切换会话，保留停止按钮 |
| 无输入或输入法选词 | 不误发；Shift+Enter 换行 |
| 会话/消息为空 | 显示引导，不显示永久加载 |
| HTTP 401 | 清登录态并跳回登录 |
| SSE error | 显示错误；不要只依赖 HTTP 状态 |
| done | 用完整答案覆盖、再刷新正式记录 |
| 用户停止 | abort 连接并清 sending；不宣称已回滚服务端工作 |
| 动作请求失败/处理中 | 展示 detail，允许用户刷新核对真实状态 |
| 展示模型文本 | 先转义原始 HTML，再渲染支持的 Markdown |
| 离开页面 | 关闭当前流，避免残留事件修改界面 |

先完成朴素列表、消息、进度和卡片，最后再调整三栏布局、图标与主题样式。

**检查方式：** 断开服务、清除令牌、快速点击、停止后刷新、跨账号访问，逐项检查状态能否恢复。

**完成标准：** 没有无限 loading，没有旧会话事件串到另一会话，也没有直接将模型原始 HTML 注入页面。

**常见问题：** 工具时间线是当前页面临时状态，动作和消息才从详情恢复；不要把三类数组当成同一份数据。

## 第 24 步 回归验证并整理交接

**功能目标：** 证明亲手重建的功能可用，并留下一份下一位开发者也能复现的记录。

**涉及文件：** `agent-service/tests/`、配置示例、README 与操作记录。

**动手操作：** 编写或按最终接口适配原项目的三组测试，不只测成功路径：

| 测试组 | 应覆盖什么 | 是否需要真实服务 |
| --- | --- | --- |
| 历史窗口 | 超过 20 条、时间顺序、当前问题去重、账号会话范围 | 可用内存 SQL |
| 动作竞争 | 两次确认、确认/取消竞争、失败、权限、锁释放 | 可用锁服务器替身与模拟业务接口 |
| MySQL 锁 | 跨进程互斥、取消释放、多动作独立连接 | 练习 MySQL，仅临时命名锁 |

测试结构参考 [history](../../agent-service/tests/test_history.py)、[actions](../../agent-service/tests/test_actions.py)、[MySQL locks](../../agent-service/tests/test_mysql_locks.py)。练习文件名/函数名与原项目不同时，按当前实现调整测试导入；不能用复制后跳过错误来代替验证。

在练习根目录运行：

```bash
npm run type-check
npm run build
PYTHONPATH=agent-service agent-service/.venv/bin/python -m unittest discover -s agent-service/tests -v
PYTHONPATH=agent-service AGENT_TEST_MYSQL_LOCKS=1 agent-service/.venv/bin/python -m unittest discover -s agent-service/tests -p test_mysql_locks.py -v
PYTHONPYCACHEPREFIX=/tmp/chat-admin-learning-pycache agent-service/.venv/bin/python -m compileall -q agent-service/app
```

**检查方式：** 上述检查全部通过后，再按 [功能验收清单](development.md#最小手动验收) 联调一次。真实写入只在练习库使用测试订单/角色。

**完成标准：** 留下依赖版本、启动顺序、环境变量示例、当前接口、测试命令、手动验收结果和已知边界。框架、十五个工具、会话及人工确认全部串通，阶段六完成。

**常见问题：** 单元测试通过不等于真实模型工具选择已验证；健康检查成功不等于 Express、GitHub 和模型都可达；所有验证都要区分实际已执行与建议以后执行。

## 每一步的完成记录

在练习项目 README 中记录下列内容，每次只填当前完成的一步：

```text
本次完成：第几步，解决哪个用户需求
修改文件：列出文件与主要函数
运行方式：实际执行的命令
观察结果：接口/页面返回什么
失败场景：检查了哪一项，结果是什么
遗留问题：有没有影响进入下一步的阻碍
```

建议在练习仓库每完成一个可检查的步骤提交一次；提交前不包含 `.env`、虚拟环境、node_modules 和数据库数据目录。回看每次提交应能解释“这一版比上一版多了哪项能力”。

## 练习结束后应能独立回答的问题

- 为什么 Agent 调 Express，而不是直接写订单表？
- 一条问题从 Vue 到模型、工具和数据库，依次经过哪些函数？
- 普通 JSON 请求和 SSE 请求分别在哪里处理错误？
- 为什么最近历史先倒序查询再反转，当前输入为什么还需去重？
- 工具参数、用户身份、动作 payload 和展示 preview 分别来自哪里？
- 预览为什么不代表业务已成功，确认为什么必须再次检查权限？
- 同一动作确认与取消如何互斥，锁为什么用独立连接？
- 停止聊天、取消动作、删除会话为什么不会自动撤销业务写入？

能结合自己写的函数回答这些问题，就已经从“能运行项目”进入“能定位问题并维护功能”的阶段。
