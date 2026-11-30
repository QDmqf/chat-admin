# ChatAdmin 本地 Docker 全栈部署

本目录与根目录 compose.yaml 已完成前端、Express、Python Agent、独立 MySQL 的本地容器部署，并包含一个首次建表任务。默认访问 **http://localhost:8080**。

本机已生成被 Git 忽略的 `deploy/docker/.env`，数据库密码和 JWT_SECRET 随机生成。新库没有导入旧开发库的数据；原 5173/3000/8000 服务与主机 3306 数据库不需要停止。

需要从编码一直练习到部署，请看 [分步开发部署手册](../../docs/agent/rebuild-workbook.md)。其中部署章节使用独立练习项目、镜像和端口，不会将本页的当前环境当成练习目标。

## 服务与文件

| 服务 | 用途 | 主机入口 |
| --- | --- | --- |
| web | 构建后的 Vue 与 Nginx，代理两路 API | 127.0.0.1:8080 |
| server | Express 业务 API，内部 3000 | 不单独发布 |
| agent | Python Agent，内部 8000 | 不单独发布 |
| mysql | 独立 MySQL 8.4，内部 3306 | 不单独发布 |
| db-init | 执行一次 scripts/init-db.js | 无；成功后 Exited(0) 正常 |

| 文件 | 做什么 |
| --- | --- |
| [根 compose.yaml](../../compose.yaml) | 服务、构建参数、网络、卷、健康依赖和日志保留 |
| Dockerfile.frontend | Node 构建 Vue，最终镜像保留 Nginx 和 dist |
| Dockerfile.server | Express 生产依赖、src/scripts/sql，业务与初始化共用 |
| Dockerfile.agent | Python 固定依赖、app/sql、CA 证书及 git，普通账号运行 |
| nginx.conf | 静态文件、Vue 路由、两路 API、SSE 和运行时 DNS |
| .env.example | 不含真实秘密的配置模板 |
| 根 .dockerignore | 排除本机依赖、缓存、私有环境文件等 |

## 启动和日常操作

以下命令都在 chat-admin 根目录执行。Compose 项目默认名为 chat-admin-local，与旧的数据库开发环境分开：

```bash
# 检查语法和必填参数，不输出真实密码
docker compose --env-file deploy/docker/.env -f compose.yaml config --quiet
# 构建/更新镜像并启动，等待健康检查通过
docker compose --env-file deploy/docker/.env -f compose.yaml up -d --build --wait --wait-timeout 180
# 查看四个服务与已经退出的初始化任务
docker compose --env-file deploy/docker/.env -f compose.yaml ps -a
# 查看日志，Ctrl+C 仅退出日志跟踪
docker compose --env-file deploy/docker/.env -f compose.yaml logs -f server agent
# 停止新栈并保留容器、网络与数据卷
docker compose --env-file deploy/docker/.env -f compose.yaml stop
# 移除新栈容器和网络，保留命名数据卷
docker compose --env-file deploy/docker/.env -f compose.yaml down
```

已有三个 `:local` 镜像和 mysql:8.4 时，可用以下方式避免重新构建/拉取，适合当前机器快速启动：

```bash
docker compose --env-file deploy/docker/.env -f compose.yaml up -d --no-build --pull never --wait --wait-timeout 180
```

访问 `http://localhost:8080`，新库默认演示账号 admin/admin123、operator/operator123。这些是应用账号，与 .env 中随机生成的数据库密码/JWT_SECRET 不同。

## 本地前端开发也连接此 Docker 环境

在宿主机执行 `npm run dev`，访问 `http://localhost:5173`。项目 .env.development 默认将 DEV_API_PROXY_TARGET 与 DEV_AGENT_PROXY_TARGET 都设为 `http://127.0.0.1:8080`；VITE_API_BASE_URL 保持 `/api`，因此普通请求与 SSE 都通过 Vite、Docker Nginx 进入同一新栈，无需发布容器后端端口。

5173 保留 Vue 热更新，8080 提供构建后的页面；二者使用同一数据库和 JWT 签发配置，但浏览器按来源分别保存登录态。旧开发令牌可能被新服务拒绝，重新登录即可。改 Docker 映射的 WEB_PORT 后，也要同步这两个开发代理地址并重启 Vite。

如需调试本机独立后端，可显式将两个目标分别设为 3000 和 8000。不要将 VITE_API_BASE_URL 改为 Docker 服务名，浏览器无法解析内部 server/agent。

## 首次在其他机器使用

先从模板创建实际配置，已有 .env 时应编辑，不能覆盖：

```bash
# 仅当实际配置文件尚不存在时执行
cp deploy/docker/.env.example deploy/docker/.env
chmod 600 deploy/docker/.env
# 为数据库 root、普通用户和 JWT 分别生成随机值，填入对应字段
openssl rand -hex 32
```

将 MYSQL_ROOT_PASSWORD、DB_PASSWORD、JWT_SECRET 三个占位值换成自己的值，再执行启动命令。不要把真实 .env 提交到 Git，也不把它复制进镜像。

首次建新卷会初始化 MySQL 账户，db-init 等 MySQL 的 SELECT 1 检查成功后建业务表；server 等 db-init 成功退出，agent 等 server 健康，最后 web 等两个后端健康。Agent 启动时创建自己的四张 agent_* 表。

init-db.js 发现 roles 已存在就跳过种子，因此重复 up 不重置业务数据；它不是完整数据库迁移系统，不能自动修复半途初始化或升级已有表。

## 基础镜像和本机网络

Dockerfile 默认使用 Docker Hub 的官方镜像，可通过以下参数替换同版本镜像源：

- NODE_IMAGE：默认 node:22-bookworm-slim。
- NGINX_IMAGE：默认 nginx:1.28-alpine。
- PYTHON_IMAGE：默认 python:3.11-slim-bookworm。
- MYSQL_IMAGE：默认 mysql:8.4，用于 Compose 数据库。

本机 Docker Hub 认证端点曾连接失败，实际 .env 的前三项已使用同版本官方 ECR Public 地址；MySQL 使用已有本地镜像。没有修改 Docker 全局镜像源。替换基础镜像需保持版本、包管理器和健康检查工具兼容。

三个镜像也可单独构建：

```bash
docker build --build-arg NODE_IMAGE=public.ecr.aws/docker/library/node:22-bookworm-slim --build-arg NGINX_IMAGE=public.ecr.aws/docker/library/nginx:1.28-alpine -f deploy/docker/Dockerfile.frontend -t chat-admin-frontend:local .
docker build --build-arg NODE_IMAGE=public.ecr.aws/docker/library/node:22-bookworm-slim -f deploy/docker/Dockerfile.server -t chat-admin-server:local .
docker build --build-arg PYTHON_IMAGE=public.ecr.aws/docker/library/python:3.11-slim-bookworm -f deploy/docker/Dockerfile.agent -t chat-admin-agent:local .
```

构建上下文是项目根目录的点，不是 deploy/docker 目录。前端构建执行类型检查和 Vite build；后端构建只安装/打包，不初始化数据库。

## 环境变量与内部地址

Compose 的 --env-file 为配置中的变量提供值，再由 environment 显式注入服务；不是将整个私有文件暴露给所有容器。

| 设置 | 含义 |
| --- | --- |
| WEB_PORT | 本机入口端口，默认 8080；改变时同步 CORS 来源配置 |
| APP_SUBNET | 独立容器网段，默认 172.30.240.0/24；也供 Agent 限定代理头信任范围 |
| DB_NAME/USER/PASSWORD | 新库和应用数据库账号；两个后端由共享配置使用同一份值 |
| MYSQL_ROOT_PASSWORD | 数据库 root 密码，与应用普通用户不同 |
| JWT_SECRET | Express 签发登录令牌的秘密，不是登录密码 |
| LLM_MODE、DEEPSEEK_* | 模型模式与密钥；当前新栈未复制旧 Key，实际为 mock |
| GITHUB_REPO_URL/BRANCH | 远程代码来源 |
| REPO_CACHE_TTL_SECONDS | 缓存访问时的刷新周期 |

内部固定地址由 compose 管理：DB_HOST=mysql、DB_PORT=3306、EXPRESS_API_BASE=http://server:3000/api。浏览器只知道 `/api`，不能把 server/agent 这些内部名字当作浏览器域名。

Agent 的 FORWARDED_ALLOW_IPS 与 APP_SUBNET 一致，只信任受控应用网络。APP_SUBNET 与本机已有 Docker/VPN 网络冲突时，应换不重叠网段并重新创建新栈网络。

## 启用真实模型

当前新环境无模型 Key，以 mock 规则规划器启动；查询、会话与预览仍使用真实的新数据库和 Express。要使用真实模型，在私有 .env 填入 DEEPSEEK_API_KEY，确认 base_url/model，并保持 LLM_MODE=auto 或 deepseek，然后：

```bash
# up 会应用新的容器环境；仅 restart 不会重新加载 Compose 环境变量
docker compose --env-file deploy/docker/.env -f compose.yaml up -d --no-build agent
curl http://127.0.0.1:8080/api/agent/health
```

配置 Key 非空时 mode 应为 deepseek、engine 为 langchain；这不证明远程 Key 和网络必然有效，真实问答还需单独验证。

## 数据卷和重启

默认创建 `chat-admin-local_mysql_data` 与 `chat-admin-local_repo_cache`。前者保存新栈数据库，后者挂到 `/var/cache/chat-admin`。

Agent 的 repo 位于缓存卷内的子目录 `/var/cache/chat-admin/repo`，可安全用临时兄弟目录替换；UID/GID 10001 已有初始写权限。不要把卷直接挂到需要被替换的 repo 子目录。

普通 down 不带 -v 会保留数据卷。改变 Compose 项目名会使用另一套卷；不要把“换项目名后看不到旧数据”误判为原数据丢失。已有数据卷的数据库密码不会因编辑 .env 自动改变，需先按数据库账户管理规则处理。

本次没有迁移旧库。若要使用旧的订单、用户和助手历史，另行选择备份/导入或复用已有库，不给两个 MySQL 容器共享同一个正在使用的数据目录。

## 验证命令和结果

```bash
curl http://127.0.0.1:8080/healthz
curl http://127.0.0.1:8080/api/health
curl http://127.0.0.1:8080/api/agent/health
# 查看首次初始化结果，正常为退出码 0
docker compose --env-file deploy/docker/.env -f compose.yaml logs db-init
```

镜像阶段已通过 Linux arm64 构建、依赖与普通账号检查，以及隔离 DNS/SSE/缓存测试。本次新栈已验证：页面和 Vue 路由、双健康接口、真实登录与 JWT、匿名请求拒绝、15 项工具元信息、mock 订单查询/SSE/消息保存、重复 up 不重置记录，以及 Agent 重启后取回原会话。

真实模型、GitHub 出网、角色/订单正式写入未在本次新栈验证中执行；本次只新增测试登录和助手查询记录，没有创建业务订单。amd64 镜像尚未构建验证。

## 后续修改怎样生效

- Vue/Node/Python 源码或依赖改变：重新 up --build；不要只 restart 旧镜像。
- 私有 .env 改变：up 重建受影响的服务容器；构建参数变更还需 --build。
- Nginx 配置改变：重建 frontend 镜像并更新 web。
- 数据库表结构改变：设计迁移，不用删除卷来代替升级。

更多背景见 [全栈实施方案](../../docs/agent/docker-fullstack-plan.md) 与 [配置逐项说明](../../docs/agent/deployment.md)。
