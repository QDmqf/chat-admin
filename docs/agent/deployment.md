# Python 服务与 Nginx 部署配置逐项详解

本文解释当前项目怎样启动 Python、怎样读取配置，以及部署时怎样让 Nginx 同时提供前端、Python 助手 API 和 Express 业务 API。适合没有 Python 运维经验的开发者。Docker 的数据库职责另见 [Docker 配置详解](docker-explained.md)。

本篇的 /srv、systemd 和同机 Nginx 仍是独立部署方式。新增的本地全栈 Docker 入口见 [Docker 操作说明](../../deploy/docker/README.md)，其配置已落地并通过本机 8080 运行。

## 先明确哪些配置原来就有

| 文件 | 状态 | 负责什么 |
| --- | --- | --- |
| [package.json](../../package.json) | 已有 | agent:dev、agent:start 启动命令 |
| [agent-service/.env.example](../../agent-service/.env.example) | 已有，本次补注释 | 需要复制/填写的 Agent 配置模板 |
| `agent-service/.env` | 本地或服务器实际文件，不提交 | 当前机器使用的配置值和密钥 |
| [app/config.py](../../agent-service/app/config.py) | 已有 | 声明默认值、读取环境及 .env |
| [app/main.py](../../agent-service/app/main.py) | 已有 | FastAPI 创建、启动资源、退出清理、CORS |
| [requirements.txt](../../agent-service/requirements.txt) | 已有 | Python 依赖及固定版本 |
| [vite.config.ts](../../vite.config.ts) | 已有 | 前端开发服务器代理，不是生产 Nginx |
| [server/docker-compose.yml](../../server/docker-compose.yml) | 已有 | 只启动 MySQL，不启动 Python |
| [Nginx 模板](../../deploy/nginx/chat-admin.conf.example) | 本次新增，未启用 | 生产入口路由、静态文件、SSE 反向代理 |
| [systemd 模板](../../deploy/systemd/chat-admin-agent.service.example) | 本次新增，未安装 | Linux 上管理 Python 后台进程 |

仓库最初没有 Python Dockerfile、全服务 Compose、Nginx 配置或 systemd 服务文件；现在已补充独立部署模板与全栈容器配置。`agent:start` 能启动 Python，但不自动解决开机启动、异常重启和反向代理。新增文件是供实际部署参考的模板，没有修改当前机器服务。

## 请求到底经过哪里

```text
浏览器
  → Nginx：网页入口，通常对外提供 HTTPS
      /agent 等页面       → dist/index.html → Vue Router
      /assets/xxx.js      → dist/assets/xxx.js
      /api/agent/...      → Python 127.0.0.1:8000
      /api/... 其他接口   → Express 127.0.0.1:3000
Python
  → Express：转发当前用户 JWT 查询/写入业务
  → MySQL：保存会话、消息、工具记录、待确认动作
  → 模型 API / GitHub：按功能访问远程服务
```

下面的模板假设 **Nginx、Python、Express 在同一台 Linux 机器上**，项目目录是 `/srv/chat-admin`。MySQL 可以是本机 Docker 或其他服务器，以 DB_* 为准。如果 Python/代理运行在不同容器，127.0.0.1 指各自容器自身，不能原样沿用这些地址。

## Python 启动命令逐段解释

已有 `package.json` 中两行：

```json
"agent:dev": "agent-service/.venv/bin/python -m uvicorn app.main:app --app-dir agent-service --reload --port 8000",
"agent:start": "agent-service/.venv/bin/python -m uvicorn app.main:app --app-dir agent-service --port 8000"
```

这是 JSON 片段，不能单独替换整个 package.json。`npm run agent:start` 只是执行对应字符串。

| 片段 | 作用 | 为什么需要 |
| --- | --- | --- |
| `agent-service/.venv/bin/python` | 使用该虚拟环境的 Python | 避免系统 Python 没装项目依赖 |
| `-m uvicorn` | 用这个解释器运行 uvicorn 模块 | Uvicorn 负责监听端口并处理 ASGI 请求 |
| `app.main:app` | 找 app/main.py 中名为 app 的对象 | 这个对象就是 FastAPI 应用 |
| `--app-dir agent-service` | 把 Agent 目录加入模块搜索位置 | 从项目根目录启动时也能 import app |
| `--reload` | 源码变化时重新加载服务 | 开发使用；agent:start 不包含它 |
| `--port 8000` | 实际监听 8000 端口 | Vite/Nginx 的上游地址要与它一致 |

当前命令未显式传 --host，所用 Uvicorn 默认监听 127.0.0.1。单机 Nginx 可以代理到它；其他机器不能直接访问本机回环地址。Uvicorn 的 CLI 参数说明可查 [官方设置文档](https://uvicorn.dev/settings/)。

**容易误解的地方：** `.env` 中的 `AGENT_PORT=8000` 由 Settings 读取并用于启动日志，现有脚本没有把这个值传给 Uvicorn。只把 .env 改成 8001，现有 `npm run agent:start` 仍监听 8000。调整端口需同步启动命令和代理目标，日志中的端口字段也应同步。

## .env.example 每项的作用

模板每个有效配置前已加中文注释。部署时在服务器创建实际 `agent-service/.env`，已有文件应编辑而非覆盖。注释以 # 开头，不参与赋值；空行只用于分组。

### 服务和业务后端

| 配置行 | 当前模板值 | 实际作用 |
| --- | --- | --- |
| AGENT_PORT | 8000 | 服务设置中的端口信息，实际监听仍由 --port 决定 |
| CORS_ORIGINS | 两个本地 5173 来源 | 逗号分隔的浏览器允许来源；来源包括协议、域名与端口 |
| EXPRESS_API_BASE | http://127.0.0.1:3000/api | Python 调 Express 的根地址，必须保留 /api |
| REQUEST_TIMEOUT_SECONDS | 12 | Express HTTP 客户端超时设置，并用于独立 MySQL 锁连接建连超时 |

CORS 是浏览器跨域规则，不是登录授权。生产前端和 API 同在 Nginx 一个域名下，浏览器不需要跨域；若前端直接跨域请求 Agent，则配置真实前端来源。不要把 CORS_ORIGINS 写成 Express 内部地址。

REQUEST_TIMEOUT_SECONDS 不是所有外部调用的总超时。目前模型客户端另有 60 秒及重试设置；GitHub 快照 HTTP 也是独立超时；Nginx 读写连接还有另外的超时。

### 数据库

| 配置行 | 作用 | 对应关系 |
| --- | --- | --- |
| DB_HOST | MySQL 地址 | 是 Python 能访问的数据库主机 |
| DB_PORT | 主机暴露的 MySQL 端口 | 原项目 Docker 为 3306；重建练习手册另用 3307 |
| DB_USER | 数据库用户名 | 不是后台登录账号，也不是 Linux 用户 |
| DB_PASSWORD | 该数据库用户的密码 | 模板是开发示例，实际值跟目标 MySQL 一致 |
| DB_NAME | 已存在的数据库名称 | Agent 在这个库里创建四张 agent_* 表 |

Python 启动会连库并建 Agent 表，不会自动创建整个 MySQL 数据库或替你初始化 Express 的业务表。两套 .env 的 DB_* 通常要指向同一个业务库；MySQL 容器初始化参数则见 Docker 说明。

### 模型

| 配置行 | 当前模板值 | 作用 |
| --- | --- | --- |
| DEEPSEEK_API_KEY | 空 | 模型密钥，空时实际模式回退 mock |
| DEEPSEEK_BASE_URL | https://api.deepseek.com/v1 | Python 访问的兼容模型 API 根地址 |
| DEEPSEEK_MODEL | deepseek-chat | 请求中使用的模型标识 |
| LLM_MODE | auto | auto 看 Key，mock 强制规则，deepseek 有 Key 才用真实模型 |
| LLM_TEMPERATURE | 0.2 | 生成采样参数，不是超时/权限开关 |
| LLM_MAX_TOKENS | 1400 | 模型回复 token 上限，不等同中文字数 |

真实模式通过 langchain_agent.py 的 ChatOpenAI 兼容客户端请求配置服务。配置 Key 非空只意味着进入真实分支，不保证 Key 有效。真实模式调用失败会报错，不会悄悄用规则回答冒充成功。

### 编排与历史

| 配置行 | 当前模板值 | 作用 |
| --- | --- | --- |
| AGENT_MAX_TOOL_ROUNDS | 4 | mock 循环/真实 executor 迭代上限，不是任何情况下的工具调用总数 |
| MAX_HISTORY_MESSAGES | 20 | 本轮上下文读取最近多少条消息，包含当前问题；不限制数据库总消息数 |

LangChain 会去掉历史末尾当前用户消息，再将 input 单独传入。设为 20 不表示 20 轮，一条 user 和一条 assistant 是两条消息。

### 远程代码缓存

| 配置行 | 当前模板值 | 作用 |
| --- | --- | --- |
| GITHUB_REPO_URL | QDmqf/chat-admin.git 的 HTTPS 地址 | 固定远程代码来源 |
| GITHUB_BRANCH | main | 下载/刷新所用分支 |
| GITHUB_TOKEN | 空 | 当前只声明设置，下载/克隆代码没有使用它；填入不自动支持私有仓库 |
| REPO_CACHE_DIR | .cache/chat-admin-repo | 相对 agent-service 的缓存目录，服务账号需要可写 |
| REPO_CACHE_TTL_SECONDS | 300 | 访问时检查刷新间隔；实现至少按 30 秒处理，不是定时任务 |

config.py 还声明 REPO_MAX_FILE_BYTES，对应默认 160000 字节，限制检索/阅读处理文件的大小；模板未显式写出时使用默认。代码工具不会因为服务部署在项目目录里就读取本地开发源码。

## config.py 各段代码怎样读取这些值

### 导入和路径

| 代码 | 逐项说明 |
| --- | --- |
| `from functools import lru_cache` | 导入函数结果缓存工具，复用配置实例 |
| `from pathlib import Path` | 用路径对象定位当前文件和 .env |
| `from pydantic_settings import BaseSettings, SettingsConfigDict` | 导入配置解析基类和配置选项 |
| `BASE_DIR = Path(__file__).resolve().parents[1]` | __file__ 是 config.py；resolve 取绝对路径；parents[1] 得到 agent-service |

例如 config.py 在 `/srv/chat-admin/agent-service/app/config.py`，BASE_DIR 就是 `/srv/chat-admin/agent-service`，不是启动终端所在目录。

### 配置类声明

```python
class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )
```

`class ... (BaseSettings)` 继承配置加载行为；env_file 指明具体文件；str 将 Path 转字符串；UTF-8 支持中文注释；case_sensitive=False 让 DB_PORT 能对应 db_port；extra=ignore 忽略 .env 中未声明的额外字段，不保证拼错的关键字段会报错。

例如 `db_port: int = 3306`：db_port 是字段名，int 要求转换为整数，3306 是默认值，环境变量 DB_PORT 可覆盖它。全部字段的用途已在上面的表中对应。

本项目使用 `Settings()` 没传手动参数时，通常按“进程环境变量 → .env → 类默认值”取值。部署平台或 systemd 注入同名变量，会覆盖文件值；这是 [Pydantic 配置加载规则](https://docs.pydantic.dev/latest/concepts/pydantic_settings/#dotenv-env-support)。

### 属性转换与实际模式

| 方法或代码 | 工作内容 |
| --- | --- |
| cors_origin_list | 将逗号分隔字符串 split，逐项 strip，丢掉空项，得到字符串列表 |
| repo_cache_path | 将配置转 Path；绝对路径直接使用，相对路径接到 BASE_DIR |
| effective_llm_mode | strip/lower 规范模式；未知值回 mock；deepseek 无 Key 回 mock；auto 按 Key 判定 |
| `@property` | 允许写 settings.repo_cache_path，而不是手工加括号调用 |
| `@lru_cache(maxsize=1)` | 缓存 get_settings 的结果，每个进程复用一份 |
| `return Settings()` | 真正读取、转换并创建配置对象 |
| `settings = get_settings()` | 模块导入时创建/取得对象，供其他文件引用 |

因此编辑 .env 不会让已创建的模型/HTTP 客户端自动重建，修改后要重启 Python 服务。只改 `.env.example` 也不会影响实际 `.env`。

## main.py 各段代码做什么

| 代码或语句组 | 作用 |
| --- | --- |
| import logging | 使用 Python 标准日志功能 |
| import asynccontextmanager | 定义包含启动和退出阶段的异步生命周期 |
| FastAPI / CORSMiddleware 导入 | 创建 API 应用及浏览器跨域处理 |
| router/settings/db/express 导入 | 取路由、配置、数据库和 HTTP 客户端对象 |
| logging.basicConfig | 设 INFO 级别及日志格式；asctime/levelname/message 为实际日志字段 |
| logging.getLogger("chatadmin.agent") | 给当前模块日志一个可识别名字 |
| @asynccontextmanager、lifespan(app) | 告诉 FastAPI 哪些操作属于启动和退出 |
| logger.info 启动行 | 输出设置端口；它不创建监听套接字 |
| await db.connect() | 建 MySQL 池并确保 Agent 表存在；失败可能阻止应用启动 |
| 记录 effective_llm_mode | 便于确认实际运行的是 mock 还是真实模式 |
| try / yield | 初始化后把控制权交给 FastAPI，服务处理请求 |
| finally / db.close / express.close | 在已进入的生命周期退出时清理数据库与 HTTP 连接 |
| app = FastAPI(...) | 创建应用，配置标题、版本、说明并绑定 lifespan |
| if settings.cors_origin_list | 有允许来源时才添加跨域中间件 |
| allow_origins / allow_credentials | 设置允许来源及浏览器凭证访问策略 |
| allow_methods / allow_headers | 允许相关方法和请求头；不取代 JWT/业务权限检查 |
| app.include_router(router) | 挂载 api.py 中定义的助手接口 |

服务启动入口使用 Uvicorn，应用初始化逻辑在 main.py，两者不能当成同一个文件的职责。

## requirements.txt 每行属于哪类能力

版本号表示本仓库固定安装版本，不代表当前最新版本。

| 依赖 | 用途 |
| --- | --- |
| fastapi | 路由、请求参数、依赖注入、API 框架 |
| uvicorn[standard] | 运行 FastAPI 的 ASGI 服务及扩展运行依赖 |
| httpx | Python 异步请求 Express 和远程 GitHub |
| aiomysql | 异步 MySQL 访问及共享锁连接 |
| pydantic | 请求/数据结构校验 |
| pydantic-settings | 从环境与 .env 读取 Settings |
| python-dotenv | dotenv 文件解析支持 |
| openai | 兼容模型客户端相关依赖，当前业务循环使用 LangChain 包装 |
| sse-starlette | EventSourceResponse 与 SSE 心跳 |
| langchain | AgentExecutor 与工具调用 Agent |
| langchain-core | 消息、提示模板和 StructuredTool 基础对象 |
| langchain-openai | ChatOpenAI 兼容模型接入 |

## Linux 后台进程模板逐行说明

模板：[chat-admin-agent.service.example](../../deploy/systemd/chat-admin-agent.service.example)。它以 `/srv/chat-admin` 和 Linux 用户/组 chatadmin 为例，需要替换成实际部署值；macOS 使用 launchd，不能运行 systemctl 来安装它。

| 行 | 作用 |
| --- | --- |
| [Unit] | 服务通用信息的分组开始 |
| Description | 人类可读的服务说明 |
| After=network-online.target | 定义启动排序，不保证数据库/Express 健康 |
| Wants=network-online.target | 请求网络就绪目标一并启动 |
| [Service] | 进程启动与运行规则分组 |
| Type=simple | systemd 跟踪前台启动进程，不要求程序自行后台化 |
| User / Group | 用指定已存在的应用账号启动；不是 DB_USER |
| WorkingDirectory | 指定进程工作目录 |
| Environment=PYTHONUNBUFFERED=1 | 日志及时输出到 journal |
| ExecStart | 实际执行的虚拟环境 Python 与 Uvicorn 命令 |
| Restart=on-failure | 异常退出后按规则重启 |
| RestartSec=3 | 重启前等 3 秒 |
| TimeoutStopSec=30 | 停止服务时最多等待 30 秒，不是请求超时 |
| StandardOutput / StandardError=journal | 将标准输出和错误接入系统日志 |
| [Install] | 开机启用关系分组 |
| WantedBy=multi-user.target | enable 后关联到多用户启动目标 |

以上机制分别见 [systemd 服务配置](https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html) 与 [执行环境配置](https://www.freedesktop.org/software/systemd/man/latest/systemd.exec.html)。

ExecStart 额外参数：`--host 127.0.0.1` 只在本机监听，`--workers 1` 避免扩展当前聊天内存 active 集合的单进程边界，`--proxy-headers` 读取代理来源信息，`--forwarded-allow-ips 127.0.0.1` 仅信任本机代理。动作共享锁虽支持同 MySQL 的多进程，不能推导聊天集合也跨进程共享。

本模板没有 EnvironmentFile，因为 Settings 已明确加载 agent-service/.env。如另外使用 EnvironmentFile/部署平台注入变量，需注意它们成为进程环境后优先于 .env。服务账号还需对 REPO_CACHE_DIR 有写权限。

## Nginx 模板各行解释

模板：[chat-admin.conf.example](../../deploy/nginx/chat-admin.conf.example)。每项指令前都有中文注释。它是 HTTP 入口示例，适合先验证同机路由；公网入口需要配置 HTTPS，见后面说明。

### map 与 server 部分

| 行 | 作用 | 本项目影响 |
| --- | --- | --- |
| map $http_x_request_id $chatadmin_request_id | 从客户端头生成一个内部变量 | 保留前端追踪值，缺省生成一个 |
| default $http_x_request_id | 有非空客户端头则沿用 | 便于关联前端和后端请求 |
| "" $request_id | 空头时使用 Nginx 请求 ID | curl 等客户端也能有追踪值 |
| server { ... } | 定义一个站点 | 将域名、网页和代理路由放在一起 |
| listen 80 | 监听 HTTP 80 | 不代表 Python 改监听 80 |
| server_name admin.example.com | 站点匹配域名 | 替换为部署域名，DNS 需指向入口 |
| root /srv/chat-admin/dist | 前端静态文件目录 | 必须先构建产生 dist，不指向源码根目录 |
| index index.html | 目录的默认首页 | 提供 Vue 入口文件 |
| client_max_body_size 1m | 客户端请求体上限 | 超过此值在 Nginx 层先拒绝 |

map 必须处于 http 上下文，不能塞到已有 server 内。通常由 nginx.conf 的 http 中 include conf.d/*.conf 读取这个文件。变量规则见 [Nginx map 文档](https://nginx.org/en/docs/http/ngx_http_map_module.html)。

### Python location 与路径

`location ^~ /api/agent/` 选择这个前缀的请求；`^~` 使该最长前缀匹配后不被其他正则 location 覆盖。`/api/` 会匹配其他业务请求；这与 Vite 配置对象依顺序匹配的解释不同，Nginx 核心在于最长前缀和位置类型，见 [官方请求处理规则](https://nginx.org/en/docs/http/request_processing.html)。

```nginx
location ^~ /api/agent/ {
    proxy_pass http://127.0.0.1:8000;
}
```

proxy_pass 这里**没有 URI 部分和尾部斜杠**：请求 `/api/agent/chat` 转给 Python 时仍是 `/api/agent/chat`，正好匹配 FastAPI 已有前缀。

若写成 `proxy_pass http://127.0.0.1:8000/;`，这个配置中的匹配前缀会被 `/` 替换，可能变成 `/chat`，导致 404。Express 同样要保留 `/api`。完整语义见 [proxy_pass 指令](https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_pass)。

### 转发头与 SSE

| 指令 | 作用 |
| --- | --- |
| proxy_http_version 1.1 | 明确 Nginx 到上游使用 HTTP/1.1 |
| proxy_set_header Connection "" | 不转发逐跳连接头，不使用 WebSocket Upgrade |
| Host $host | 转发原请求域名 |
| X-Real-IP $remote_addr | 设置 Nginx 直接看到的客户端地址 |
| X-Forwarded-For $proxy_add_x_forwarded_for | 传递代理链地址信息 |
| X-Forwarded-Proto $scheme | 传递当前入口协议，在本机直接 TLS 终止场景为 https |
| Authorization $http_authorization | 明确转发当前用户令牌，接口仍自行鉴权 |
| X-Request-Id $chatadmin_request_id | 把 map 得到的追踪 ID 传给后端 |
| proxy_buffering off | 及时转发工具进度/回答片段，避免攒批 |
| proxy_cache off | 覆盖上层可能配置的代理响应缓存 |
| gzip off | 在该区域关闭 gzip，简化流式输出链路 |
| proxy_connect_timeout 5s | 建立上游连接的等待上限 |
| proxy_read_timeout 300s | 上游两次读取之间允许的空闲时间，不是整轮回答总上限 |
| proxy_send_timeout 300s | 向上游两次写请求数据之间的超时 |
| send_timeout 300s | 向客户端两次写数据之间的超时 |

缓冲与超时定义见 [Nginx 代理模块](https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_buffering)。这里的“send”指连接数据发送，不是“模型已经发送回答”。

Python 的 EventSourceResponse 同时设置了 `ping=15`、Cache-Control=no-cache、X-Accel-Buffering=no。心跳减少空闲连接被关闭的机会；这些设置不保证外层 CDN/负载均衡也允许无限长连接。SSE 使用普通 HTTP，不需要 Upgrade/Connection upgrade 的 WebSocket 配置。

客户端头默认一般也会转发，这里显式列出 Authorization 是为了让接手者看清身份链。Nginx 不验证 JWT 是否有效，权限仍在 FastAPI/Express。

### Express 与前端路由

`location ^~ /api/` 转发到 3000，proxy_pass 同样不添加 URI；转发头含义同上，但普通业务读取超时在模板设为 60s。

`location /assets/` 使用 `try_files $uri =404`：构建产物不存在直接 404，避免前端 JS 请求拿到 index.html。

`location /` 使用 `try_files $uri $uri/ /index.html`：依次尝试文件、目录，找不到就给 Vue 入口。这样刷新 `/agent`、`/business/orders` 等前端路由不会被 Nginx 当作不存在的真实文件。root 和 try_files 行为见 [核心模块文档](https://nginx.org/en/docs/http/ngx_http_core_module.html#try_files)。

### 为什么生产不继续跑 Vite 代理

生产前端通过 `npm run build` 生成 dist，由 Nginx 提供文件。浏览器代码的 VITE_API_BASE_URL 保持 `/api`；请求进入同域 Nginx，再按路径分流。

vite.config.ts 的 server.proxy 只服务开发服务器，不会打包进 dist。修改 VITE_* 影响构建结果，要重新 build；修改 Nginx 代理只需检查并 reload，不需为此重新编译 Python。

## 实际部署顺序与命令

以下是 Linux 上操作步骤，前提是已具备 Nginx、Node、Python、数据库和应用账号。命令给出安装方式，不代表本次已执行。

1. 将源码放在 `/srv/chat-admin`，使用应用账号创建虚拟环境并安装 requirements，填写服务器 Agent .env 与 Express .env。
2. 准备 MySQL，首次初始化业务库；启动 Express 并确认 `http://127.0.0.1:3000/api/health` 可用。
3. 先前台运行 Agent，验证数据库、依赖和配置；确认无误后停止该前台进程，避免与 systemd 抢 8000 端口。
4. 替换 systemd 模板的路径、User、Group，安装服务：

```bash
# 在 /srv/chat-admin 根目录执行；模板已编辑为实际值
sudo cp deploy/systemd/chat-admin-agent.service.example /etc/systemd/system/chat-admin-agent.service
sudo systemctl daemon-reload
sudo systemctl enable --now chat-admin-agent
sudo systemctl status chat-admin-agent --no-pager
sudo journalctl -u chat-admin-agent -n 100 --no-pager
curl http://127.0.0.1:8000/api/agent/health
```

5. 检查 `.env.production` 的 VITE_API_BASE_URL=/api、VITE_USE_MOCK=false 后执行 `npm ci`、`npm run build`，确保 Nginx 工作账号能读取 dist。
6. 替换 Nginx 模板域名/root，确认主配置在 http 中 include `/etc/nginx/conf.d/*.conf`，再安装：

```bash
sudo cp deploy/nginx/chat-admin.conf.example /etc/nginx/conf.d/chat-admin.conf
sudo nginx -t
# 仅在检查成功后重载
sudo systemctl reload nginx
curl -H 'Host: admin.example.com' http://127.0.0.1/api/agent/health
curl -H 'Host: admin.example.com' http://127.0.0.1/api/health
```

有些系统使用 sites-available/sites-enabled；以该服务器实际 include 为准，不要同时加载两个相同站点。`nginx -T` 能查看有效配置，但输出可能包含服务器其他配置，不宜直接公开。

7. 配置 HTTPS。若 Nginx 直接面对公网，在同一站点保留 map/location/root，将业务 server 改为 `listen 443 ssl;` 并设置实际证书和私钥路径，再添加 80 跳转：

```nginx
# 业务 server 中使用，替换实际存在的证书路径
listen 443 ssl;
ssl_certificate /etc/letsencrypt/live/admin.example.com/fullchain.pem;
ssl_certificate_key /etc/letsencrypt/live/admin.example.com/privkey.pem;

# 另一个完整的 80 server，用于跳转；替换域名
server {
    listen 80;
    server_name admin.example.com;
    return 301 https://admin.example.com$request_uri;
}
```

上半段是替换项，不是独立可运行的完整站点文件；证书须先准备。TLS 指令见 [Nginx HTTPS 配置](https://nginx.org/en/docs/http/configuring_https_servers.html)。若外层已有 TLS 负载均衡，入口协议/IP 信任规则应按那条链路调整，不能盲信任来自公网的转发头。

8. 浏览器登录，测试订单查询和预览；确认写入仅在授权的测试数据上验证。查询通过不代表并发确认、模型和远程代码都已经验证。

## 怎样检查 SSE 是否正常

在浏览器完成登录后，可在 Network 观察页面自己的 chat 请求。需要单独测试代理时，使用当前有效 JWT；下面采用 curl 的显式占位变量：

```bash
# 仅在自己的终端设置当前有效 JWT；不要把真实值写进文档或仓库
AGENT_TEST_TOKEN='替换为当前有效JWT'
curl -N http://127.0.0.1/api/agent/chat \
  -H 'Host: admin.example.com' \
  -H "Authorization: Bearer $AGENT_TEST_TOKEN" \
  -H 'Content-Type: application/json' \
  --data '{"message":"查询当前的待支付订单"}'
```

该聊天请求会保存会话与消息。`-N` 让 curl 不自行缓冲，便于观察 session、tool_start、tool_result、delta 和 done。生产已开启 HTTPS 时使用真实 HTTPS 域名地址。

若工具进度及时出现但答案稍后才分片，这是当前应用实现；若全部事件直到末尾一起出现，才重点排查代理缓冲、压缩或其他网关。

## 改动后应该重启谁

| 修改内容 | 生效操作 |
| --- | --- |
| Agent .env / Python 文件 / requirements | 安装新增依赖后重启 Python 服务 |
| systemd .service 文件 | daemon-reload 后 restart |
| Nginx conf | nginx -t 成功后 reload |
| Vue 源码 / .env.production 的 VITE_* | 重新 build 并发布 dist |
| Express .env / 源码 | 重启 Express |
| MySQL compose 初始化密码 | 不能认为改文件就改了已有数据库账号，见 Docker 说明 |

## 常见部署问题

| 现象 | 优先查什么 |
| --- | --- |
| Agent 日志说 8001，实际只能访问 8000 | AGENT_PORT 与启动命令 --port 不一致 |
| 502 | Python/Express 未启动、目标端口错，或容器里的 127.0.0.1 指错位置 |
| /api/agent/health 404 | 转到 Express，或 proxy_pass 尾斜杠改掉了路径前缀 |
| 网页能开，刷新 /agent 404 | 缺 Vue history 的 try_files 回退 |
| API 返回 HTML 而非 JSON/SSE | API location 未匹配，误走了静态页面回退 |
| 401/403 | 真实 JWT、agent:use/业务权限、是否误用前端 mock 登录 |
| 启动立刻失败 | DB_*、数据库表初始化权限、解释器/依赖路径、服务用户权限 |
| 日志/模型查询可用，代码检索失败 | GitHub 出网、git 兜底和缓存目录写权限；GITHUB_TOKEN 当前未接入 |
| 改 .env 不生效 | 改的是 example，未重启，或同名进程环境变量覆盖文件 |
| systemctl 命令不可用 | 当前机器不是 systemd Linux，例如 macOS；模板不能直接安装 |

## 本次模板验证范围

Nginx 模板已在临时目录和随机本机端口验证语法、Python/Express 分流、路径与查询参数保留、认证/追踪头、Vue 路由回退、静态资源 404，以及 POST 请求体和 SSE 进度及时转发；测试上游没有调用真实业务或模型，临时进程验证后已关闭。

Docker compose 通过 config --quiet 格式检查，未因本次说明启动/重置数据库。systemd 模板供 Linux 使用，本次 macOS 环境没有安装或启动它；HTTP 模板也不代表已经部署 HTTPS 证书。
