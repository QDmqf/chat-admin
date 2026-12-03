# ChatAdmin Agent 学习模块

本目录用于在现有管理台内重新实现 Agent。登录和业务 API 继续使用 Docker 8080；练习数据库使用下面的独立环境。

## 当前练习数据库

| 配置 | 值 |
| --- | --- |
| 主机地址 | 127.0.0.1 |
| 主机端口 | 3307（容器内 3306） |
| 数据库 | chat_admin_agent_learn |
| 应用账号 | agent_learn |
| 实际密码 | 本目录私有 .env 中的 DB_PASSWORD，不提交 Git |
| 数据卷 | chat-admin-agent-learn_mysql_data |

[compose.yaml](compose.yaml) 首次初始化创建数据库与专用账号，并执行 [sql/schema.sql](sql/schema.sql) 创建四张助手表，不创建订单、角色或用户表。已有数据卷再次启动不会重置数据。应用与 root 密码分别随机生成，保存在权限为 0600 的私有 .env；不要用 example 覆盖已有配置。

以下命令都在 chat-admin 项目根目录执行：

```bash
# 已有 mysql:8.4 镜像时启动；等待 SELECT 1 健康检查通过。
docker compose --env-file agent-service-learn/.env -f agent-service-learn/compose.yaml up -d --pull never --wait --wait-timeout 180
# 查看状态和日志。
docker compose --env-file agent-service-learn/.env -f agent-service-learn/compose.yaml ps
docker compose --env-file agent-service-learn/.env -f agent-service-learn/compose.yaml logs --tail 50 mysql
# 使用容器中的应用凭据查看库名和四张表，不输出密码。
docker compose --env-file agent-service-learn/.env -f agent-service-learn/compose.yaml exec -T mysql sh -c 'MYSQL_PWD="$MYSQL_PASSWORD" mysql --protocol=TCP -h 127.0.0.1 -u"$MYSQL_USER" "$MYSQL_DATABASE" -e "SELECT DATABASE(); SHOW TABLES;"'
# 停止并移除练习容器和网络，默认保留命名卷；重新 up 可继续使用数据。
docker compose --env-file agent-service-learn/.env -f agent-service-learn/compose.yaml down
```

新机器需要先获取 mysql:8.4 镜像，并根据 .env.example 为应用密码与 root 密码准备两个不同的随机值。修改已有 .env 中的密码不会自动修改数据卷里已存在的 MySQL 账号。

Python 的 [config.py](app/config.py) 已改为 db_port 整数字段，并使用练习库名与账号；实际值由私有 .env 读取。数据库已可从宿主机 Python 访问，app/db.py 和启动生命周期仍按[手册第 8 步](../docs/agent/rebuild-workbook.md#第-8-步-连接-mysql-并创建助手表)继续编写。

独立库只隔离助手会话、消息、工具记录和动作预览。后续确认动作若调用现有 Express，仍会真实修改其业务数据库。

## 原实现参考

以下保留的是原 agent-service 的功能和命令说明，用于阅读对照；其中 agent-service 路径、8000 端口和原业务数据库初始化命令不用于上面的练习数据库。当前练习不需要运行 server:db:init。

新开发者接手智能助手，请先阅读 [智能助手接手指南与导图](../docs/agent/README.md)，其中包含功能、架构、时序、动作状态和数据关系图。 没有 Python 基础时，按[零基础阅读路线](../docs/agent/README.md#没有-python-基础时的阅读路线)学习功能与源码。

ChatAdmin 的智能运维助手服务，技术栈为 **FastAPI + LangChain + aiomysql + DeepSeek/OpenAI 兼容接口**。

它不替代 Express 业务后端：**Express 仍是业务数据的唯一真相**。Agent 通过当前登录用户的 JWT 调用 Express 查询/写入业务数据，自身只负责对话编排、工具调用、待确认动作和远程代码检索。

```text
Vue 3 开发服务 (5173)
  └── /api/* -> Vite proxy -> Docker Nginx (8080)
                              ├── /api/agent/* -> Agent (容器 8000)
                              └── 其他 /api/* -> Express (容器 3000)
                                                  └── 独立 Docker MySQL
Agent -> 当前用户 JWT 调 Express / LangChain 或规则 / GitHub 远程代码
```

默认前端开发已连接 Docker 新栈，启动方式见 [Docker 操作说明](../deploy/docker/README.md)。以下前置条件和安装命令用于独立本机 Agent 调试；如要让前端请求本机后端，将根 .env.development 的 DEV_API_PROXY_TARGET 设为 3000、DEV_AGENT_PROXY_TARGET 设为 8000 的完整 HTTP 地址，再重启 Vite。

### 前置条件

- Node.js >= 20、Docker Desktop
- Python >= 3.9
- MySQL 8.4（项目根目录 `server/docker-compose.yml` 已提供）
- 端口 `8000` 可用；Express `3000`、Vite `5173` 已按根 README 启动

### 首次启动

```bash
# 1. 安装 Python 依赖（在项目根目录执行）
python3 -m venv agent-service/.venv
agent-service/.venv/bin/pip install -r agent-service/requirements.txt

# 2. 准备环境变量
cp agent-service/.env.example agent-service/.env
# 按需修改 DB_*、DEEPSEEK_API_KEY、EXPRESS_API_BASE

# 3. 启动 MySQL 和 Express（首次需要初始化数据库）
npm run db:up
npm run server:db:init
npm run server:dev

# 4. 启动 Agent（新终端）
npm run agent:start
```

健康检查：

```bash
curl http://127.0.0.1:8000/api/agent/health
# {"status":"ok","mode":"mock","engine":"mock"}
```

前端当前默认将两路请求统一代理到 Docker 8080；上述本机模式需要显式修改两个 DEV_* 代理目标。容器模式的健康检查使用 `http://127.0.0.1:8080/api/agent/health`。

### 运行模式

| 模式 | 条件 | 行为 |
| --- | --- | --- |
| `mock` | 未配置 `DEEPSEEK_API_KEY`，或 `LLM_MODE=mock` | 本地规则规划器；仍会真实调用 Express 查询/预览 |
| `deepseek` | 配置 Key 且 `LLM_MODE=auto`/`deepseek` | LangChain `AgentExecutor` + `ChatOpenAI` 工具调用；失败时返回错误 |

`LLM_MODE=deepseek` 但没有 Key 时会自动回退到 `mock`，不会让服务启动失败。

#### LangChain 编排

真实 LLM 模式由 `app/langchain_agent.py` 执行：

- `ChatOpenAI` 通过 OpenAI 兼容协议连接 DeepSeek，`base_url` 可配置。
- `create_tool_calling_agent` 生成工具调用 Agent，`AgentExecutor` 负责提示词、scratchpad、工具循环和最大轮数。
- 15 个业务工具暴露为 LangChain `StructuredTool`，仍然按当前用户权限动态过滤。
- FastAPI 继续负责 SSE 事件、会话落库、权限校验、待确认动作和错误映射；LangChain 不直接写业务数据。
- `/api/agent/meta` 的 `engine` 字段返回 `langchain`（真实模式）或 `mock`（本地规则）。
- `AGENT_MAX_TOOL_ROUNDS` 同时约束 AgentExecutor 的最大迭代次数。

本地 mock 已覆盖：

- 错误日志、登录日志、按 trace_id 关联诊断
- 订单列表/详情、待支付订单
- 用户、角色、权限查询（有权限时）
- GitHub 远程代码检索与文件阅读
- 创建订单、创建角色、调整角色权限的待确认预览

### 接口

前缀：`/api/agent`。除 `/health` 外均需 `Authorization: Bearer <JWT>`，并要求账号具有 `agent:use` 权限。

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/health` | 健康检查 |
| GET | `/meta` | 当前用户、模式、编排引擎、可用工具、仓库信息 |
| GET | `/conversations` | 最近会话 |
| POST | `/conversations` | 新建会话（body 可选 `title`） |
| GET | `/conversations/{id}` | 会话详情（消息 + 待确认动作） |
| DELETE | `/conversations/{id}` | 删除会话 |
| POST | `/chat` | SSE 流式对话，body `{conversationId?, message}` |
| POST | `/actions/{id}/confirm` | 确认并执行待确认动作 |
| POST | `/actions/{id}/cancel` | 取消待确认动作 |

SSE 事件：

```text
session -> notice? -> thinking? -> tool_start -> tool_result
        -> action_preview? -> delta* -> done
error 在失败时出现
```

### 只读工具与写操作

工具共 15 个，按用户权限动态过滤：

| 类别 | 工具 | 需要的权限 |
| --- | --- | --- |
| 日志诊断 | `search_error_logs`、`search_operation_logs`、`search_login_logs`、`diagnose_trace` | `monitor:log:list` |
| 订单 | `search_orders`、`get_order` | `business:order:list` |
| 用户 | `search_users`、`get_user` | `system:user:list` |
| 角色/权限 | `list_roles`、`get_permissions` | `system:role:list` |
| 代码 | `search_repo_code`、`read_repo_file` | `agent:use` |
| 写预览 | `preview_create_order` | `business:order:add` |
| 写预览 | `preview_create_role`、`preview_set_role_permissions` | `system:role:list` |

写工具**只生成 `agent_pending_actions` 预览**，不会直接改业务数据。用户在页面右侧「待确认操作」点击「确认执行」后，FastAPI 才调用 Express 的创建订单、创建角色或更新角色权限接口；取消则只把动作标记为 `cancelled`。确认和取消在同一动作的 MySQL 命名锁内执行，多个 Agent 进程连接同一 MySQL 实例时互斥；竞争请求提示正在处理，已成功的重复确认直接返回现有结果。锁使用独立短连接，无需修改表结构。业务写入和 Agent 状态保存仍是独立事务，进程崩溃或连接丢失时需核对业务结果，不能把此锁视为跨服务的恰好执行一次保证。

### GitHub-only 代码检索

代码检索只允许远程仓库：

```dotenv
GITHUB_REPO_URL=https://github.com/QDmqf/chat-admin.git
GITHUB_BRANCH=main
REPO_CACHE_DIR=.cache/chat-admin-repo
REPO_CACHE_TTL_SECONDS=300
```

- 优先下载 `https://codeload.github.com/<owner>/<repo>/tar.gz/refs/heads/<branch>`，解压到 `agent-service/.cache/chat-admin-repo`；`git clone` 仅作兜底。
- 不会读取宿主机工作区源码，也不会把本地 `src/`、`server/` 当作代码来源。
- `search_repo_code` 返回文件路径、行号和片段；`read_repo_file` 读取缓存中的行区间。
- 代码文件优先于 Markdown 文档，避免搜索结果被文档淹没。
- 如果 GitHub 直连超时，可检查 `api.github.com`/`codeload.github.com` 是否可达；服务会自动使用 archive 快照。

### 数据表

Agent 启动时自动执行 `sql/schema.sql`，创建：

- `agent_conversations`
- `agent_messages`
- `agent_tool_calls`
- `agent_pending_actions`

这些表独立于 Express 的业务表。演示结束可清空 Agent 数据，不影响订单/用户：

```bash
npm run agent:db:clear
```

### 环境变量

| 变量 | 默认值 | 说明 |
| --- | --- | --- |
| `AGENT_PORT` | `8000` | FastAPI 端口 |
| `EXPRESS_API_BASE` | `http://127.0.0.1:3000/api` | Express API 根地址 |
| `DB_HOST` / `DB_PORT` | `127.0.0.1` / `3306` | MySQL |
| `DB_USER` / `DB_PASSWORD` / `DB_NAME` | `chat_admin` / `chat_admin_dev_2026` / `chat_admin` | 数据库账号 |
| `DEEPSEEK_API_KEY` | 空 | 为空时使用 mock |
| `DEEPSEEK_BASE_URL` | `https://api.deepseek.com/v1` | OpenAI 兼容地址 |
| `DEEPSEEK_MODEL` | `deepseek-chat` | 模型 |
| `LLM_MODE` | `auto` | `auto` / `mock` / `deepseek` |
| `AGENT_MAX_TOOL_ROUNDS` | `4` | 单轮最多工具轮数 |
| `GITHUB_REPO_URL` / `GITHUB_BRANCH` | 仓库 / `main` | 代码检索来源 |
| `REPO_CACHE_TTL_SECONDS` | `300` | 快照刷新间隔 |

真实 `.env` 已被 `.gitignore` 排除，不要提交 Key。

### 常见问题

**Agent 返回 401/403**  
检查是否已登录、JWT 是否过期，以及账号是否拥有 `agent:use`；工具权限不足时，Agent 会明确提示，不会绕过 Express RBAC。

**Agent 返回 503**  
Express 未启动或 `EXPRESS_API_BASE` 不对。先访问 `http://127.0.0.1:3000/api/health`。

**代码检索很慢或失败**  
首次需要下载 GitHub 快照；若 `github.com:443` 不可达但 `codeload.github.com` 可用，archive 模式仍可工作。缓存位于 `agent-service/.cache/chat-admin-repo`，可删除后重试。

**待确认动作确认后失败**  
查看动作卡片错误信息和 Express 日志；确认账号仍有对应写权限，且业务字段校验通过。动作失败不会回滚已经成功的 Express 操作，必要时在业务页面修正。

### 验证命令

```bash
# Python 语法检查
cd agent-service
PYTHONPYCACHEPREFIX="$PWD/.pycache" .venv/bin/python -m compileall -q app

# 服务健康
curl http://127.0.0.1:8000/api/agent/health
```

更完整的联调步骤见根目录 [README.md](../README.md) 与 [BACKEND_API.md](../BACKEND_API.md)。
