# ChatAdmin 本地 Docker 全栈部署实施方案

目标是让前端、Express 业务后端、Python Agent 和 MySQL 都运行在本地 Docker 中，浏览器通过一个地址访问完整项目。这份方案列出要增加的配置、原因、实施顺序和验收条件；镜像和 Compose 已创建，独立 Docker 环境通过本机 8080 提供服务，见 [部署操作说明](../../deploy/docker/README.md)。旧的开发服务与数据库保留，新环境未导入旧库数据。

推荐采用发布形态部署：前端构建为静态文件交给 Nginx，Node/Python 运行正式启动命令。需要保存文件立即热更新时，再单独增加开发覆盖配置，避免将发布和开发规则混在一起。

## 最终运行结构

```mermaid
flowchart TD
    B[浏览器 localhost 8080] --> W[web 容器 Nginx 80]
    W -->|静态页面和资源| D[前端 dist]
    W -->|/api 其他请求| S[server 容器 Express 3000]
    W -->|/api/agent| A[agent 容器 FastAPI 8000]
    A -->|当前用户 JWT| S
    S --> M[mysql 容器 MySQL 3306]
    A --> M
    I[db-init 一次性初始化任务] --> M
    A --> G[DeepSeek 和 GitHub]
    M --> V[(mysql_data 持久卷)]
    A --> R[(repo_cache 持久卷)]
```

四个长期服务加一个一次性任务。浏览器只访问 `http://localhost:8080`，默认无需把 3000、8000、3306 都映射到主机。发布式部署不需要在容器里继续跑 Vite 开发服务器，也不需要 systemd 管理容器内的 Python。

## 两种数据库接入方案

| 方案 | 好处 | 需要承担的工作 |
| --- | --- | --- |
| 独立全栈，新建专用 MySQL 和数据卷，推荐 | 一条 Compose 管理完整环境；不动当前开发库，可独立重建 | 开始是新库；要旧数据时先备份，再导入并核验 |
| 容器化前端与两个后端，复用现有 MySQL | 立即使用现有数据 | 对接已有容器网络或 Docker Desktop 主机地址；生命周期分开管理 |

建议先用第一种完成完整验证。如果希望保留当前库里的订单、用户与会话，可选择复用，或在独立环境验证后迁入数据。不能直接挂载一个正在被旧 MySQL 使用的数据目录给另一个数据库容器。

现有 `chat-admin-mysql` 是旧配置中固定的容器名。新方案使用独立 Compose 项目名与卷名，不复用固定 container_name，也不占主机 3306，避免和当前数据库冲突。原 `server/docker-compose.yml` 保留作现有开发用途。

## 需要增加哪些配置文件

以下配置均已创建；私有 deploy/docker/.env 仅保存在本机并被 Git 忽略：

```text
chat-admin/
  compose.yaml                      全栈服务、网络、卷、启动依赖
  .dockerignore                     排除本机依赖、缓存、密钥等构建内容
  deploy/docker/
    Dockerfile.frontend             Node 构建前端，再复制到 Nginx
    Dockerfile.server               构建 Express 运行镜像，也供初始化任务复用
    Dockerfile.agent                构建 Python Agent 运行镜像
    nginx.conf                      容器专用代理配置，使用服务名而非本机 IP
    .env.example                    Docker 专用参数模板，不包含真实密钥
    README.md                       启停、构建、日志、升级和数据使用说明
```

实际配置保存在被 Git 忽略的 `deploy/docker/.env`。当前 `.gitignore` 已覆盖这个目录下的私有环境文件；实施时仍需检查 `.dockerignore`，因为 Git 忽略不等于 Docker 构建忽略。

原有 [同机 Nginx 示例](../../deploy/nginx/chat-admin.conf.example) 使用 127.0.0.1 和 /srv 路径，不能不改就拿进容器。新增一份容器版比直接修改旧模板更便于同时保留两种部署方式。

## 前端镜像要做的工作

前端镜像分两个阶段：

1. Node 阶段安装根 package-lock.json 锁定的依赖，执行 `npm ci`、`npm run build`。
2. Nginx 阶段只复制生成的 dist 和容器 Nginx 配置，提供静态页面及 API 转发。

构建工具与运行产物分开是 Docker 的 [多阶段构建方式](https://docs.docker.com/build/building/multi-stage/)。当前安装的 Vite 要求 Node `^20.19.0 || >=22.12.0`，选择满足要求的 Node 基础镜像，不能随意使用更老版本。

需要固定的构建参数：

```dotenv
VITE_API_BASE_URL=/api
VITE_USE_MOCK=false
```

浏览器的 API 地址是 `/api`，不能写 `http://server:3000/api`；server 是容器网络中的名字，浏览器没有这套服务发现。模型密钥也不属于 VITE_*，不能编进前端。

最终 Nginx 静态目录使用镜像约定的 `/usr/share/nginx/html`，前端路由保留 `try_files` 回退。修改 Vue 源码或 VITE_* 后需重建镜像，不是只重启容器。

## Express 镜像要做的工作

镜像包含 server 的 package.json、package-lock.json、src、scripts 和 sql。生产安装可用 `npm ci --omit=dev`，启动使用 `node src/app.js`，不使用开发 `node --watch`。

scripts/sql 也要复制，因为首次建表任务复用同一镜像执行 `npm run db:init`；如果只复制 src，初始化会缺文件。

容器运行参数重点是：

```dotenv
PORT=3000
NODE_ENV=production
DB_HOST=mysql
DB_PORT=3306
DB_NAME=chat_admin
DB_USER=chat_admin
DB_PASSWORD=通过Docker专用环境配置注入
JWT_SECRET=通过Docker专用环境配置注入
```

现有 dotenv 读取 .env，但已有 process.env 可以提供这些值，因此通常不需要修改业务逻辑。镜像不复制本机 server/.env，Compose 显式注入环境，避免旧的 localhost 地址混入。

当前 Express 的 app.listen 没有限定回环地址，容器内可供其他服务访问；增加 Node 自带 HTTP/fetch 的健康检查，请求 `/api/health`，不要假设精简镜像里一定有 curl。

## Python Agent 镜像要做的工作

从 Linux Python 基础镜像安装 requirements，复制 app 与 sql，再启动 Uvicorn。不能把 macOS 的 `.venv` 整个复制进 Linux 容器；里面的解释器与二进制依赖不通用。

建议优先使用带 glibc 的 slim 类镜像并实际验证固定依赖，减少学习阶段的编译差异。运行镜像需要可用 CA 证书和 git，分别支持 HTTPS 请求和远程仓库浅克隆兜底。

容器启动命令的目标形态是：

```text
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 1
```

工作目录需保证可导入 app，例如镜像将 app 放在 `/app/app`，WORKDIR=/app。`--host 0.0.0.0` 是关键：若只监听容器自己的 127.0.0.1，Nginx 无法从另一个容器连接。

环境参数重点是：

```dotenv
DB_HOST=mysql
DB_PORT=3306
EXPRESS_API_BASE=http://server:3000/api
AGENT_PORT=8000
REPO_CACHE_DIR=/var/cache/chat-admin/repo
LLM_MODE=auto
DEEPSEEK_API_KEY=通过运行环境注入
```

先用 mock 验证内部链路，再配置真实模型调用。mock 查询仍需要真实 Express/MySQL；远程代码需要容器能访问 GitHub。

缓存卷应挂父目录 `/var/cache/chat-admin`，让下载器可在其中创建临时目录并替换 repo 子目录，不能直接把卷挂在会被重命名的 repo 上。Agent 采用非 root 账号运行时，需要在镜像和卷初始化中处理缓存目录所有权。健康检查可用 Python 标准库访问 `/api/agent/health`，无需为探测额外安装 curl。该 health 不证明模型 Key 有效或所有上游可达。

保留单 worker，与当前会话 active 集合的单进程边界一致；动作确认使用 MySQL 共享锁，仍能在同一数据库实例上协调，但它不替代完整的业务幂等和故障恢复。

## 容器内部地址怎样改

| 通信方向 | 本机开发写法 | 全栈 Compose 写法 |
| --- | --- | --- |
| 浏览器到网站 | localhost:5173 | localhost:8080 |
| Nginx 到 Express | 127.0.0.1:3000 | server:3000 |
| Nginx 到 Agent | 127.0.0.1:8000 | agent:8000 |
| Agent 到 Express | 127.0.0.1:3000/api | http://server:3000/api |
| 两个后端到 MySQL | 127.0.0.1:3306 | mysql:3306 |

这里的 server/agent/mysql 是 Compose 服务名。服务名通过共同网络解析，不依赖固定容器 IP；重新创建容器可能改变 IP，见 [Compose 网络说明](https://docs.docker.com/compose/how-tos/networking/)。

Nginx 配置还应考虑上游重建后的 DNS 更新：使用 Docker DNS 的运行时解析，或配套重载代理。否则服务名虽然不变，旧解析地址也可能造成暂时 502。

## Nginx 要改哪些地方

容器版配置至少处理：

| 项目 | 需要做什么 |
| --- | --- |
| root | 指向镜像内的前端静态目录 |
| server_name | 本地入口适用的站点匹配规则，不再依赖演示域名 |
| /api/agent/ | 转发 agent:8000，保留完整路径前缀 |
| /api/ | 转发 server:3000，保留完整路径前缀 |
| 身份与追踪 | 保留 Authorization、X-Request-Id 及合适的转发头 |
| SSE | 关闭代理缓冲/缓存，配置合适的超时，避免误用 WebSocket Upgrade |
| Vue 路由 | 访问 /agent 或 /business/orders 时回退 index.html |
| 静态资源 | 资源不存在应 404，不能把 index.html 当 JS 返回 |
| 上游 DNS | 适应容器替换后地址变化 |

当前同机模板的每行作用可读 [部署详解](deployment.md)，容器版变化主要是目标地址、静态目录、信任范围和网络解析。

Python 若读取 X-Forwarded-*，信任范围应限定为可控入口。在不向主机发布 Agent 端口、且网络成员受控的前提下配置相应代理信任；不能把本机 127.0.0.1 的信任列表直接当成容器 Nginx 地址。

## Compose 必须管理哪些事情

| 服务/配置 | 内容 |
| --- | --- |
| web | 构建前端 Nginx 镜像，映射 `127.0.0.1:8080:80` |
| server | 构建 Express 镜像，注入业务库/JWT 参数，定义健康检查 |
| agent | 构建 Python 镜像，注入业务接口/模型参数，挂载缓存卷 |
| mysql | MySQL 8.4，专用数据卷、账号参数及健康检查 |
| db-init | 复用 Express 镜像，只运行一次建表种子任务 |
| network | 让需要互相调用的容器在共同网络中 |
| volumes | 分别保存 MySQL 数据和远程代码缓存 |
| restart | 长期服务异常时按策略恢复；初始化任务完成后不循环运行 |
| 日志 | 配置可控的日志保留量，使用 compose logs 定位问题 |

启动依赖建议如下：

```text
mysql 健康
  → db-init 成功退出
    → server 健康
      → agent 健康
        → web 提供入口
```

使用 `service_healthy` 和 `service_completed_successfully` 表达条件。仅写普通 depends_on 不能证明数据库可读写，见 [Docker 启动依赖文档](https://docs.docker.com/compose/how-tos/startup-order/)。

初始化任务复用现有 init-db.js：检测到 roles 表则跳过建表种子，适用于首次开发初始化；它不是完整迁移工具，不能自动修复半途失败或升级已有表。后续结构升级仍需版本化迁移方案。

Agent 的四张表继续由启动逻辑创建，不必让多个服务都导入同一份 Agent SQL。

## 环境变量要分清三件事

1. Compose 的 `--env-file`：为 Compose 文件中的 `${变量}` 提供替换值。
2. 服务的 `environment`/`env_file`：决定哪些变量实际进入某个容器。
3. 应用自己的配置读取：Express/Pydantic 从容器运行环境取得参数。

仅有一份 .env 不等于所有变量自动进入全部容器。Docker 的来源优先级见 [环境变量说明](https://docs.docker.com/compose/how-tos/environment-variables/envvars-precedence/)。

Docker 专用模板需包含入口端口、数据库账号、JWT、模型参数和代码仓库设置。真实文件被 Git 与构建上下文忽略；密钥只进入需要它的后端容器，不进入前端构建阶段。

## 持久化与已有数据

建议两个卷：mysql_data 保存正式数据库文件，repo_cache 保存 GitHub 快照缓存。停止/重新创建应用容器不应清空这两类数据。

现有数据需要保留时有两条路径：

- 复用现有数据库容器：加入共同网络，或在 Docker Desktop 使用正确主机访问地址；不再创建第二个 mysql 服务。
- 独立数据库：先从旧库备份，再恢复到新库，核对账号、订单和助手会话数量；确认无误后再决定是否切换日常入口。

本次仅初始化独立新库，未执行旧数据导入导出或删除旧卷。两套独立环境使用同名账号不表示它们共享数据。

## 实施顺序和每步交付

| 步骤 | 要完成的工作 | 验收结果 |
| --- | --- | --- |
| 1 已完成 | 三个 Dockerfile、构建忽略、容器版 Nginx、环境模板 | 三个 Linux arm64 镜像构建通过，基础检查与隔离代理/SSE/DNS/缓存验证通过 |
| 2 已完成 | 全栈 compose、专用网络/卷、db-init 和健康依赖 | 一条 up 命令按顺序拉起，首次建表成功，重复启动保留数据 |
| 3 | 实际联调、日志、重建与重启验证、部署 README | 浏览器登录/查询/预览可用，SSE 正常，重建上游后代理恢复，消息与数据保留 |

实施时保留现在的本地启动命令与数据库配置。业务 Python/Node 代码通常只需很少修改，重点是运行环境、镜像文件范围、地址和初始化编排。

## 最终希望得到的使用方式

以下命令可在项目根目录执行；本机实际配置和镜像已准备：

```bash
# 进入 chat-admin 根目录，先按新模板准备 deploy/docker/.env
# --project-name 明确与旧的数据库开发环境分开
docker compose --project-name chat-admin-local --env-file deploy/docker/.env -f compose.yaml config --quiet
docker compose --project-name chat-admin-local --env-file deploy/docker/.env -f compose.yaml up -d --build
docker compose --project-name chat-admin-local --env-file deploy/docker/.env -f compose.yaml ps
docker compose --project-name chat-admin-local --env-file deploy/docker/.env -f compose.yaml logs -f server agent
```

浏览器访问 `http://localhost:8080`。镜像构建后无需在宿主机再分别运行 Vite、Express 和 Uvicorn。首次下载镜像/依赖需要网络；真实模型和远程代码工具也各自需要容器出网。

## 验收时不能漏掉的场景

- 首次空库能初始化；已有卷重启后用户、订单和消息仍在。
- 浏览器登录及 /agent 刷新正常，两条 API 前缀分别路由到正确后端。
- 订单查询使用当前用户身份，缺权限仍拒绝。
- SSE 的工具进度及时到达，没有全部等到最后才显示。
- 生成预览时不写业务，确认/取消和重复确认语义正确。
- 前端资源、服务镜像与日志中不含不必要的真实密钥。
- 上游容器重建后能重新发现；外部模型不可用时错误清楚。
- 当前旧环境未因新环境的端口、容器名或数据卷命名发生冲突。

镜像和 Compose 已创建并启动独立全栈，基础登录、查询、SSE 与重启持久化验证通过；旧数据未迁入，真实模型和正式业务写入还需按需验收。
