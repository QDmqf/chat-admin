# ChatAdmin Docker 部署配置详解

本文分两部分：

1. **当前仓库真实存在的 Docker 配置**：只有 MySQL。
2. **如果要把整套系统容器化**：前端、Express、FastAPI Agent、MySQL、Nginx 的推荐配置与逐项说明。

> 结论先行：当前 [`server/docker-compose.yml`](../server/docker-compose.yml) 只负责启动 MySQL 8.4。前端、Express、Python Agent 仍然运行在宿主机上，仓库里没有应用服务的 Dockerfile，也没有全栈 Compose。不要把它误认为“一条命令启动整套系统”。

---

## 1. 当前部署拓扑

```text
浏览器
  │
  ├── Vue 开发服务器 5173（生产环境由 Nginx 提供 dist）
  │
  ├── /api/agent/*  -> FastAPI 8000
  │                      ├── 调 Express 3000 校验 JWT / 读写业务
  │                      └── 连 MySQL 3306 保存 Agent 会话与动作
  │
  └── /api/*        -> Express 3000
                         └── 连 MySQL 3306 读写业务表

MySQL 3306 由 Docker 容器 chat-admin-mysql 提供；
前端、Express、Agent 不是容器。
```

对应端口：

| 组件 | 当前运行方式 | 默认端口 | 是否由 Docker 管理 |
| --- | --- | --- | --- |
| Vue 开发服务器 | `npm run dev` | 5173 | 否 |
| Vue 生产静态文件 | Nginx / 其他静态服务器 | 80 / 443 | 否 |
| Express API | `npm run server:start` | 3000 | 否 |
| FastAPI Agent | `npm run agent:start` | 8000 | 否 |
| MySQL 8.4 | `docker compose -f server/docker-compose.yml up -d` | 3306 | 是 |

因此，当前 Docker 的职责边界是：**只提供数据库运行环境，不构建 Node/Python 镜像，也不代理 HTTP 请求。**

---

## 2. 当前唯一的 Docker 文件

文件：[`server/docker-compose.yml`](../server/docker-compose.yml)

```yaml
services:
  mysql:
    image: mysql:8.4
    container_name: chat-admin-mysql
    restart: unless-stopped
    environment:
      MYSQL_ROOT_PASSWORD: chat_admin_root_2026
      MYSQL_DATABASE: chat_admin
      MYSQL_USER: chat_admin
      MYSQL_PASSWORD: chat_admin_dev_2026
      TZ: Asia/Shanghai
    ports:
      - "3306:3306"
    volumes:
      - chat_admin_mysql_data:/var/lib/mysql
    command:
      - --character-set-server=utf8mb4
      - --collation-server=utf8mb4_unicode_ci
      - --default-time-zone=+08:00
    healthcheck:
      test: ["CMD", "mysqladmin", "ping", "-h", "127.0.0.1", "-u", "root", "-pchat_admin_root_2026"]
      interval: 5s
      timeout: 5s
      retries: 30
      start_period: 20s

volumes:
  chat_admin_mysql_data:
```

### 2.1 `services`

Compose 文件的服务列表。这里只有一个服务 `mysql`，所以 `docker compose up` 只会启动数据库。

### 2.2 `mysql`

服务名。其他容器如果在同一个 Compose 网络中，可以用 `mysql` 作为主机名访问它。当前 Express 和 Python 在宿主机运行，所以它们使用 `127.0.0.1:3306`，不是 `mysql:3306`。

### 2.3 `image: mysql:8.4`

使用官方 MySQL 8.4 镜像。固定大版本可以避免无意中拉到不兼容的新版本；如果要完全可复现，建议进一步固定到具体小版本或 digest。

### 2.4 `container_name: chat-admin-mysql`

固定容器名，便于：

```bash
docker ps --filter name=chat-admin-mysql
docker logs chat-admin-mysql
```

注意：容器名不是数据库名，也不等于 Compose 服务名。设置固定容器名后，这个服务不能简单用 `--scale` 启动多个副本。

### 2.5 `restart: unless-stopped`

容器异常退出时自动重启；手动执行 `docker stop` 后不会被自动拉起。

它**不会**因为健康检查变成 `unhealthy` 就自动重启容器。健康状态主要用于展示，以及给其他 Compose 服务做 `depends_on: condition: service_healthy` 判断。

### 2.6 `environment`

只在 MySQL 容器**首次初始化空数据目录**时，用来创建 root 用户、业务数据库和业务用户。

| 变量 | 当前值 | 作用 |
| --- | --- | --- |
| `MYSQL_ROOT_PASSWORD` | `chat_admin_root_2026` | MySQL root 密码，不是后台 admin 登录密码 |
| `MYSQL_DATABASE` | `chat_admin` | 首次初始化创建的数据库 |
| `MYSQL_USER` | `chat_admin` | 创建的业务数据库用户 |
| `MYSQL_PASSWORD` | `chat_admin_dev_2026` | 业务用户密码 |
| `TZ` | `Asia/Shanghai` | 容器进程时区 |

关键点：

- 这些初始化变量**不会**在已有数据卷上重复生效。改了 Compose 里的密码，但数据卷仍然存在时，MySQL 里的旧密码不会自动改变。
- `MYSQL_ROOT_PASSWORD` 和 `MYSQL_PASSWORD` 是两个不同账号的密码。
- 后台管理系统的 `admin/admin123` 是业务表 `users` 里的账号，和这里完全无关。
- 当前值是开发示例，生产环境必须替换，并通过 secret 或环境变量注入。

### 2.7 `ports: "3306:3306"`

格式是 `主机端口:容器端口`。

- 左边 `3306`：宿主机监听端口。
- 右边 `3306`：容器内 MySQL 端口。

当前写法会把 3306 绑定到宿主机所有网卡。生产环境如果 Express/Python 也在 Docker 网络中，通常不需要把 3306 暴露到宿主机；如果确实要在宿主机调试，建议改成：

```yaml
ports:
  - "127.0.0.1:3306:3306"
```

### 2.8 `volumes: chat_admin_mysql_data:/var/lib/mysql`

把命名卷挂载到 MySQL 的数据目录。

- 容器删除后，数据仍然保存在卷里。
- 重新创建容器时，只要还挂载同一个卷，数据就还在。
- `docker compose down` 默认保留命名卷。
- `docker compose down -v` 会删除卷，数据也会丢失，执行前必须确认。

### 2.9 `command`

覆盖 MySQL 镜像的默认启动参数：

| 参数 | 作用 |
| --- | --- |
| `--character-set-server=utf8mb4` | 服务端默认字符集，支持完整 Unicode |
| `--collation-server=utf8mb4_unicode_ci` | 默认排序/比较规则 |
| `--default-time-zone=+08:00` | 默认时区，和项目日期处理约定一致 |

字符集/排序规则影响新建表；已有表字段仍有自己的定义，不能只靠改这里修复历史表。

### 2.10 `healthcheck`

```yaml
test: ["CMD", "mysqladmin", "ping", "-h", "127.0.0.1", "-u", "root", "-pchat_admin_root_2026"]
```

在容器内执行 `mysqladmin ping`，检查 MySQL 进程是否响应。

| 字段 | 作用 |
| --- | --- |
| `interval: 5s` | 每 5 秒检查一次 |
| `timeout: 5s` | 单次检查最多等 5 秒 |
| `retries: 30` | 连续失败 30 次后标记 unhealthy |
| `start_period: 20s` | 启动宽限期，给初始化留时间 |

注意：

- 健康检查只代表数据库进程可用，**不代表业务表已经建好**。
- 不代表 Express 已启动、Agent 已建表、登录接口可用。
- 业务健康要分别检查：
  - `GET http://127.0.0.1:3000/api/health`
  - `GET http://127.0.0.1:8000/api/agent/health`

### 2.11 顶层 `volumes`

声明命名卷 `chat_admin_mysql_data`。实际 Docker 卷名通常会带 Compose 项目前缀，例如 `chat-admin_chat_admin_mysql_data`；用 `docker volume ls` 可以看到实际名称。

---

## 3. 三处配置如何对应

当前项目有三层配置：Docker MySQL、Express `.env`、Agent `.env`。

### 3.1 数据库连接

| Docker Compose | Express `server/.env` | Agent `agent-service/.env` |
| --- | --- | --- |
| `MYSQL_DATABASE=chat_admin` | `DB_NAME=chat_admin` | `DB_NAME=chat_admin` |
| `MYSQL_USER=chat_admin` | `DB_USER=chat_admin` | `DB_USER=chat_admin` |
| `MYSQL_PASSWORD=...` | `DB_PASSWORD=...` | `DB_PASSWORD=...` |
| `ports` 左侧 `3306` | `DB_PORT=3306` | `DB_PORT=3306` |
| 宿主机访问地址 | `DB_HOST=127.0.0.1` | `DB_HOST=127.0.0.1` |

Express 的示例配置见 [`server/.env.example`](../server/.env.example)，Agent 的示例见 [`agent-service/.env.example`](../agent-service/.env.example)。

### 3.2 服务之间

| 配置 | 位置 | 作用 |
| --- | --- | --- |
| `PORT=3000` | `server/.env` | Express 监听端口 |
| `EXPRESS_API_BASE=http://127.0.0.1:3000/api` | `agent-service/.env` | Agent 调 Express 的根地址，必须保留 `/api` |
| `JWT_SECRET` | `server/.env` | Express 签发/校验 JWT |
| Agent 的 Bearer Token | 浏览器请求 | Agent 把用户 JWT 转发给 Express 校验 |
| `CORS_ORIGIN` | `server/.env` | 允许跨域的前端来源 |
| `CORS_ORIGINS` | `agent-service/.env` | Agent 的跨域来源 |

当前是宿主机进程模式，所以 Agent 用 `127.0.0.1:3000` 访问 Express，用 `127.0.0.1:3306` 访问 MySQL。

如果改成 Docker Compose，服务之间要用**服务名**：

```text
Agent EXPRESS_API_BASE=http://server:3000/api
Express/Agent DB_HOST=mysql
DB_PORT=3306
```

这里的 `server`、`mysql` 是 Compose 服务名，不是宿主机 DNS 名。

### 3.3 前端

| 配置 | 作用 |
| --- | --- |
| `VITE_API_BASE_URL=/api` | 浏览器请求同源 `/api` |
| `VITE_USE_MOCK=false` | 使用真实后端 |
| `vite.config.ts` 的 `/api/agent` | 开发代理到 8000 |
| `vite.config.ts` 的 `/api` | 开发代理到 3000 |

生产环境不是用 Vite 代理，而是由 Nginx 把 `/api/agent/` 转发到 Agent、其余 `/api/` 转发到 Express。

---

## 4. 启动顺序与初始化职责

### 4.1 当前宿主机模式

```bash
# 1. 启动 MySQL 容器
npm run db:up

# 2. 初始化业务表与种子数据
npm run server:db:init

# 3. 启动 Express
npm run server:start

# 4. 启动前端
npm run dev

# 5. 启动 Agent
npm run agent:start
```

检查：

```bash
docker compose -f server/docker-compose.yml ps
curl http://127.0.0.1:3000/api/health
curl http://127.0.0.1:8000/api/agent/health
```

### 4.2 谁创建什么

| 步骤 | 创建内容 |
| --- | --- |
| MySQL 镜像首次启动 | 数据库 `chat_admin`、root 用户、业务用户 `chat_admin` |
| `npm run server:db:init` | `roles`、`users`、`orders`、日志等业务表和种子数据 |
| Agent 启动时的 `db.connect()/init_schema()` | `agent_conversations`、`agent_messages`、`agent_tool_calls`、`agent_pending_actions` |

这份 Compose **没有挂载建表 SQL**，所以：

- `docker compose up -d` 成功，不代表业务表已存在。
- 必须再执行 `npm run server:db:init`。
- Agent 只负责自己的四张表，不负责创建整个数据库。

### 4.3 重置数据的边界

```bash
# 重建业务表并恢复种子数据；不会删除 agent_* 表
npm --prefix server run db:reset

# 清空 Agent 会话/消息/工具记录/待确认动作；不影响业务表
npm run agent:db:clear
```

`server/scripts/reset-db.js` 的 DROP 列表不包含 `agent_*`；这是有意的职责分离。不要把两者混为一个“全量重置”命令。

---

## 5. 常用 Docker 命令

```bash
# 启动 MySQL
npm run db:up

# 查看状态和健康检查
docker compose -f server/docker-compose.yml ps

# 查看 MySQL 日志
docker compose -f server/docker-compose.yml logs -f mysql

# 停止并移除容器，保留命名数据卷
npm run db:down

# 校验 Compose 语法，不启动服务
docker compose -f server/docker-compose.yml config --quiet

# 进入 MySQL
docker exec -it chat-admin-mysql \
  mysql -uchat_admin -pchat_admin_dev_2026 chat_admin
```

危险命令：

```bash
# 删除容器 + 数据卷，数据库数据会丢失
docker compose -f server/docker-compose.yml down -v
```

---

## 6. 为什么当前没有应用服务的 Dockerfile

前端、Express、Agent 现在都以宿主机进程运行，原因是：

- 前端需要 `Vite` 构建，开发时用代理；
- Express 需要 Node.js 和 `server/.env`；
- Agent 需要 Python 虚拟环境、`agent-service/.env`、DeepSeek Key、GitHub 缓存；
- MySQL 是最容易隔离、最适合先容器化的依赖。

当前仓库没有：

- 根目录 `Dockerfile`
- `server/Dockerfile`
- `agent-service/Dockerfile`
- 全栈 `docker-compose.yml`
- 运行 Nginx 的容器

因此，**当前 Docker 不是完整部署方案**。如果服务器只安装了 Docker，不能只靠现有文件启动整个项目。

---

## 7. 全栈 Docker 蓝图（建议，尚未落地）

下面是推荐的容器拓扑。它是设计蓝本，不是当前仓库已启用的配置。

```text
                         ┌──────────────────────────┐
浏览器 ── 80/443 ───────▶ │ web (Nginx + Vue dist)   │
                         │  /api/agent/ -> agent    │
                         │  /api/       -> server   │
                         └────────────┬─────────────┘
                                      │ frontend 网络
                         ┌────────────┴─────────────┐
                         │ server (Express 3000)    │
                         │ agent  (FastAPI 8000)    │
                         └────────────┬─────────────┘
                                      │ backend 网络
                         ┌────────────┴─────────────┐
                         │ mysql (MySQL 8.4:3306)   │
                         └──────────────────────────┘
```

只有 `web` 对宿主机暴露端口。MySQL、Express、Agent 使用内部网络和 `expose`，不直接暴露公网。

### 7.1 服务职责

| 服务 | 镜像/构建 | 对外端口 | 职责 |
| --- | --- | --- | --- |
| `web` | 多阶段 Node 构建 + Nginx | `8080:80` 或 `80:80` | 提供 Vue 静态文件，反代 `/api` |
| `server` | `server/Dockerfile` | 内部 3000 | Express 业务 API、JWT、业务表 |
| `agent` | `agent-service/Dockerfile` | 内部 8000 | FastAPI、LangChain、SSE、Agent 表 |
| `mysql` | `mysql:8.4` | 内部 3306 | 业务表 + Agent 表 |

### 7.2 推荐 Compose

建议放在 `deploy/docker/docker-compose.yml`，并配套一个同目录 `.env`（不要提交真实密钥）。

```yaml
name: chat-admin

services:
  mysql:
    image: mysql:8.4
    restart: unless-stopped
    environment:
      MYSQL_ROOT_PASSWORD: ${MYSQL_ROOT_PASSWORD}
      MYSQL_DATABASE: chat_admin
      MYSQL_USER: chat_admin
      MYSQL_PASSWORD: ${MYSQL_PASSWORD}
      TZ: Asia/Shanghai
    volumes:
      - mysql_data:/var/lib/mysql
    command:
      - --character-set-server=utf8mb4
      - --collation-server=utf8mb4_unicode_ci
      - --default-time-zone=+08:00
    healthcheck:
      test:
        [
          "CMD-SHELL",
          "mysqladmin ping -h 127.0.0.1 -uroot -p$$MYSQL_ROOT_PASSWORD --silent",
        ]
      interval: 5s
      timeout: 5s
      retries: 30
      start_period: 20s
    networks:
      - backend

  server:
    build:
      context: ../../server
      dockerfile: Dockerfile
    restart: unless-stopped
    env_file:
      - ../../server/.env.docker
    environment:
      NODE_ENV: production
      PORT: 3000
      DB_HOST: mysql
      DB_PORT: 3306
      CORS_ORIGIN: ${PUBLIC_ORIGIN}
    depends_on:
      mysql:
        condition: service_healthy
    expose:
      - "3000"
    healthcheck:
      test:
        [
          "CMD",
          "node",
          "-e",
          "fetch('http://127.0.0.1:3000/api/health').then(r=>process.exit(r.ok?0:1)).catch(()=>process.exit(1))",
        ]
      interval: 10s
      timeout: 5s
      retries: 12
      start_period: 30s
    networks:
      - frontend
      - backend

  agent:
    build:
      context: ../../agent-service
      dockerfile: Dockerfile
    restart: unless-stopped
    env_file:
      - ../../agent-service/.env.docker
    environment:
      DB_HOST: mysql
      DB_PORT: 3306
      EXPRESS_API_BASE: http://server:3000/api
      REPO_CACHE_DIR: /app/.cache/chat-admin-repo
      CORS_ORIGINS: ${PUBLIC_ORIGIN}
    depends_on:
      mysql:
        condition: service_healthy
      server:
        condition: service_healthy
    expose:
      - "8000"
    volumes:
      - agent_cache:/app/.cache
    healthcheck:
      test:
        [
          "CMD",
          "python",
          "-c",
          "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/agent/health', timeout=3)",
        ]
      interval: 10s
      timeout: 5s
      retries: 12
      start_period: 30s
    networks:
      - frontend
      - backend

  web:
    build:
      context: ../..
      dockerfile: deploy/docker/Dockerfile.web
      args:
        VITE_API_BASE_URL: /api
        VITE_USE_MOCK: "false"
        VITE_APP_TITLE: ChatAdmin 智能运营管理台
    restart: unless-stopped
    ports:
      - "8080:80"
    depends_on:
      server:
        condition: service_healthy
      agent:
        condition: service_healthy
    networks:
      - frontend

volumes:
  mysql_data:
  agent_cache:

networks:
  frontend:
  backend:
```

### 7.3 Compose 逐项说明

#### `name: chat-admin`

Compose 项目名。它会影响默认网络名、卷名前缀和 `docker compose ps` 的显示。固定项目名可以避免在不同目录执行时生成不同前缀。

#### `mysql`

- 不再写 `container_name`，让 Compose 管理容器名，便于多环境。
- 不再映射 `3306:3306`，只在 `backend` 网络内提供 `mysql:3306`。
- `MYSQL_ROOT_PASSWORD`、`MYSQL_PASSWORD` 从 `.env` 插值，不写死在 Compose 文件里。
- `healthcheck` 通过 `MYSQL_ROOT_PASSWORD` 环境变量取密码；`$$` 是 Compose 转义，容器内实际是 `$MYSQL_ROOT_PASSWORD`。
- 数据卷 `mysql_data` 必须保留。

#### `server`

- `build.context: ../../server`：以 `server/` 为构建上下文，镜像里只包含服务端代码。
- `env_file: ../../server/.env.docker`：JWT、数据库密码等配置从文件注入。
- `environment` 中的值优先级高于 `env_file`，所以 `DB_HOST=mysql` 会覆盖文件里的 `127.0.0.1`。
- `depends_on.mysql.condition: service_healthy`：MySQL 健康后再启动 Express。
- `expose` 只在 Compose 网络内暴露，不发布到宿主机。
- `healthcheck` 调 `/api/health`，它还会检查数据库连接。
- `frontend` 网络给 web 访问；`backend` 网络给 MySQL 访问。

#### `agent`

- `build.context: ../../agent-service`。
- `EXPRESS_API_BASE=http://server:3000/api`：容器内用服务名，不是 `127.0.0.1`。
- `DB_HOST=mysql`：Agent 的表和业务表默认在同一个 MySQL 库。
- `REPO_CACHE_DIR=/app/.cache/chat-admin-repo`：容器内绝对路径；挂载命名卷，避免每次重建都重新下载 GitHub 快照。
- 依赖 MySQL 和 server 都健康；Agent 启动时会建 `agent_*` 表。
- `healthcheck` 访问 `/api/agent/health`；它不检查 DeepSeek Key 是否有效。
- `frontend` 网络给 web 代理；`backend` 网络给 MySQL 和 server。

#### `web`

- 构建上下文是项目根目录，因为要复制前端源码和 `deploy/nginx` 配置。
- `args` 是构建参数，`VITE_API_BASE_URL=/api` 会在 `vite build` 时写入前端 bundle。
- `ports: "8080:80"` 把容器 Nginx 的 80 映射到宿主机 8080；生产通常由外层 TLS 终止 443，或者改成 `80:80`。
- 依赖 server/agent 健康，避免页面先起来但 API 全 502。

#### `volumes` 与 `networks`

- `mysql_data`：数据库持久化，必须备份。
- `agent_cache`：GitHub 远程代码快照缓存，可重建，但重建后第一次检索会重新下载。
- `frontend`：web ↔ server/agent。
- `backend`：server/agent ↔ mysql。
- 没有把 `backend` 设为 `internal: true`，因为 Agent 还要访问 DeepSeek API 和 GitHub；如果设置 internal，需要额外出口代理。

### 7.4 构建上下文与 `.dockerignore`

三个构建上下文都应排除不需要进镜像的内容。

根目录 `.dockerignore`：

```text
.git
.gitignore
node_modules
dist
coverage
.env
.env.*
!.env.example
agent-service
server
docs
*.log
```

`server/.dockerignore`：

```text
node_modules
.env
.env.*
!.env.example
*.log
```

`agent-service/.dockerignore`：

```text
.venv
.env
.env.*
!.env.example
.cache
.pycache
__pycache__
*.pyc
*.log
```

注意：web 的构建上下文需要 `deploy/nginx` 和 `src`，所以根 `.dockerignore` 不能把 `deploy` 排除；如果排除，Dockerfile 里的 `COPY deploy/nginx/...` 会失败。

### 7.5 Web Dockerfile

建议文件：`deploy/docker/Dockerfile.web`

```dockerfile
# 构建阶段：安装前端依赖并生成 dist
FROM node:22-bookworm-slim AS build
WORKDIR /app

# Vite 在构建时读取这些变量，而不是运行时读取。
ARG VITE_API_BASE_URL=/api
ARG VITE_USE_MOCK=false
ARG VITE_APP_TITLE="ChatAdmin 智能运营管理台"
ENV VITE_API_BASE_URL=$VITE_API_BASE_URL
ENV VITE_USE_MOCK=$VITE_USE_MOCK
ENV VITE_APP_TITLE=$VITE_APP_TITLE

COPY package.json package-lock.json ./
RUN npm ci

COPY . .
RUN npm run build

# 运行阶段：只保留静态产物和 Nginx
FROM nginx:1.27-alpine
COPY deploy/nginx/chat-admin.docker.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
```

说明：

- 使用多阶段构建，最终镜像不带 Node、源码和 `node_modules`。
- `npm ci` 使用 lockfile，保证依赖版本一致。
- `npm run build` 会执行 `vue-tsc` 和 `vite build`。
- 运行阶段只复制 `dist`，镜像更小。
- 需要新建 `deploy/nginx/chat-admin.docker.conf`，或把现有 `chat-admin.conf.example` 改成容器版。

### 7.6 Server Dockerfile

建议文件：`server/Dockerfile`

```dockerfile
FROM node:22-bookworm-slim
WORKDIR /app
ENV NODE_ENV=production

COPY package.json package-lock.json ./
RUN npm ci --omit=dev

COPY src ./src
COPY sql ./sql
COPY scripts ./scripts
COPY docker-entrypoint.sh /usr/local/bin/chatadmin-entrypoint
RUN chmod +x /usr/local/bin/chatadmin-entrypoint

USER node
EXPOSE 3000
ENTRYPOINT ["chatadmin-entrypoint"]
CMD ["node", "src/app.js"]
```

`server/docker-entrypoint.sh`：

```sh
#!/bin/sh
set -e

# 容器启动时初始化业务表；已初始化会自动跳过。
node scripts/init-db.js
exec "$@"
```

说明：

- `npm ci --omit=dev` 只安装运行依赖。
- 不复制 `.env`，配置由 Compose 注入。
- `ENTRYPOINT` 先执行初始化，再用 `exec` 把 PID 1 交给 Node，保证 SIGTERM 能正确传到 Express。
- 如果数据库尚未就绪，`init-db.js` 会失败，容器退出；`restart: unless-stopped` 会重试。也可以把等待逻辑放进 entrypoint，但不要用固定 `sleep` 代替健康检查。
- `USER node` 使用镜像内置非 root 用户；如果挂载目录需要写权限，要额外处理。

### 7.7 Agent Dockerfile

建议文件：`agent-service/Dockerfile`

```dockerfile
FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# git 用于仓库 clone 兜底；archive 下载主要走 HTTPS。
RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates git \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY sql ./sql
COPY scripts ./scripts

RUN useradd --create-home --uid 10001 appuser \
    && mkdir -p /app/.cache \
    && chown -R appuser:appuser /app
USER appuser

EXPOSE 8000
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1", "--proxy-headers", "--forwarded-allow-ips", "*"]
```

说明：

- `requirements.txt` 已固定 LangChain/FastAPI 版本。
- 不复制 `.env`、`.venv`、`.cache`。
- 使用非 root 用户 `appuser`；`/app/.cache` 需要可写，所以先创建并 chown。
- `--workers 1`：当前聊天防重集合在进程内，单 worker 才能保持该行为；动作确认另有 MySQL 共享锁。
- `--proxy-headers --forwarded-allow-ips "*"`：信任 Compose 网络中 Nginx 的转发头。若网络边界更复杂，应限制为实际代理网段，而不是无脑信任所有来源。
- 生产环境建议把 `uvicorn` 放在容器最前台，由 Docker 管理进程。

### 7.8 容器版 Nginx 配置

建议文件：`deploy/nginx/chat-admin.docker.conf`

```nginx
map $http_x_request_id $chatadmin_request_id {
    default $http_x_request_id;
    ""      $request_id;
}

server {
    listen 80;
    server_name _;

    root /usr/share/nginx/html;
    index index.html;
    client_max_body_size 1m;

    # Agent 必须放在更具体的 /api/agent/ 前缀
    location ^~ /api/agent/ {
        proxy_pass http://agent:8000;
        proxy_http_version 1.1;
        proxy_set_header Connection "";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header Authorization $http_authorization;
        proxy_set_header X-Request-Id $chatadmin_request_id;

        # SSE：不缓冲、不缓存、不压缩
        proxy_buffering off;
        proxy_cache off;
        gzip off;
        proxy_connect_timeout 5s;
        proxy_read_timeout 300s;
        proxy_send_timeout 300s;
        send_timeout 300s;
    }

    location ^~ /api/ {
        proxy_pass http://server:3000;
        proxy_http_version 1.1;
        proxy_set_header Connection "";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header Authorization $http_authorization;
        proxy_set_header X-Request-Id $chatadmin_request_id;
        proxy_connect_timeout 5s;
        proxy_read_timeout 60s;
    }

    location /assets/ {
        try_files $uri =404;
    }

    location / {
        try_files $uri $uri/ /index.html;
    }
}
```

关键点：

- `proxy_pass http://agent:8000;` 不带路径，保留原始 `/api/agent/...`。
- `/api/agent/` 必须写在 `/api/` 前面，否则会被 Express 抢走。
- SSE 必须关闭 `proxy_buffering`，否则前端会等事件攒批，看起来像“卡住”。
- `Authorization` 必须透传，Agent 要用用户 JWT 调 Express。
- `X-Request-Id` 用于把浏览器、Nginx、Express、Agent 日志串起来。
- `server_name _` 适合容器内部默认站点；公网域名和 HTTPS 由外层入口配置。

如果 Agent 容器重建后 Nginx 仍返回 502，可能是 Nginx 缓存了旧容器 IP。重启 `web` 容器或执行 `nginx -s reload` 即可。生产环境也可以用 Docker DNS resolver + 变量代理，但配置会更复杂。

### 7.9 全栈启动顺序

以下命令假设已经按本文创建了 `deploy/docker/docker-compose.yml`、三个 Dockerfile、Nginx 容器配置和 `.dockerignore`。这些文件目前还没有落地。

```bash
# 1. 准备配置（不要提交真实密钥）
# deploy/docker/.env 需要手动创建，至少包含：
#   MYSQL_ROOT_PASSWORD=...
#   MYSQL_PASSWORD=...
#   PUBLIC_ORIGIN=https://admin.example.com
cp server/.env.example server/.env.docker
cp agent-service/.env.example agent-service/.env.docker

# 2. 修改密码、JWT_SECRET、DEEPSEEK_API_KEY、PUBLIC_ORIGIN

# 3. 构建并启动
docker compose -f deploy/docker/docker-compose.yml up -d --build

# 4. 查看状态
docker compose -f deploy/docker/docker-compose.yml ps

# 5. 检查
curl http://127.0.0.1:8080/
curl http://127.0.0.1:8080/api/health
curl http://127.0.0.1:8080/api/agent/health
```

初始化流程：

1. MySQL 空数据目录 → 创建数据库和用户。
2. `server` 容器启动 → `init-db.js` 建业务表/种子。
3. `agent` 容器启动 → `db.connect()/init_schema()` 建四张 `agent_*` 表。
4. `web` 容器启动 → Nginx 提供页面和代理。

---

## 8. 环境变量对照表

### 8.1 当前宿主机模式

| 变量 | 文件 | 当前值/说明 |
| --- | --- | --- |
| `DB_HOST` | `server/.env`、`agent-service/.env` | `127.0.0.1` |
| `DB_PORT` | 同上 | `3306` |
| `DB_USER` | 同上 | `chat_admin` |
| `DB_PASSWORD` | 同上 | 与 Compose 的 `MYSQL_PASSWORD` 一致 |
| `DB_NAME` | 同上 | `chat_admin` |
| `PORT` | `server/.env` | `3000` |
| `JWT_SECRET` | `server/.env` | 必须替换 |
| `EXPRESS_API_BASE` | `agent-service/.env` | `http://127.0.0.1:3000/api` |
| `DEEPSEEK_API_KEY` | `agent-service/.env` | 为空时 mock |
| `CORS_ORIGIN` | `server/.env` | `http://localhost:5173,...` |
| `CORS_ORIGINS` | `agent-service/.env` | 同上 |

### 8.2 全栈 Docker 模式

| 变量 | 值 | 原因 |
| --- | --- | --- |
| `DB_HOST` | `mysql` | Compose 服务名 |
| `DB_PORT` | `3306` | 容器内端口 |
| `EXPRESS_API_BASE` | `http://server:3000/api` | Compose 服务名 |
| `PORT` | `3000` | Express 容器内监听 |
| `CORS_ORIGIN` | `https://admin.example.com` | 浏览器实际来源 |
| `CORS_ORIGINS` | `https://admin.example.com` | Agent 浏览器来源 |
| `REPO_CACHE_DIR` | `/app/.cache/chat-admin-repo` | 容器绝对路径 |
| `PUBLIC_ORIGIN` | `https://admin.example.com` | Compose 插值给 CORS |

生产环境同源访问时，浏览器不会触发跨域，但 CORS 仍建议配成真实域名，避免以后拆分域名时踩坑。

---

## 9. 安全与生产注意事项

### 9.1 不要直接使用当前开发 Compose 上公网

当前 `server/docker-compose.yml` 有开发密码、root 密码和 `3306:3306` 全接口绑定，适合本地开发，不适合公网生产。

### 9.2 数据库

- 生产不要暴露 `3306` 到公网，最好只在 backend 网络内。
- 使用强密码，不要提交 `.env`、`server/.env.docker`、`agent-service/.env.docker`、`deploy/docker/.env`。
- 根 `.gitignore` 已为这些路径增加忽略规则，只保留 `.env.example`；新增配置文件后仍要检查 `git status`。
- `MYSQL_ROOT_PASSWORD` 只用于初始化/管理，业务服务使用 `chat_admin`。
- 定期备份 `mysql_data` 卷。
- 修改已有数据卷的密码不会自动生效，必须用 SQL/管理工具改。

### 9.3 JWT 与 Agent Key

- `JWT_SECRET` 使用 `openssl rand -hex 32` 生成，至少 32 字节随机值。
- `DEEPSEEK_API_KEY` 只放在服务器环境/secret，不写进镜像、不提交 Git。
- Agent 不直接信任前端传来的权限；它仍调用 Express `/auth/profile` 校验身份。
- 写操作最终权限由 Express 再校验，Python 工具过滤只是第一层。

### 9.4 容器

- 应用容器尽量非 root（示例已用 `node`/`appuser`）。
- 固定镜像版本，避免 `latest` 漂移。
- 只发布 `web` 端口；server/agent/mysql 不发布。
- 为容器设置日志轮转，避免日志占满磁盘。
- 镜像扫描、依赖升级要纳入维护流程。

### 9.5 HTTPS

Compose 示例只监听 80，适合本机/内网验证。公网需要：

- 外层 Nginx/Caddy/Traefik 终止 TLS；或
- 在 `web` 挂载证书并监听 443；或
- 云负载均衡器终止 TLS 后转发到 8080。

同时要正确设置 `X-Forwarded-Proto`、`Host`，并让 Express `trust proxy` 与真实代理链匹配。

---

## 10. 备份、恢复与升级

以下命令以当前 Compose 的固定容器名 `chat-admin-mysql` 为例。全栈 Compose 没有设置 `container_name`，把 `docker exec chat-admin-mysql` 换成 `docker compose -f deploy/docker/docker-compose.yml exec -T mysql` 即可。

### 10.1 备份

```bash
docker exec chat-admin-mysql \
  mysqldump -uroot -p"$MYSQL_ROOT_PASSWORD" \
  --single-transaction --routines --triggers chat_admin \
  > chat_admin_$(date +%Y%m%d_%H%M%S).sql
```

### 10.2 恢复

```bash
docker exec -i chat-admin-mysql \
  mysql -uroot -p"$MYSQL_ROOT_PASSWORD" chat_admin \
  < chat_admin_20261129_120000.sql
```

### 10.3 升级

```bash
# 1. 备份
# 2. 拉取/构建新镜像
docker compose -f deploy/docker/docker-compose.yml build

# 3. 重建容器；数据卷保留
docker compose -f deploy/docker/docker-compose.yml up -d

# 4. 检查健康
docker compose -f deploy/docker/docker-compose.yml ps
curl http://127.0.0.1:8080/api/health
```

如果新版本包含数据库迁移，要在重建前执行迁移脚本，并确认回滚方案。当前项目的业务表由 `schema.sql`/`seed.sql` 初始化，不是完整的版本化迁移系统。

---

## 11. 常见问题

### Q1：`npm run db:up` 后登录报“数据库表不存在”

只启动了 MySQL，没有执行：

```bash
npm run server:db:init
```

### Q2：改了 Compose 里的密码，但服务连不上

已有数据卷不会重新执行 `MYSQL_PASSWORD` 初始化。需要用旧密码进入 MySQL 修改用户密码，或明确接受重建数据卷的后果。

### Q3：Agent 启动报数据库连接失败

检查：

- MySQL 是否 healthy；
- `DB_HOST/DB_PORT` 是否正确；
- Agent 和 Express 是否指向同一个库；
- 数据卷是否是旧的、密码是否已变化。

### Q4：页面能打开，但 `/api` 502

- Express 是否启动；
- Nginx 的 `proxy_pass` 是否指向 `server:3000`；
- 容器是否在同一个 frontend 网络；
- `docker compose logs server` 是否有启动错误。

### Q5：Agent 能查订单，但代码检索失败

- Agent 容器是否能访问 `codeload.github.com`；
- `agent_cache` 卷是否可写；
- 是否被代理/防火墙拦截；
- 查看 Agent 日志中的 GitHub 请求错误。

### Q6：SSE 聊天一直没有增量

- Nginx 是否关闭 `proxy_buffering`；
- 是否经过会缓冲响应的外层网关；
- `proxy_read_timeout` 是否足够；
- 浏览器 Network 面板看 `text/event-stream` 是否持续接收。

### Q7：`down -v` 后数据没了

`-v` 会删除命名卷。恢复只能靠备份；这是 Docker 数据卷的正常行为。

---

## 12. 文件清单

### 当前已有

| 路径 | 作用 |
| --- | --- |
| [`server/docker-compose.yml`](../server/docker-compose.yml) | 当前唯一 Docker 配置，启动 MySQL |
| [`server/.env.example`](../server/.env.example) | Express 环境变量模板 |
| [`agent-service/.env.example`](../agent-service/.env.example) | Agent 环境变量模板 |
| [`deploy/nginx/chat-admin.conf.example`](../deploy/nginx/chat-admin.conf.example) | 宿主机 Nginx 模板，不是 Docker 配置 |
| [`deploy/systemd/chat-admin-agent.service.example`](../deploy/systemd/chat-admin-agent.service.example) | 宿主机 systemd 模板，不是 Docker 配置 |
| [`docs/agent/docker-explained.md`](agent/docker-explained.md) | 现有 MySQL Compose 的补充说明 |
| [`docs/agent/deployment.md`](agent/deployment.md) | Python/Nginx/systemd 部署详解 |

### 全栈 Docker 需要新增（本文建议，尚未落地）

| 路径 | 作用 |
| --- | --- |
| `deploy/docker/docker-compose.yml` | 编排 web/server/agent/mysql |
| `deploy/docker/Dockerfile.web` | 前端多阶段构建 + Nginx |
| `server/Dockerfile` | Express 镜像 |
| `server/docker-entrypoint.sh` | 初始化业务表后启动 Node |
| `agent-service/Dockerfile` | FastAPI + LangChain 镜像 |
| `deploy/nginx/chat-admin.docker.conf` | 容器内 Nginx 反代配置 |
| `deploy/docker/.env.example` | 全栈 Compose 的密码/域名模板 |
| 根 `.dockerignore`、`server/.dockerignore`、`agent-service/.dockerignore` | 控制构建上下文 |

---

## 13. 一句话总结

- **现在**：Docker 只跑 MySQL；应用三件套仍在宿主机。
- **要全栈 Docker**：需要额外构建 web/server/agent 三个镜像，并用 Nginx 容器统一入口；MySQL 仍用命名卷持久化。
- **最关键的边界**：容器内服务名是 `mysql`、`server`、`agent`，不能再写 `127.0.0.1`；SSE 必须关闭代理缓冲；数据库密码只在空数据卷首次初始化时生效。
