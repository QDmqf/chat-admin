# 从零重建智能助手的分步开发手册

这份手册带你在一个独立练习项目中，重新开发 ChatAdmin 的智能助手前后端。适合没有 Python 基础、希望通过实际编码理解项目的开发者。每步先做一个看得见、能检查的功能，再进入下一步。

**开发范围：复用现有 Vue 管理台、Express 登录及业务接口，在此基础上从空目录搭建 Python Agent，并重新实现助手页面。** 订单、用户、角色等管理系统本身不从零重写。最终目标与当前助手一致：会话、业务查询、日志诊断、远程代码、真实模型、写前预览、人工确认和并发保护。

本文包含二十四步开发和十二步部署。示例命令供你在练习副本执行；本次文档更新没有替你创建副本、初始化数据库或调整正在运行的服务。路径和终端命令按本项目的 macOS/Linux 环境编写。

## 如何使用这份手册

先选定路径，避免把“开发练习”和“正在使用的项目”混起来：

| 路径 | 使用场景 | 入口和数据 |
| --- | --- | --- |
| 亲手重写 | 从第 1 步开始，本机运行练习 Express/Python | 应用 3000/8000，练习 MySQL 主机 3307 |
| 运行已有项目 | 已有源码，只需使用 Docker | 原项目入口 8080，新栈独立数据库 |
| 部署练习成果 | 完成前二十四步，按第 25 至 36 步容器化 | 示例入口 8082，独立项目/镜像/卷 |
| 本地改 Vue，使用已部署后端 | 第 32 步 | Vite 5173 代理到所选 8080 或 8082 |

所有代码示例都有所处阶段。示例函数引用的 db、router、principal 必须先按前序步骤实现，不应靠删除引用或固定假数据来通过检查。部署部分明确列出可复用的配置文件，但不要求把原项目完成的业务实现拷回练习项目。

每一步都按“功能目标 → 文件 → 动手操作 → 检查方式 → 完成标准 → 常见问题”执行。没有达到完成标准，先定位当前步骤，不继续堆后面的功能。建议完成一步就记录一次运行结果并提交练习项目代码。

代码块分为三类：标注“完整示例”的可以在指定阶段放进对应新文件；标注“实现顺序”“接口约定”的用于指导你编码，并非已经完成的整套代码；配置修改与部署脚本只在写明的练习目录和对应阶段运行。阶段性示例会被后续步骤替换，尤其是临时 JSON 聊天接口；不要把所有示例堆在同一文件。

不熟悉语法时查 [Python 阅读入门](python-reading.md)；想对照最终实现时查 [源码逐段讲解](backend-walkthrough.md)。先自己实现当前步骤，再读原项目同名函数，会更容易判断每行代码的用途。

开始前，先理解本文命令的读法：`npm run xxx` 调用 package.json 中的脚本；`python3 文件名.py` 执行一个 Python 文件；`python -m 模块名` 用指定解释器运行已安装模块；`curl URL` 向接口发请求；`Ctrl+C` 停止当前终端前台任务。代码块第一行如果是 `from`、`import` 或 `class`，通常是要保存到 Python 文件的代码，不是 shell 命令。

准备 Node/npm、Python 和 Docker Desktop，并确认 Docker 已启动。Node 与 Python 版本遵循仓库 README 和依赖要求，部署镜像版本以 Dockerfile 为准。安装失败先处理当前工具，再进入业务编码；不要同时升级框架和重写助手。

## 步骤导航

### 开发部分

- [第 1 步 准备独立练习项目](#第-1-步-准备独立练习项目)
- [第 2 步 启动练习数据库和 Express](#第-2-步-启动练习数据库和-express)
- [第 3 步 准备 Python 环境](#第-3-步-准备-python-环境)
- [第 4 步 写第一个 Python HTTP 接口](#第-4-步-写第一个-python-http-接口)
- [第 5 步 拆分路由和配置](#第-5-步-拆分路由和配置)
- [第 6 步 让 Vue 页面调用 Python](#第-6-步-让-vue-页面调用-python)
- [第 7 步 复用登录身份并实现 meta](#第-7-步-复用登录身份并实现-meta)
- [第 8 步 连接 MySQL 并创建助手表](#第-8-步-连接-mysql-并创建助手表)
- [第 9 步 实现当前用户的会话接口](#第-9-步-实现当前用户的会话接口)
- [第 10 步 在 Vue 展示与切换会话](#第-10-步-在-vue-展示与切换会话)
- [第 11 步 做最简单的固定回答](#第-11-步-做最简单的固定回答)
- [第 12 步 把固定回答改成 SSE 事件](#第-12-步-把固定回答改成-sse-事件)
- [第 13 步 为聊天加入保存与恢复](#第-13-步-为聊天加入保存与恢复)
- [第 14 步 写一个真实订单查询函数](#第-14-步-写一个真实订单查询函数)
- [第 15 步 建立统一工具目录](#第-15-步-建立统一工具目录)
- [第 16 步 让规则规划器选择工具](#第-16-步-让规则规划器选择工具)
- [第 17 步 扩展其他只读业务工具](#第-17-步-扩展其他只读业务工具)
- [第 18 步 加入远程代码检索](#第-18-步-加入远程代码检索)
- [第 19 步 接入真实模型与 LangChain](#第-19-步-接入真实模型与-langchain)
- [第 20 步 只实现创建订单预览](#第-20-步-只实现创建订单预览)
- [第 21 步 实现共享锁内确认和取消](#第-21-步-实现共享锁内确认和取消)
- [第 22 步 增加角色创建和权限调整](#第-22-步-增加角色创建和权限调整)
- [第 23 步 补齐页面状态与中断处理](#第-23-步-补齐页面状态与中断处理)
- [第 24 步 回归验证并整理交接](#第-24-步-回归验证并整理交接)

### 部署部分

- [第 25 步 整理可部署的代码与配置](#第-25-步-整理可部署的代码与配置)
- [第 26 步 准备镜像与 Compose 文件](#第-26-步-准备镜像与-compose-文件)
- [第 27 步 生成部署环境配置](#第-27-步-生成部署环境配置)
- [第 28 步 构建三个镜像](#第-28-步-构建三个镜像)
- [第 29 步 检查网络 卷和启动依赖](#第-29-步-检查网络-卷和启动依赖)
- [第 30 步 首次启动并完成初始化](#第-30-步-首次启动并完成初始化)
- [第 31 步 验证部署页面和完整只读链路](#第-31-步-验证部署页面和完整只读链路)
- [第 32 步 开发前端连接部署后端](#第-32-步-开发前端连接部署后端)
- [第 33 步 部署真实模型配置](#第-33-步-部署真实模型配置)
- [第 34 步 发布更新与准备回滚](#第-34-步-发布更新与准备回滚)
- [第 35 步 备份并在独立环境恢复验证](#第-35-步-备份并在独立环境恢复验证)
- [第 36 步 故障排查和部署交接](#第-36-步-故障排查和部署交接)

## 开发路线和阶段成果

| 阶段 | 步骤 | 做完后能看到什么 |
| --- | --- | --- |
| 一 跑通基础框架 | 1 至 6 | Vue 页面能调用自己的 Python 健康接口 |
| 二 让会话有身份有记录 | 7 至 10 | 登录用户能新建、切换和删除自己的会话 |
| 三 跑通一轮对话 | 11 至 13 | 发问题、保存消息、接收事件、刷新恢复 |
| 四 让助手真正查询业务 | 14 至 18 | 规则规划器调用受权限约束的业务和代码工具 |
| 五 接上真实模型 | 19 | 模型自主选工具，页面继续使用原事件协议 |
| 六 安全完成业务写入 | 20 至 24 | 预览、确认、取消、并发防重、角色写入和交付验证 |
| 七 准备可部署产物 | 25 至 28 | 独立部署标识、配置、镜像与代理 |
| 八 启动和接入部署 | 29 至 32 | Compose 启动、初始化、浏览器验收、开发连接新服务 |
| 九 更新和维护部署 | 33 至 36 | 模型配置、更新回滚、备份恢复和交接 |

```mermaid
flowchart TD
    A[空 Python 服务能启动] --> B[前端能调用健康接口]
    B --> C[当前身份与个人会话]
    C --> D[固定回答]
    D --> E[SSE 对话事件]
    E --> S[消息保存与刷新恢复]
    S --> F[一个真实订单查询工具]
    F --> G[工具目录与规则规划器]
    G --> H[其他查询和远程代码]
    H --> I[真实模型选择工具]
    I --> J[写操作只生成预览]
    J --> K[共享锁内确认或取消]
    K --> L[更多写能力与最终验收]
    L --> P[独立部署配置与三个镜像]
    P --> Q[Compose 按依赖启动]
    Q --> R[页面与只读链路验收]
    R --> T[更新回滚与备份恢复]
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
rsync -a --exclude node_modules --exclude '.env' --exclude '.env.*' server/ ../chat-admin-learning/server/
cp server/.env.example ../chat-admin-learning/server/.env.example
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

### 本步详细操作

按“复制基础 → 建占位页 → 设置代理 → 检查目录”执行，不从原项目复制已经完成的 Agent。每个终端先执行 `pwd`，确认操作对象是 `chat-admin-learning`。原项目现在默认连 Docker 8080，练习副本必须显式使用 3000/8000，否则你可能一直在请求原项目后端，却误以为新代码已经生效。

复制后应能解释每个目录：src 是浏览器代码，server 是已有业务 API，agent-service/app 是自己要逐步写出的 Python。不要建立第二套用户、订单表来替代已有业务 API。

| 当前文件 | 此时应该是什么状态 |
| --- | --- |
| src/views/agent/index.vue | 自己创建的简单占位页 |
| src/api/agent.ts、src/types/agent.ts | 尚未创建，后续按功能增加 |
| agent-service/app | 还没有聊天、工具、模型实现 |
| server/.env、agent-service/.env | 不从原项目复制真实配置 |

本步交付物是一份“能开始写代码的干净副本”，不是完整助手。目录中若已经有整份 orchestrator.py，先确认是否复制了不该复用的实现。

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

### 本步详细操作

先启动 Docker Desktop，再安装 Node 依赖，填 server/.env，启动练习 MySQL，等健康，最后初始化业务表并运行 Express。数据库没有准备好时，不继续写 Python。

把终端用途固定下来，后面保持同样分工：

| 终端 | 工作 | 需要一直开着吗 |
| --- | --- | --- |
| A | Express 的 npm run server:dev | 需要，Ctrl+C 会停止该服务 |
| B | 后续 Python 的 Uvicorn | 需要 |
| C | Vue 的 npm run dev | 需要 |
| D | curl、测试与数据库检查 | 不需要持续占用 |

原项目若仍占用 3000/8000/5173，应先自行选择暂停对应旧进程，或将练习端口及代理一起改成另一组。仅有练习 MySQL 的 3307 不冲突，并不意味着应用端口也不冲突；不要把请求实际到达旧服务当成验证成功。

数据库配置核对三项：3307 是主机入口，容器内部仍是 3306；MYSQL_PASSWORD 与 server/.env 的 DB_PASSWORD 相同；MYSQL_DATABASE 与 DB_NAME 相同。health 接口应返回 code=200 且 data.database=up。

新练习库的演示登录是 admin/admin123；这不是 MYSQL_ROOT_PASSWORD，也不是 JWT_SECRET。JWT_SECRET 用于签发令牌，修改它后旧令牌将失效。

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

### 本步详细操作

先确认 Python 版本，再创建 .venv，接着用 `.venv/bin/python -m pip` 安装。这样“安装依赖的解释器”和“运行应用的解释器”一定是同一个。

```bash
agent-service/.venv/bin/python -c 'import sys; print(sys.executable)'
agent-service/.venv/bin/python -c 'import fastapi, httpx, aiomysql; print("imports ok")'
```

第一个输出应指向练习项目自己的 .venv，第二个输出 imports ok。编辑器即使没有红线，也不能代替运行检查。requirements 先保持项目固定版本；想升级依赖应另开任务，避免把业务问题和版本兼容问题混在一起。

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

### 本步详细操作

main.py 的第一行导入框架；第二段创建 app；`@app.get(...)` 注册 URL；`async def health` 是收到请求后运行的函数；return 字典由框架转成 JSON。

先用 curl 检查，不接 Vue、不接数据库：

| 操作 | 预期 |
| --- | --- |
| GET /api/agent/health | HTTP 200，含 status/mode/engine |
| POST 同一路径 | HTTP 405，因为只注册了 GET |
| GET /api/agent/not-exist | HTTP 404，证明没有凭空生成接口 |

浏览器可打开 `http://127.0.0.1:8000/docs` 查看框架自动生成的接口页。本步能观察到“路径与 HTTP 方法共同选择函数”，以后排查 404/405 就有依据。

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

这段配置代码可以按下面方式读：

| 写法 | 在这里做什么 |
| --- | --- |
| from ... import ... | 从已经安装的库导入准备使用的对象 |
| class Settings(BaseSettings) | 声明一组配置规则，复用库提供的读取能力 |
| db_port: int = 3307 | 值应为整数；没有外部配置时默认 3307 |
| SettingsConfigDict(env_file=...) | 指定去哪个 .env 文件读取配置 |
| Path(__file__).resolve().parents[1] | 从 config.py 的位置找到 agent-service 目录 |
| settings = Settings() | 真正读取配置，得到其他文件可使用的 settings 对象 |

例如 .env 中写 `DB_PORT=3307`，业务代码读 `settings.db_port`；不需要每个函数自己打开 .env。环境变量值虽然是文本，配置库会按 int 等声明转换和校验。端口填成非数字，应修复配置，不能把字段改成任意字符串绕过校验。

### 本步详细操作

按以下顺序拆文件，每完成一次移动都先请求 health，避免一次改三个文件后无法确定问题来源。

1. 先创建 config.py，确认可 import settings，不打印密码。
2. 创建 api.py，将 router 和 health 放进去。
3. main.py 只创建 app 并挂载 router，删除原来的 health。

在当前阶段，api.py 的完整示例是：

```python
from fastapi import APIRouter
from .config import settings

router = APIRouter(prefix="/api/agent", tags=["agent"])

@router.get("/health")
async def health():
    return {"status": "ok", "mode": settings.llm_mode, "engine": "mock"}
```

main.py 的完整替换示例是：

```python
from fastapi import FastAPI
from .api import router

app = FastAPI(title="Learning Agent")
app.include_router(router)
```

此时 health 的 engine 仍是阶段性 mock；第 19 步接入真实模型后，要按实际模式返回 engine，不能一直硬编码。

确认引用方向为 main → api → config，config 不反向导入 main。双向导入容易出现“模块尚未初始化”的错误。配置里的端口信息不会代替 Uvicorn 的 --port。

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

### 本步详细操作

先看控制台有没有 Vue/TypeScript 错误，再点击按钮，最后看 Network：请求应是 `5173/api/agent/health`，由 Vite 转发到练习 Python 8000。页面不需要直接请求跨域 8000。

| 现象 | 先定位哪层 |
| --- | --- |
| 点按钮没有 Network 请求 | 页面事件绑定/脚本执行 |
| 请求 404 且响应为 HTML | 代理未匹配，可能回到前端入口 |
| 代理报连接失败 | Python 未启动或端口配置错 |
| HTTP 200 但文字不对 | 实际连到了旧服务或读错字段 |

后续业务 API 继续走已有 http 封装；此步用 fetch 只是最少依赖的连通性示例。不要为了这个健康检查把真实 JWT 写进页面源码。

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

### 本步详细操作

先完成业务客户端，再完成身份，最后加受保护的 meta。不能先在 meta 返回固定 admin，再把它当成鉴权完成。

| 新建对象/函数 | 输入 | 返回或失败行为 |
| --- | --- | --- |
| UpstreamError | status、message、details | 保存业务接口错误，供外层映射 |
| ExpressClient._request | 方法、路径、token、查询/请求体、trace | 成功解包 data；失败抛 UpstreamError |
| ExpressClient.profile | token、trace | 当前用户字典 |
| AgentPrincipal | ID、账号、姓名、token、权限集合 | 本次请求身份对象 |
| get_principal | Request 与 Bearer 凭据 | 有效身份；缺凭证 401、无助手权限 403 |

请求转换例子：浏览器传 `Authorization: Bearer ...`；HTTPBearer 取 token；profile 调 `GET http://127.0.0.1:3000/api/auth/profile`；Express 返回 `{code:200,data:{id,...,permissions:[...]}}`；_request 返回内部 data，之后构造 principal。

在 API 中新增的 meta 路由骨架如下；已有的 router 不重复创建：

```python
from fastapi import Depends
from .auth import AgentPrincipal, get_principal

@router.get("/meta")
async def meta(principal: AgentPrincipal = Depends(get_principal)):
    return {
        "mode": "mock", "engine": "mock", "model": "mock",
        "user": {"id": principal.id, "name": principal.display_name,
                 "username": principal.username},
        "tools": [], "repo": "https://github.com/QDmqf/chat-admin.git",
        "maxToolRounds": 4,
    }
```

这是第 7 步的完整路由示例，依赖本步刚实现的 auth。第 15/19 步用真实的工具与模式替换空列表和固定值。

验证时准备三组输入：不带令牌、有效管理员令牌、没有 agent:use 的有效令牌。分别检查 401、成功、403。不要仅验证“管理员能打开页面”。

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

### 本步详细操作

先写数据库底层，再写启动生命周期，最后检查表。下面是接口契约，不是整份 db.py 的复制代码：

| 方法 | 调用方式 | 约定 |
| --- | --- | --- |
| connect | await db.connect() | 只初始化一次连接池，必要时建 Agent 表 |
| fetchone | await db.fetchone(sql, params) | 返回一条字典或 None |
| fetchall | await db.fetchall(sql, params) | 返回字典列表 |
| execute | await db.execute(sql, params) | 返回 lastrowid、rowcount |
| close | await db.close() | 关闭连接池并等待连接释放 |

写每个查询方法时使用相同结构：async with 获取连接 → async with 获取 cursor → await cursor.execute(sql, tuple(params)) → 读取结果。主业务函数不自己反复建立连接。

main.py 在本步升级为以下完整结构，替换第 5 步的简单版本：

```python
from contextlib import asynccontextmanager
from fastapi import FastAPI
from .api import router
from .db import db
from .express_client import express

@asynccontextmanager
async def lifespan(app: FastAPI):
    await db.connect()
    try:
        yield
    finally:
        await db.close()
        await express.close()

app = FastAPI(title="Learning Agent", lifespan=lifespan)
app.include_router(router)
```

需要先完成 db 和 express.close 才能用这段。启动连接失败不应被静默忽略，否则服务会“看起来启动”，请求时才全部报错。SQL 建表应在空的练习库操作，不导入原项目实际数据。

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

### 本步详细操作

按“记录转换 → 单条查询 → 新建 → 列表 → 删除 → 路由”编码。

1. conversation_record 统一返回 id/title/messageCount/lastMessage/createdAt/updatedAt，不能直接把 SQL 下划线字段交给页面。
2. get_conversation 的 SQL 必须同时带 id 和 user_id。
3. create_conversation INSERT 后使用 lastrowid 调 get_conversation，避免只返回裸 ID。
4. 列表按 updated_at、id 倒序，先做固定上限再考虑分页。
5. 删除用 rowcount 判断是否成功；消息等子记录由外键级联删除。

核心查询形状：

```sql
SELECT * FROM agent_conversations
 WHERE id = %s AND user_id = %s
 LIMIT 1;
```

这里第二个参数来自 principal.id，不来自客户端 JSON。检查路径 ID 为别人的会话时返回 None，再由接口统一转 404。

预期交互示例：POST `{title:"排查订单"}` 返回 `{id:某个正整数,title:"排查订单",...}`；随后 GET 同一 ID 成功，另一账号 GET 同一 ID 为 404。不要因为“没有记录”就给客户端创建一个同名会话。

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

### 本步详细操作

先写类型和请求，再写页面状态，最后绑定按钮。先不做复杂样式。

| 状态 | 用途 | 何时更新 |
| --- | --- | --- |
| conversations | 左侧列表 | 页面打开、新建/删除后 |
| activeId | 当前选中的会话 | 新建成功、点击列表、删除当前会话 |
| messages/actions | 当前详情 | 切换或刷新详情时整体替换 |
| loading/error | 请求状态 | try/catch/finally 中维护 |

API 文件复用现有 `import { http } from './request'`，例如 get 返回 `http.get<AgentConversation[]>('/agent/conversations')`；根 /api 已由封装配置，不重复写成 /api/api。

“切换会话”推荐流程：记住将要请求的 ID → 设置 loading → 读取详情 → 仅在仍选中该 ID 时应用结果 → finally 关闭 loading。这样以后快速切换也不容易被慢响应覆盖。

新建/删除后用服务端列表重新同步，先确保正确，再考虑乐观更新。记录自己的 UI 操作与实际请求：每个按钮都应对应一个清楚的状态变化。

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

### 本步详细操作

先定义 ChatRequest，再写接口，再接页面。以下是加入已有 api.py 的完整阶段路由；旧的会话/健康接口继续保留：

```python
from typing import Optional
from fastapi import Depends, HTTPException
from pydantic import BaseModel, Field
from .auth import AgentPrincipal, get_principal

class ChatRequest(BaseModel):
    conversationId: Optional[int] = Field(default=None, ge=1)
    message: str = Field(min_length=1, max_length=8000)

@router.post("/chat")
async def chat(body: ChatRequest, principal: AgentPrincipal = Depends(get_principal)):
    text = body.message.strip()
    if not text:
        raise HTTPException(status_code=400, detail="消息不能为空")
    return {"content": "收到你的问题：" + text}
```

前端发送前保存原 question 到局部 text，再清输入；否则 await 期间用户编辑输入框，后续可能读到另一条文本。助手回复使用接口 content，不要把整个响应对象转成字符串显示。

本步接受 conversationId 但不处理持久化，这是刻意拆分；第 13 步再按 ID 查归属/建会话。测试 `{message:"   "}` 应为 400，缺 message 应由框架返回校验错误。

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

### 本步详细操作

这一步要同时替换后端返回方式和前端读取方式，不能一端已经是 SSE、另一端还 await response.json。

前端拆成三个小函数写：

1. parseEventBlock：将一个已完整收齐的块解析成 event/data，忽略冒号开头心跳。
2. streamAgentChat：负责 POST、JWT、reader、TextDecoder 和尚未收齐的 buffer。
3. handleEvent：只处理界面变化，不在里面重新发起同一轮聊天。

解析器至少接受这样的数据，注意最后有两个换行：

```text
event: delta
data: {"content":"你好"}

```

把同一个块拆成两次网络读取，应该仍只触发一次事件；一次读取里包含多个块则逐个处理。TextDecoder 的 stream=true 保留跨 chunk 中文字节，EOF 时要刷出剩余内容。

临时助手占位只创建一次，delta 追加到它；done 用完整内容校准。禁止每个 delta 都新增一条消息，否则会出现几十个气泡。此阶段已经能停止浏览器连接，但仍没有模型取消/业务回滚语义。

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

### 本步详细操作

按以下顺序补 store 函数，避免编排器调用不存在的方法：add_message → touch_conversation → list_messages → ensure_title_from_message → conversation_detail。

明确三份数据的区别：数据库中的消息是正式记录，前端负数 ID 是占位，本轮 messages 上下文是交给规则/模型的输入；它们不要求是同一个数组或同一类 ID。

| 阶段 | 已保存什么 | 已发给前端什么 |
| --- | --- | --- |
| 会话确定 | 会话记录 | 尚无答案 |
| 问题保存 | user 消息、traceId | session |
| 答案形成 | assistant 完整消息 | 准备 delta |
| 展示结束 | 两条正式消息 | done 后刷新详情 |

验证 recent=True 时准备 43 条消息、limit=20，应按 ID 24 到 43 返回，不能是 43 到 24 或 1 到 20。真实分支去掉最后的当前问题后剩 19 条历史，并以独立 input 提交当前问题。

异常处理分两层：流建立前的参数/鉴权错误是 HTTP；流建立后的失败用 error 事件。无论成功、失败还是取消，都清理 active 集合，且不要声称已经回滚保存的消息。

**检查方式：** 连续发消息超过 20 条，确认最新问题仍在上下文末尾；刷新可恢复消息；不同账号访问会话被拒绝。

**完成标准：** 一段会话的消息、标题、归属和生命周期完整。阶段三完成。

**常见问题：** 浏览器停止连接不代表消息已回滚。先存答案再发分片时，停止后数据库可能已存在完整答复，这与原项目一致。

## 第 14 步 写一个真实订单查询函数

**功能目标：** 让助手第一次拿到业务数据；先不让模型决定工具。

**涉及文件：** express_client、准备新建 tools.py、orchestrator。

**动手操作：** ExpressClient 增加 list_orders，调用现有 GET `/business/orders`。查询参数示例 `status=pending`、`pageSize=6`；复用 `_request`，不在 Python 查订单表。

写 `search_orders(args, ctx)`：从 args 取 keyword/status/pageSize → await ExpressClient → 返回 `{total, orders}`。ctx 先用简单数据对象携带 principal、conversation_id、trace_id。

暂时在固定回答流程里，对于明确的订单演示请求直接调用该函数，把得到的数据组织成订单号、客户、金额列表；这段硬编码分发在第 16 步替换。

### 本步详细操作

先在终端或接口页确认 Express 订单查询有效，再写 Python 适配；这样能区分“业务接口就失败了”和“Python 映射错了”。

```text
输入 args：{status:"pending", pageSize:6}
ctx：当前用户身份、会话 ID、本次追踪 ID
Express 请求：GET /api/business/orders?status=pending&pageSize=6
Express 响应：{code:200,data:{list:[...],total:...}}
工具输出：{orders:[...],total:...}
```

不要在工具里写 response['data']['orders']，因为 _request 已经解包为 data，业务列表字段也叫 list。保留 total，同时限制传给模型的记录数量。

将一个测试订单号记下来，与后台筛选页面核对；对空列表返回“没有匹配记录”，对失败返回错误，不能用演示订单掩盖失败。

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

### 本步详细操作

注册配置与执行过程分开。定义 Tool 后，先把 search_orders 注册，再写统一执行入口，最后让编排器调用它。

```text
execute_tool(name,args,ctx)
  TOOLS.get(name) 找不到 → ToolError
  principal.has(permission) 为 False → ToolError
  args 不是字典 → ToolError
  await tool.handler(args,ctx) → 真实结果
```

模型可见定义只包含名称/说明/schema，不包含 token 和 handler 对象；真实 handler 保留在服务端。kind=write 后面表示写预览，并不意味着模型可自动正式写入。

前端工具事件的 id 要贯穿开始、结果和动作关联，不能只按 name 更新，因为同一轮可能多次调用同名工具。审计记录保存结构化参数/结果；页面只显示摘要，避免把全部堆栈塞进气泡。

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

### 本步详细操作

先写返回固定 ToolCall 的规则，跑通一轮结果回填，再增加关键词分支和中文摘要。不要一开始实现复杂的自然语言解析。

| 一次 complete 的输入 | 期望输出 | 编排器下一步 |
| --- | --- | --- |
| 当前 user 提问且无 tool 结果 | 一个 search_orders 调用 | 执行工具 |
| 上下文已含该 tool 的结果 | content 摘要，无 tool_calls | 保存并结束 |
| 不支持的请求 | 能力说明或补参问题 | 直接回答 |

把“模型/规则想做什么”和“业务真的成功了吗”分别记录。ToolCall 是意图；工具结果是证据；content 是面向人的说明。工具报错时摘要应保留失败事实。

设一个故意总是返回工具的测试规划器，确认上限能结束循环；它只存在测试替身，不要作为默认规划器提交。再验证最新一条问题不同于上一条时，规则不重复处理旧输入。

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

### 本步详细操作

每增加一个工具，都填写同一张小表：名称、权限、输入必填项、调用的 Express 方法、输出字段、空结果与失败行为。复用参数辅助函数，不为每个 handler 随意换字段名。

| 工具组 | 特别要检查的事 |
| --- | --- |
| 订单详情 | orderId 是数字 ID，不是可见订单号 |
| 错误/操作/登录日志 | 返回字段不同，不能用一份摘要盲读全部日志 |
| trace 诊断 | 输入 traceId 与当前查询 trace_id 不同 |
| 用户列表/详情 | 当前账号有用户查询权限才可调用 |
| 角色/权限树 | 保留角色 ID/code 与有效权限码的区别 |

一组完成后至少用“成功、空结果、参数错误、无权限”四种情况检查，再继续下一组。把权限不足当作正常可说明的业务失败，而不是自动换账号重试。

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

### 本步详细操作

把网络下载、缓存管理与文本检索拆开，先用公开远程仓库完成最短路径，再补刷新与兜底。

1. 用配置构造 archive URL，不接收用户任意本地目录。
2. 下载到临时兄弟目录，过滤路径穿越、大文件和非普通文件。
3. 下载完成后替换正式缓存，再记录来源/分支/时间。
4. 搜索返回 path/line/snippet；读文件返回 path/startLine/endLine/content。
5. 最后加同进程锁、TTL、git 兜底及 stale/warning。

选择一个远程源码里确实存在的英文关键词，先搜索后按命中行上下各读一些内容。若本地新代码尚未提交到远程，不应出现在结果中。

缓存父目录后面会挂 Docker 卷；不要把下载临时目录硬编码到源码根目录，更不要要求运行账号拥有整个服务器文件系统写权限。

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

### 本步详细操作

先保留 mock 可用，再接真实分支。接入顺序是“模型对象 → 一个 StructuredTool → executor → 事件翻译 → 全工具目录”。

| 模板位置 | 数据从哪里来 | 不能混入什么 |
| --- | --- | --- |
| system | 项目提示词和当前用户显示信息 | 模型 Key、数据库密码 |
| chat_history | 当前用户会话的最近窗口 | 别人会话、重复当前输入 |
| input | 本次问题 | 上轮问题的缓存值 |
| agent_scratchpad | LangChain 本轮工具过程 | 人为拼接的虚假成功结果 |

只去掉历史末尾重复的当前 user 消息，早先相同文字的问题仍应保留。工具包装返回结构固定，开始/结束事件按 run_id 配对；执行器结束后再决定最终输出。

用一个明确只读问题验证真实模型选择工具即可。计费模型验证要在你配置的服务里执行；文档中的静态示例不证明实际 Key 可用。失败时显示真实错误，不自动宣称 mock 是真实模型成功。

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

### 本步详细操作

先完成 create_action/get_action/list_actions，再写 preview handler，最后展示卡片。只给卡片展示权限，不等于已经开放正式执行。

```text
payload：{customer, phone, product, amount, status, payMethod, channel}
preview：{title, fields:[{label,value}], notice}
数据库：status=pending，action_type=create_order
工具结果：status=pending_confirmation，action=完整动作
```

payload 保留机器可执行值，例如 amount 是数字；preview 可显示格式化金额。确认流程以后只认数据库 payload，不认前端卡片重新提交的金额。

记下生成预览前的订单总数，生成后再查，应保持不变；动作表则多一条当前用户和会话所属的 pending。格式错误时不应产生能确认的半成品动作。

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

### 本步详细操作

按“锁管理器 → 锁内状态读取 → 业务执行 → 状态保存 → API → 按钮”的顺序实现。锁键至少区分数据库、用户和动作；确认/取消必须使用同一规则。

| 操作阶段 | 正常状态 | 竞争或失败处理 |
| --- | --- | --- |
| 拿锁 | 进入临界区 | 未拿到立即提示处理中 |
| 读动作 | 本人 pending | 不存在、非本人、cancelled/failed 拒绝 |
| 已 confirmed | 直接返回原结果 | 不重复写业务或结果提示 |
| 调 Express | 成功得到正式结果 | UpstreamError 保存 failed |
| 保存状态/提示 | confirmed/result | 跨服务部分成功需对账 |
| 离开函数 | 释放/关闭连接 | finally 在异常/取消时也执行 |

并发测试要让第一个调用停在业务请求中，再发第二个确认或取消，证明第二个不能进入写入；不是连续点两次恰好都在前一次完成后才到达。普通锁替身测试通过后，再用真实 MySQL 命名锁验证跨进程互斥。

这一步只解决正常持锁期间的竞争。连接丢失或业务成功但 Agent 状态保存失败，不应被“有锁”三个字掩盖，需要独立的业务幂等/恢复设计。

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

### 本步详细操作

复用订单动作流程，不复制一套新的确认 API。新增的主要内容是类型对应的参数、预览、权限映射和 Express 方法。

| 类型 | 预览前读取 | 确认时调用 |
| --- | --- | --- |
| create_role | 角色列表、有效权限树 | POST /system/roles |
| set_role_permissions | 目标角色、当前权限、有效权限树 | PUT /system/roles/{id}/permissions |

权限调整预览必须看得出“从什么变成什么”，尤其空列表可能清空权限，不能只显示“设置成功”。前后端类型、状态颜色、成功结果文案都按同一 action type 对照。

确认失败后的页面卡片可能还保留旧状态，允许刷新重新读取数据库；不要用前端单方面标记 confirmed 来掩盖接口失败。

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

### 本步详细操作

把页面按“会话列表、消息列表、工具进度、动作卡、输入区”分别检查，再做整体串联。每块至少有正常、空、加载和失败状态。

网络中断时先清发送中标志，再保留已经收到的内容；仅在 done 后自动用正式记录同步。本地临时助手消息为空时可清理，已有部分文字则不因一个错误一概删除。

输入法合成事件期间不发送；Enter/Shift+Enter 各自行为明确；离开页面关闭当前流。正在生成时不切换会话，或实现完整请求隔离后再开放。

模型正文先转义 HTML，再生成有限 Markdown 标签；代码块里的 `<script>` 应按文本展示。状态文字要说明已经发生什么，不能把“请求已提交”显示成“订单已创建”。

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

### 本步详细操作

先跑不依赖外部服务的测试，再跑真实 MySQL 锁测试，最后做页面联调。失败时定位当前层，不用清库/改权限来让测试表面通过。

在交付记录中区分三种证据：

| 证据 | 能证明什么 | 不能单独证明什么 |
| --- | --- | --- |
| 类型/语法/构建 | 文件可编译和打包 | 用户流程正确 |
| 单元/隔离测试 | 窗口、锁、事件与异常分支 | 真实模型网络可达 |
| 实际接口与页面 | 当前环境链路可用 | 所有未知输入都已覆盖 |

确认源码里没有第 11 步临时 JSON 聊天、固定 admin 身份、硬编码演示订单或绕过权限的 fallback。把每个阶段被替换的示例清理掉，再进入第 25 步部署准备。

**检查方式：** 上述检查全部通过后，再按 [功能验收清单](development.md#最小手动验收) 联调一次。真实写入只在练习库使用测试订单/角色。

**完成标准：** 留下依赖版本、启动顺序、环境变量示例、当前接口、测试命令、手动验收结果和已知边界。框架、十五个工具、会话及人工确认全部串通，阶段六完成。

**常见问题：** 单元测试通过不等于真实模型工具选择已验证；健康检查成功不等于 Express、GitHub 和模型都可达；所有验证都要区分实际已执行与建议以后执行。

## 开发完成后怎样进入部署

前二十四步的成果是你自己写出的应用。下面十二步把它部署出来，不需要重写业务逻辑。默认在 `chat-admin-learning` 副本操作，并使用 `chat-admin-learning-docker` 作为 Compose 项目名、8082 作为入口、172.30.241.0/24 作为示例网段。

这些标识与当前原项目的 `chat-admin-local`、8080、172.30.240.0/24 区分。实际网络已有重叠时换未占用网段；不要只改端口而忽略镜像标签和卷名的隔离。Docker 部署不需要 systemd 在容器内部再管理 Python。

部署前先认识六个概念，后面的命令都围绕它们工作：

| 概念 | 在本项目中的意思 |
| --- | --- |
| Dockerfile | 打包说明书，规定基础环境、依赖、源码和启动方式 |
| 镜像 image | 按说明书构建出的运行包；改源码不会自动改变旧镜像 |
| 容器 container | 由镜像启动的进程环境；本项目分别运行 Nginx、Node、Python、MySQL |
| Compose | 统一描述多个服务、网络、卷、参数和启动依赖 |
| 数据卷 volume | 在容器替换后继续保留数据库或仓库缓存的存储；仍需要备份 |
| 反向代理 | Nginx 接收浏览器请求，按路径转交给 Express 或 Python |

常用命令也分清用途：build 负责打包；up 负责创建或更新并启动；ps 查看状态；logs 查看输出；down 停止并移除该项目容器和网络，默认保留命名卷。下文命令都显式指定项目名和配置文件，执行前先确认当前目录。

## 第 25 步 整理可部署的代码与配置

**功能目标：** 确认要发布的是可用应用，而不是带着临时假数据的教学中间版本。

**涉及文件：** package.json/锁文件、server、agent-service、前端构建配置、各 .env.example。

**动手操作：** 先停止增加功能，核对以下清单：

| 项目 | 发布前的要求 |
| --- | --- |
| 接口 | URL、HTTP 方法和字段与前端一致，聊天为 SSE |
| 登录 | 仍使用 Express 当前用户 JWT，没有固定 admin 身份 |
| 消息 | 记录归属正确，最近历史顺序正确 |
| 工具 | 注册、参数、权限、结果及异常均可解释 |
| 写入 | 预览不写业务，确认/取消在共享锁内 |
| 配置 | 本机地址来自设置，不散落在函数内部 |
| 依赖 | Node 有锁文件，Python 有固定 requirements |
| 源码 | 不含真实 .env、.venv、node_modules 或导出的业务数据 |

确认 Python 的 config.py 仍支持从环境变量读 DB_*、EXPRESS_API_BASE 和模型参数，Express 也读取 process.env。后面 Compose 就用这些入口注入值，不把 mysql/server 服务名写死进业务函数。

**检查方式：** 再跑第 24 步的类型、构建、回归与只读联调；任一失败就先修复，不通过删测试、跳过鉴权或清库来绕过。

**完成标准：** 能指明将发布的代码版本、依赖版本和已完成的验收项。

**常见问题：** 本机用了未安装进 requirements 的库时，编辑器能运行不代表容器能运行。先补齐实际依赖，再构建。

## 第 26 步 准备镜像与 Compose 文件

**功能目标：** 复用已验证的部署骨架，为练习成果建立独立镜像和服务定义。

**涉及文件：** 根 compose.yaml/.dockerignore、deploy/docker 下的三个 Dockerfile、nginx.conf、.env.example。

**动手操作：** 在练习副本根目录，检查 `pwd` 后复制配置骨架。以下路径假设原项目在相邻的 `../chat-admin`：

```bash
mkdir -p deploy/docker
cp ../chat-admin/.dockerignore .dockerignore
cp ../chat-admin/compose.yaml compose.yaml
cp ../chat-admin/deploy/docker/Dockerfile.frontend deploy/docker/Dockerfile.frontend
cp ../chat-admin/deploy/docker/Dockerfile.server deploy/docker/Dockerfile.server
cp ../chat-admin/deploy/docker/Dockerfile.agent deploy/docker/Dockerfile.agent
cp ../chat-admin/deploy/docker/nginx.conf deploy/docker/nginx.conf
cp ../chat-admin/deploy/docker/.env.example deploy/docker/.env.example
```

马上在练习 compose.yaml 改四类标识，避免复用原项目标签：

```python
from pathlib import Path

assert Path.cwd().name == "chat-admin-learning", "请先进入练习副本"
p = Path("compose.yaml")
text = p.read_text()
replacements = {
    "name: chat-admin-local": "name: chat-admin-learning-docker",
    "chat-admin-frontend:local": "chat-admin-learning-frontend:local",
    "chat-admin-server:local": "chat-admin-learning-server:local",
    "chat-admin-agent:local": "chat-admin-learning-agent:local",
}
for old, new in replacements.items():
    if old not in text:
        raise RuntimeError("未找到预期配置，请核对原文件：" + old)
    text = text.replace(old, new)
p.write_text(text)
```

执行方法：在练习根目录创建 scripts 目录，把上面 Python 代码保存为 `scripts/prepare-compose.py`，运行 `python3 scripts/prepare-compose.py`。不要把 Python 源码逐行粘到 shell。此脚本只运行一次；再次运行找不到旧标识时会报错，应检查文件是否已经修改成功。

这是在练习副本执行的配置修改脚本，不能在原项目运行。Dockerfile 中 COPY 的源码路径不变，构建的是当前练习文件，而不是原项目业务代码。

**检查方式：** compose 中的 image 均为 learning 标签，项目名为 learning-docker；.dockerignore 排除私有 .env，仅保留公开 .env.production。

**完成标准：** 有三份镜像定义、一份容器 Nginx 和一份独立 Compose，尚未启动任何新容器。

**常见问题：** 只换 Compose 项目名却不换 image 标签，会在重新构建时覆盖原项目同名本地镜像标签。旧容器可能暂时正常，但后续更新会混淆。

## 第 27 步 生成部署环境配置

**功能目标：** 把机器相关地址、数据库凭据和模型参数放到运行环境中，源码里不保存真实秘密。

**涉及文件：** 练习 deploy/docker/.env、.gitignore、compose 的 environment。

**动手操作：** 用下面的完整本地生成脚本创建私有配置。仅第一次运行；已有文件则拒绝覆盖：

```python
import os
import secrets
from pathlib import Path

assert Path.cwd().name == "chat-admin-learning", "请先进入练习副本"
target = Path("deploy/docker/.env")
if target.exists():
    raise SystemExit("实际配置已存在，请编辑它，不覆盖现有密码")
text = Path("deploy/docker/.env.example").read_text()
for placeholder in (
    "replace-with-local-root-password",
    "replace-with-local-app-password",
    "replace-with-generated-random-secret",
):
    if placeholder not in text:
        raise RuntimeError("模板字段已变更，请先核对")
    text = text.replace(placeholder, secrets.token_hex(32))
text = text.replace("WEB_PORT=8080", "WEB_PORT=8082")
text = text.replace("172.30.240.0/24", "172.30.241.0/24")
text = text.replace(":8080", ":8082")
fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
with os.fdopen(fd, "w") as file:
    file.write(text)
print("练习部署配置已生成，真实密码不输出到日志")
```

把代码保存为 `scripts/create-deploy-env.py`，在练习根目录运行 `python3 scripts/create-deploy-env.py`。`secrets.token_hex(32)` 生成随机秘密；`O_EXCL` 表示文件已存在就拒绝创建；`0o600` 表示只有当前文件所有者能读写。脚本只处理配置文件，不连接数据库。

按顺序检查：WEB_PORT=8082；CORS 两行对应 localhost/127.0.0.1:8082；APP_SUBNET 不与现有网络重叠；三个密码/秘密不是占位值；DEEPSEEK_API_KEY 先留空，以 mock 跑通内部链路。

| 容器通信 | Compose 应注入的值 |
| --- | --- |
| 后端访问数据库 | DB_HOST=mysql、DB_PORT=3306 |
| Agent 访问业务 API | EXPRESS_API_BASE=http://server:3000/api |
| 浏览器访问 API | /api，通过前端入口代理 |
| Agent 缓存 | /var/cache/chat-admin/repo，卷挂父目录 |
| 代理头信任 | 受控 APP_SUBNET，不使用公网任意来源 |

**检查方式：** `git check-ignore deploy/docker/.env` 应命中；编辑实际文件确认上述非秘密值。不打印完整 config/env 输出到公开记录。

**完成标准：** 前后端共享正确数据库配置，JWT 与密码相互独立，模型 Key 还未引入。

**常见问题：** --env-file 给 Compose 做变量替换，environment 才选择注入容器的值。改 .env.example 不会修改已有 .env；改已有数据库密码文本也不自动改卷里的账号。

## 第 28 步 构建三个镜像

**功能目标：** 将当前练习源码打包为 Linux 可运行产物，摆脱宿主机已经安装的依赖。

**涉及文件：** Dockerfile.frontend/server/agent、锁文件、.env.production。

**动手操作：** 在练习根目录创建公开前端构建参数：

```dotenv
VITE_API_BASE_URL=/api
VITE_USE_MOCK=false
```

保存为 `.env.production`。不放模型 Key、JWT 或数据库密码。然后运行：

```bash
docker compose --project-name chat-admin-learning-docker --env-file deploy/docker/.env -f compose.yaml build web server agent
```

理解每个镜像实际做的工作：

| 镜像 | 构建时 | 运行时 |
| --- | --- | --- |
| frontend | npm ci、类型检查、Vite build | Nginx 提供 dist，代理 API |
| server | npm ci --omit=dev，复制 src/scripts/sql | Node 运行 app.js，初始化任务复用脚本 |
| agent | Linux Python 安装 requirements、CA 与 git，复制 app/sql | Uvicorn 监听 0.0.0.0:8000，普通用户运行 |

本机 .venv、node_modules 不参与镜像。Docker Hub 网络不可达时，可在私有部署配置中把三个基础镜像地址换成 [镜像说明](../../deploy/docker/README.md#基础镜像和本机网络)列出的同版本 ECR 地址，再重试；不要随意升级版本或修改全局镜像源掩盖问题。

**检查方式：** 构建成功后用 `docker image ls` 找 learning 的三个标签；前端构建应有类型检查与构建成功日志。构建失败在依赖下载、类型检查还是 COPY 缺文件，分别处理。

**完成标准：** 三个练习镜像生成，未访问业务数据库。基础镜像架构与目标机器适配，不能把本机 arm64 验证等同于 amd64 已验证。

**常见问题：** COPY 失败先看是否从项目根构建、文件是否真有、.dockerignore 是否误排除；不要把整个源码目录无差别 COPY 来回避定位。

## 第 29 步 检查网络 卷和启动依赖

**功能目标：** 在实际启动前检查编排，保证服务会按就绪条件进入工作状态。

**涉及文件：** compose.yaml 的 services、networks、volumes、depends_on、healthcheck。

**动手操作：** 先只检查，不启动：

```bash
docker compose --project-name chat-admin-learning-docker --env-file deploy/docker/.env -f compose.yaml config --quiet
```

无输出且退出成功表示配置可解析，不代表应用已经可用。逐项对照：

1. 只有 web 发布 127.0.0.1:8082，数据库和后端不占宿主机 3306/3000/8000。
2. mysql_data 与 repo_cache 由 learning 项目前缀管理。
3. MySQL 的 SELECT 1 健康检查通过后才允许 db-init。
4. db-init 成功退出后才启动 server，server 健康后再启动 agent。
5. web 等两个后端健康后提供入口。
6. 缓存卷挂 `/var/cache/chat-admin`，非 root 用户可写并能替换 repo 子目录。
7. Nginx 上游为 server/agent 服务名，使用 Docker DNS 处理重建后的 IP 变化。

完整配置注释可对照 [compose.yaml](../../compose.yaml)，但不要把原项目名/镜像标签改回去。

接着读 `deploy/docker/nginx.conf`。Nginx 是浏览器的统一入口，按 URL 把请求交给正确服务：

| 配置 | 通俗说明 | 缺少或写错时的现象 |
| --- | --- | --- |
| listen 80；Compose 主机 8082 映射到容器 80 | 浏览器访问 8082，容器里的 Nginx 接收 80 | 端口混淆，页面无法访问 |
| root /usr/share/nginx/html | 从前端镜像中的 dist 文件提供页面 | 页面或资源 404 |
| /api/agent/ → agent:8000 | 把助手请求交给 Python；保留完整路径 | 助手请求误到 Express 或 404 |
| /api/ → server:3000 | 把登录、订单等交给 Express | 登录或业务请求失败 |
| Authorization、X-Request-Id 代理头 | 继续传递用户凭证与追踪号 | 到后端后丢身份或无法串联日志 |
| proxy_buffering off、proxy_cache off | 助手事件及时传给浏览器，不缓存聊天 | SSE 可能等待很久才成批出现 |
| proxy_read_timeout 300s | 助手上游两次读取间允许更长等待 | 模型较慢时代理提前断开 |
| try_files $uri $uri/ /index.html | Vue 路由刷新时仍返回入口页面 | 直接打开 /agent 时 404 |
| resolver 127.0.0.11 | 用 Docker 内置 DNS 找重建后的服务 | 服务 IP 变化后可能出现 502 |

这里的 server/agent 是 Compose 服务名，只在同一 Docker 网络中使用；浏览器不能直接把它们作为网址。完整逐项说明见 [部署配置详解](deployment.md)和 [Docker 文件说明](docker-explained.md)。

**检查方式：** 对照配置树和预计启动顺序；网段冲突时先调整 APP_SUBNET，入口端口占用时先换 WEB_PORT/CORS，之后再启动。

**完成标准：** 已能说出每个依赖在等待什么，并确认不会启动/重置当前原项目的数据库。

**常见问题：** service_started 只表示进程已运行；数据库可能仍在初始化。db-init 是一次性任务，不能配成不断重复执行的服务。

## 第 30 步 首次启动并完成初始化

**功能目标：** 从空的独立数据卷启动完整应用，完成初始化而不是手工到容器里补表。

**涉及文件：** Compose、server/scripts/init-db.js、Agent 的 db.connect/init_schema。

**动手操作：** 镜像已构建时运行：

```bash
docker compose --project-name chat-admin-learning-docker --env-file deploy/docker/.env -f compose.yaml up -d --no-build --wait --wait-timeout 180
docker compose --project-name chat-admin-learning-docker --env-file deploy/docker/.env -f compose.yaml ps -a
docker compose --project-name chat-admin-learning-docker --env-file deploy/docker/.env -f compose.yaml logs db-init
```

MySQL 先创建数据库账号和空库；db-init 创建业务表/种子；Agent 启动时创建四张助手表。两个服务不应抢着执行同一份初始化。

| 服务 | 期望状态 |
| --- | --- |
| mysql/server/agent/web | Running 且 healthy |
| db-init | Exited(0)，这是成功完成，不是故障 |

**检查方式：** 看 ps -a 和初始化日志，再请求 `http://127.0.0.1:8082/api/health`、`/api/agent/health`。不要只看容器列表出现五个名字就认为部署成功。

**完成标准：** 四个长期服务健康，一次性任务成功，新库里有业务表和 Agent 表。

**常见问题：** 初始化失败先修复配置/SQL并核对已有表，不能直接对不明数据卷执行删除。已有 roles 会使当前 init 脚本跳过种子，它不是迁移框架。

## 第 31 步 验证部署页面和完整只读链路

**功能目标：** 证明真实部署产物能登录、代理、查询、流式回答和恢复消息。

**涉及文件：** 页面、Nginx、两个后端、新数据库，以及你保存的验收记录。

**动手操作：** 先访问 `http://localhost:8082/agent`，登录练习种子账号。刷新路由，确认不是 404；查询待支付订单，观察工具进度，再刷新恢复消息。

可把以下完整脚本保存为练习项目的 `scripts/check-deployment.py`；先创建 scripts 目录。它仅用于本地练习种子账号，会产生登录与助手查询记录，不创建订单：

```python
import json
from urllib.request import Request, urlopen

BASE = "http://127.0.0.1:8082"

def call(path, token=None, body=None):
    headers = {}
    if token:
        headers["Authorization"] = "Bearer " + token
    data = None
    if body is not None:
        data = json.dumps(body, ensure_ascii=False).encode()
        headers["Content-Type"] = "application/json"
    with urlopen(Request(BASE + path, data=data, headers=headers), timeout=20) as response:
        return json.load(response)

login = call("/api/auth/login", body={"username": "admin", "password": "admin123"})
assert login["code"] == 200
token = login["data"]["token"]  # 不打印真实令牌
meta = call("/api/agent/meta", token=token)
assert meta["mode"] == "mock", "先在 mock 完成内部链路验收"
before = call("/api/business/orders?pageSize=1", token=token)["data"]["total"]
request = Request(
    BASE + "/api/agent/chat",
    data=json.dumps({"message": "查询当前的待支付订单"}, ensure_ascii=False).encode(),
    headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"},
)
with urlopen(request, timeout=20) as response:
    assert response.headers["Content-Type"].startswith("text/event-stream")
    raw = response.read().decode().replace("\r\n", "\n")
events = []
for block in raw.split("\n\n"):
    name = "message"
    data = []
    for line in block.splitlines():
        if line.startswith("event:"):
            name = line[6:].strip()
        if line.startswith("data:"):
            data.append(line[5:].strip())
    if data:
        events.append((name, json.loads("\n".join(data))))
names = [name for name, _ in events]
assert "error" not in names
for expected in ("session", "tool_start", "tool_result", "delta", "done"):
    assert expected in names, expected
assert any(name == "tool_result" and data["status"] == "success" for name, data in events)
conversation_id = next(data["conversationId"] for name, data in events if name == "session")
detail = call("/api/agent/conversations/" + str(conversation_id), token=token)
assert len(detail["messages"]) == 2
after = call("/api/business/orders?pageSize=1", token=token)["data"]["total"]
assert before == after
print("登录、查询、SSE、消息保存通过，订单数量未改变")
```

运行 `python3 scripts/check-deployment.py`。再测试未登录访问 meta 为 401、无权限工具被拒绝。写操作验收使用明确的测试数据并单独记录，不让自动脚本随意创建正式订单。

**检查方式：** 页面验收与脚本均通过，Network 看到的是 8082 API，不是宿主机 3000/8000；消息刷新可恢复。

**完成标准：** 证据覆盖“部署后真实链路”，而非只证明 npm build 成功。

**常见问题：** SSE 有 HTTP 200 但事件里有 error 仍是失败；看见逐字展示也不证明模型逐 token 转发。配置错误不应用假数据兜底。

## 第 32 步 开发前端连接部署后端

**功能目标：** 保留 Vue 热更新，同时复用已部署的后端和数据库。

**涉及文件：** 练习 .env.development、vite.config.ts、浏览器登录态。

**动手操作：** 把练习前端代理改为其 Docker 入口：

```dotenv
VITE_API_BASE_URL=/api
VITE_USE_MOCK=false
DEV_API_PROXY_TARGET=http://127.0.0.1:8082
DEV_AGENT_PROXY_TARGET=http://127.0.0.1:8082
```

重启练习 Vite 后访问它实际监听的端口；若原项目 5173 仍占用，可显式运行 `npm run dev -- --port 5174 --strictPort`，浏览器访问 5174。对原项目本身，默认目标仍为其 8080，不要把两个项目一起改。

```text
练习 Vue 开发页 5174 → Vite → 练习 Nginx 8082 → 容器后端/新库
练习部署页 8082     → 同一套容器后端/新库
```

**检查方式：** 两个页面能查到同一订单和同一账号会话，但不同浏览器来源通常需要各自登录。旧本机 JWT 与新容器 JWT 不同，被拒绝后重新登录。

**完成标准：** 修改 Vue 立即在开发页显示；查询和消息进入已部署的新库。

**常见问题：** VITE_API_BASE_URL 保持 /api，不能写 server:3000。这个方式只让前端热更新，修改容器中的 Python/Node 源码仍需重建镜像，不会自动生效。

## 第 33 步 部署真实模型配置

**功能目标：** 在内部链路验证后切入真实模型，隔离配置错误与网络/模型错误。

**涉及文件：** 私有 deploy/docker/.env、Agent 运行环境、健康/meta。

**动手操作：** 在私有文件填写 DEEPSEEK_API_KEY，确认 BASE_URL、MODEL，使用 LLM_MODE=auto 或 deepseek，再执行：

```bash
docker compose --project-name chat-admin-learning-docker --env-file deploy/docker/.env -f compose.yaml up -d --no-build agent
curl http://127.0.0.1:8082/api/agent/health
```

预期 mode=deepseek、engine=langchain。再通过页面发一个明确的只读问题，核对真实工具结果。只有健康信息改变还不能证明外部服务调用成功。

**检查方式：** 容器重新创建并应用新环境，真实模型回答有工具证据。失败时分别检查 Key、base_url/model、容器出网和权限，不把无 Key 回 mock 误认为真实模型成功。

**完成标准：** 已记录实际用到的模型标识和只读问答结果，秘密仍不进入源码、镜像或浏览器。

**常见问题：** 仅 `restart agent` 不会更新 Compose 注入的环境变量；编辑 example 也不会改变实际私有配置。切回 mock 同样修改实际 .env 后 up 应用。

## 第 34 步 发布更新与准备回滚

**功能目标：** 让后续改代码也能明确生效，并有应用版本回退办法。

**涉及文件：** 更新源码、镜像标签、私有配置和发布记录。

**动手操作：** 更新前记录当前代码版本和镜像 ID；已有正常版本时，可先给镜像加一个自定义保留标签。以下标签只针对练习项目：

```bash
# 已有正常版本时才运行；每次发布换一个未使用的保留标签
docker image tag chat-admin-learning-frontend:local chat-admin-learning-frontend:before-change
docker image tag chat-admin-learning-server:local chat-admin-learning-server:before-change
docker image tag chat-admin-learning-agent:local chat-admin-learning-agent:before-change
# 发布当前源码，按依赖重新等待健康
docker compose --project-name chat-admin-learning-docker --env-file deploy/docker/.env -f compose.yaml up -d --build --wait --wait-timeout 180
```

| 改了什么 | 生效方式 |
| --- | --- |
| Vue/Node/Python 源码或依赖 | 重建对应镜像，再 up |
| 私有运行配置 | up 重新创建受影响容器 |
| Nginx 配置 | 重建前端镜像并更新 web |
| 数据库表结构 | 单独设计版本迁移，不能靠重新导入种子 |

应用回退时，先确认保留标签确实是发布前版本，再执行：

```bash
docker image tag chat-admin-learning-frontend:before-change chat-admin-learning-frontend:local
docker image tag chat-admin-learning-server:before-change chat-admin-learning-server:local
docker image tag chat-admin-learning-agent:before-change chat-admin-learning-agent:local
docker compose --project-name chat-admin-learning-docker --env-file deploy/docker/.env -f compose.yaml up -d --no-build --pull never --wait --wait-timeout 180
```

若这次也改了表结构或运行参数，必须确认旧代码与当前数据库/配置兼容；回退镜像不自动回退数据库。

**检查方式：** 新版本健康、关键只读流程通过，日志无新异常；镜像 ID 能对应发布记录。

**完成标准：** 知道当前运行哪一版、怎样替换、失败时回到哪一版。

**常见问题：** restart 旧容器不会带入新代码；用 --build 回滚会重新构建当前源码，覆盖保留版本的意义；不要先删除数据卷再研究回退。

## 第 35 步 备份并在独立环境恢复验证

**功能目标：** 证明“有持久卷”之外还具备可恢复的备份，不拿当前工作库试恢复。

**涉及文件：** 私有 backups 目录、备份 SQL、独立恢复用 .env。

**动手操作：** 将 backups/ 加入练习 .gitignore 和 .dockerignore，再创建目录。首次示例使用固定文件名；已有文件时换新名字，避免覆盖：

```bash
mkdir -p backups
# 在练习栈导出；密码从容器变量读取，不写进命令文本
# 先写 partial，仅导出成功后才形成正式备份文件
if docker compose --project-name chat-admin-learning-docker --env-file deploy/docker/.env -f compose.yaml exec -T mysql sh -c 'MYSQL_PWD="$MYSQL_PASSWORD" mysqldump --single-transaction --no-tablespaces --set-gtid-purged=OFF -u"$MYSQL_USER" "$MYSQL_DATABASE"' > backups/chat-admin-learning.sql.partial; then
    mv backups/chat-admin-learning.sql.partial backups/chat-admin-learning.sql
else
    printf '%s\n' '导出失败，请检查错误；不要将 partial 当作有效备份' >&2
fi
```

检查命令退出成功、文件非空，并限制备份文件读取权限。导出期间不要同时执行表结构迁移；SQL 里可能有用户资料与会话正文，不提交到仓库。

成功生成正式文件后执行 `chmod 600 backups/chat-admin-learning.sql`。若出现错误，只保留 partial 供排查，修复后重新导出；不要继续执行恢复步骤。

恢复验证先创建 `deploy/docker/.env.restore`：可在本机复制当前部署私有配置，然后仅在恢复文件改 WEB_PORT=8083、CORS 对应端口、APP_SUBNET=172.30.242.0/24；文件同样不提交。恢复项目名固定用新的 `chat-admin-learning-restore`，首次验证应没有同名旧卷。

```bash
# 只启动恢复项目的空 MySQL，不跑 db-init 或应用，避免提前导入种子
docker compose --project-name chat-admin-learning-restore --env-file deploy/docker/.env.restore -f compose.yaml up -d --wait --wait-timeout 180 mysql
# 仅向新的恢复 MySQL 导入备份，不指向当前开发/部署库
docker compose --project-name chat-admin-learning-restore --env-file deploy/docker/.env.restore -f compose.yaml exec -T mysql sh -c 'MYSQL_PWD="$MYSQL_PASSWORD" mysql -u"$MYSQL_USER" "$MYSQL_DATABASE"' < backups/chat-admin-learning.sql
```

在恢复项目查询主要表数量：

```bash
docker compose --project-name chat-admin-learning-restore --env-file deploy/docker/.env.restore -f compose.yaml exec -T mysql sh -c 'MYSQL_PWD="$MYSQL_PASSWORD" mysql -u"$MYSQL_USER" "$MYSQL_DATABASE" -e "SELECT COUNT(*) AS users FROM users; SELECT COUNT(*) AS orders FROM orders; SELECT COUNT(*) AS conversations FROM agent_conversations;"'
```

备份前在源练习栈记录同样数量；核验期间避免其他人改练习数据，以便比较。必要时让恢复项目的后端启动，检查旧会话能否读回。不要把“导入没有报错”当作全部业务恢复成功。

**检查方式：** 有成功的备份、独立恢复和数量/业务核对记录。恢复项目只读确认完成后可 down，默认保留其卷，不在手册中要求删除卷。

**完成标准：** 理解停止容器、删除容器、删除卷、SQL 备份四者不同；至少一次在独立空库恢复过。

**常见问题：** mysqldump 通常含表重建语句，只导入明确的新恢复库。--single-transaction 主要适用于事务表一致性，不代表任意并发表结构变化下都安全。

## 第 36 步 故障排查和部署交接

**功能目标：** 接手者不仅能启动，还能判断问题在哪一层，并安全执行常用操作。

**涉及文件：** 部署 README、环境示例、发布记录、验证与恢复记录。

**动手操作：** 按层排查，不一出现错误就重建所有服务：

| 现象 | 先查 | 常用证据 |
| --- | --- | --- |
| 8082 无法打开 | 入口映射、web 状态、端口占用 | ps -a、web 日志、/healthz |
| 网页能开但 API 502 | 后端健康、服务名、容器网络 | server/agent 日志与健康接口 |
| 助手 404 | Nginx 是否保留 /api/agent 前缀 | proxy_pass 与实际请求路径 |
| 401/403 | 当前令牌、JWT 配置、用户与工具权限 | profile/meta 与登录反馈 |
| 事件末尾才一起出现 | 代理缓冲、压缩、网关 | curl -N 与 tool_start 时间 |
| 新代码未生效 | 镜像没重建、错误标签或构建目录 | 镜像 ID、构建日志、发布记录 |
| 重启后看不到旧数据 | 项目名/卷名/数据库目标改变 | Compose 项目与卷，先不删数据 |
| 代码工具失败 | GitHub 出网、缓存目录权限 | repo warning、Agent 日志 |
| db-init 非零退出 | 凭据、空库状态、SQL | 初始化任务日志 |

```bash
docker compose --project-name chat-admin-learning-docker --env-file deploy/docker/.env -f compose.yaml ps -a
docker compose --project-name chat-admin-learning-docker --env-file deploy/docker/.env -f compose.yaml logs --tail 100 server agent web
# 正常停止/移除应用容器与网络，保留数据库和缓存命名卷
docker compose --project-name chat-admin-learning-docker --env-file deploy/docker/.env -f compose.yaml down
```

交接记录写清：项目根目录、项目名、入口端口、数据库与卷归属、镜像标签/版本、秘密由谁维护、启停命令、验证结果和未覆盖项。日志/截图中不展示真实密钥。

**检查方式：** 让另一位开发者只看记录，在自己的独立环境完成启动、只读验证、停止和再次恢复运行。

**完成标准：** 开发、部署、日常维护形成闭环；没有把当前原项目的状态当作练习项目的证据。

**常见问题：** 文档里的示例不是本次已执行的发布/恢复。每次实际执行后更新自己的记录，不能直接照抄历史“通过”结论。

## 可选的 Linux 同机部署路线

若后续部署到 Linux 而暂不采用全栈 Docker，单独使用 [Python 与 Nginx 配置详解](deployment.md)：准备数据库 → 应用账号/目录 → Node/Python 依赖与私有配置 → 前台验证 → 安装并调整 systemd 模板 → 构建 dist → 配置 Nginx → nginx -t → 配置实际证书与 HTTPS → 验收。

systemd 模板的 User/Group、工作目录、解释器路径必须改成实际值；Nginx 同机代理用 127.0.0.1，容器代理用服务名。两套模板不能直接混用。macOS 不执行 Linux 的 systemctl 安装命令；本手册主线仍是本机学习与 Docker 部署。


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
