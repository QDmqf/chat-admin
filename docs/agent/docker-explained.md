# 项目 Docker 文件用途与逐项解释

项目现在提供两种启动方式：原 `server/docker-compose.yml` 只运行 MySQL，新增根 `compose.yaml` 运行完整前端、Express、Python 与独立 MySQL。完整部署操作见 [Docker 全栈说明](../../deploy/docker/README.md)；下文主要解释原数据库配置。

## 先区分工作区的两套数据库配置

| 位置 | 容器 | 用途与关系 |
| --- | --- | --- |
| [新增全栈 Compose](../../compose.yaml) | Nginx、Express、Python、MySQL 与初始化任务 | 本机 8080 的独立完整环境 |
| [原数据库 compose](../../server/docker-compose.yml) | MySQL 8.4 | 当前 ChatAdmin 的业务和助手数据来源 |
| [工作区根 compose](../../../docker-compose.yml) | PostgreSQL 16、Adminer | 工作区另一套数据库环境，不是当前 ChatAdmin 的 MySQL 链路 |
| [根目录初始化 SQL](../../../docker/postgres/init/01-init.sql) | 挂载到 PostgreSQL | 建角色、用户、菜单、角色菜单表及演示数据 |

工作区 node-server 的 Prisma 配置声明 PostgreSQL，而 chat-admin 的 Express 与 Agent 使用 MySQL；两者不能靠改一个端口互相替代。

## Docker 在这里解决什么问题

数据库仍是正常的 MySQL，只是由 Docker 在隔离环境中运行。Compose 文件写清镜像、启动参数、账号、端口、数据保存位置和健康检查，团队可以按相同描述启动环境。定义形式见 [Docker Compose 官方说明](https://docs.docker.com/reference/compose-file/services/)。

```text
浏览器 → Vue
         ├─ Express 3000 ──┐
         └─ Python 8000 ───┼─ 主机 3306 → Docker 中 MySQL 3306
                           └─ 数据写入 chat_admin_mysql_data 数据卷
```

Docker 不负责替模型思考，不会自动创建 Python 虚拟环境，也不会在当前 compose 中运行 Nginx。

## chat-admin 的 docker-compose.yml 逐行说明

源码：[server/docker-compose.yml](../../server/docker-compose.yml)。以下按原文件顺序说明，空行仅分组，YAML 缩进表示从属关系。

| 配置 | 意义 | 本项目效果 |
| --- | --- | --- |
| `services:` | 开始列出需要运行的服务 | 这里只定义 mysql 一个服务 |
| `mysql:` | Compose 中的服务名 | 命令和同 Compose 网络访问可使用该服务名 |
| `image: mysql:8.4` | 使用指定 MySQL 镜像版本 | 无需自己写 MySQL 安装脚本 |
| `container_name: chat-admin-mysql` | 指定容器名字 | 便于 ps/logs 查找；不是数据库名 |
| `restart: unless-stopped` | 容器按该策略重启 | 手动停止后不会简单视为异常立即重启 |
| `environment:` | 给容器进程传环境变量 | MySQL 镜像首次初始化时使用 |
| `MYSQL_ROOT_PASSWORD` | 初始化 root 账号密码 | 开发示例值，不是后端登录 admin 密码 |
| `MYSQL_DATABASE: chat_admin` | 初始化时创建一个数据库 | 与两边 .env 的 DB_NAME 配套 |
| `MYSQL_USER: chat_admin` | 创建普通数据库用户 | 与 DB_USER 配套 |
| `MYSQL_PASSWORD` | 设置该普通用户初始密码 | 与 DB_PASSWORD 配套 |
| `TZ: Asia/Shanghai` | 设置容器时区环境 | 不等同于所有客户端都自动有相同时区 |
| `ports:` | 定义主机与容器端口映射 | 下一行决定外部如何连接 |
| `"3306:3306"` | 左主机端口，右容器端口 | 主机上的 Python/Express 连接 127.0.0.1:3306 |
| 服务下的 `volumes:` | 指定挂载 | 将数据库数据放到持久卷 |
| `chat_admin_mysql_data:/var/lib/mysql` | 卷名映射到容器数据目录 | 更换容器时不依赖容器可写层保存数据 |
| `command:` | 给镜像启动过程指定数据库参数 | 以下三项是 MySQL 启动参数 |
| `--character-set-server=utf8mb4` | 默认字符集 | 支持完整 Unicode 字符范围 |
| `--collation-server=utf8mb4_unicode_ci` | 默认排序/比较规则 | 影响字符串排序比较；已有列还有自己的定义 |
| `--default-time-zone=+08:00` | 默认 MySQL 时区 | 与当前系统日期处理约定一致 |
| `healthcheck:` | 配置容器健康检查 | 不等同验证全部业务表/接口 |
| `test: ["CMD", "mysqladmin", ...]` | 在容器内执行 mysqladmin ping | 检查本机 MySQL 进程是否响应，完整参数见原文件 |
| `interval: 5s` | 检查间隔 | 周期性检查 |
| `timeout: 5s` | 单次检查超时 | 超时则该次失败 |
| `retries: 30` | 连续失败次数阈值 | 达阈值标记 unhealthy |
| `start_period: 20s` | 初始化宽限期 | 宽限期内失败计数按该机制处理 |
| 顶层 `volumes:` | 声明要管理的命名卷 | 与服务里的挂载引用对应 |
| `chat_admin_mysql_data:` | 声明此数据卷 | 实际 Docker 名常带 Compose 项目前缀 |

健康检查状态不会自动说明 Express 可登录、Agent 可查表，也不意味着 unhealthy 一定会由 restart 策略自动重启。检查业务要分别调用服务健康接口。

## 三处数据库配置怎样对应

| Docker MySQL 初始化参数 | Express server/.env | Python agent-service/.env |
| --- | --- | --- |
| MYSQL_DATABASE | DB_NAME | DB_NAME |
| MYSQL_USER | DB_USER | DB_USER |
| MYSQL_PASSWORD | DB_PASSWORD | DB_PASSWORD |
| ports 左侧的主机端口 | DB_PORT | DB_PORT |
| 数据库可达的主机地址 | DB_HOST | DB_HOST |

MYSQL_ROOT_PASSWORD 与普通用户 DB_PASSWORD 不是同一个账号密码。镜像初始化变量通常在数据目录为空时生效：**改 compose 中的密码，不会自动修改已有数据卷里的 MySQL 用户密码。** 应按实际数据库账户调整，不为重新配置而随意清空数据卷。镜像初始化规则见 [MySQL 官方镜像说明](https://hub.docker.com/_/mysql)。

如果将来把 Python 也放到同 Compose 网络，DB_HOST 通常改为 mysql、DB_PORT 使用容器内 3306；现在 Python 在主机运行时用主机映射地址。重建练习副本使用 3307:3306 时，主机客户端要改成 3307，容器内 MySQL 仍监听 3306。

## 谁负责创建业务表与助手表

这份 MySQL compose 没有挂载业务初始化 SQL，只准备数据库运行环境。

| 操作 | 创建什么 |
| --- | --- |
| MySQL 镜像首次初始化 | 数据库、root 与普通数据库用户等基础环境 |
| `npm run server:db:init` | Express 的角色、用户、订单等业务表与种子数据 |
| Python Agent 启动的 db.connect/init_schema | 四张 agent_* 表 |

所以 `npm run db:up` 后还不能推断整个系统已经初始化。原根目录 PostgreSQL compose 挂载的初始化 SQL 属于另一套机制，不会替 ChatAdmin 建 MySQL 业务表。

## 常用命令做了什么

在 chat-admin 根目录执行：

```bash
# 启动这份 compose 的 MySQL；-d 表示后台运行
npm run db:up
# 查看容器和健康状态，不修改数据库
docker compose -f server/docker-compose.yml ps
# 跟踪数据库日志；Ctrl+C 停止看日志，不停止容器
docker compose -f server/docker-compose.yml logs -f mysql
# 停止并移除这份 compose 的容器和默认网络，通常保留命名数据卷
npm run db:down
```

`-f server/docker-compose.yml` 指定配置文件，防止在工作区其他目录误启动根目录 PostgreSQL。运行前可用 `docker compose -f server/docker-compose.yml config --quiet` 检查配置格式，无需启动服务。

数据卷的意义是把数据寿命与容器寿命分开，见 [Docker 数据卷文档](https://docs.docker.com/engine/storage/volumes/)。删除命名卷会影响持久数据，普通停止服务不需要删除卷；本文不要求执行删除卷操作。

## 工作区根目录 docker 文件分别干什么

根 compose 的 PostgreSQL 使用 5432:5432，普通数据库名为 admin_system；Adminer 使用 8081:8080，在主机 8081 提供数据库管理网页。这不是 Python 8000 的助手页面。

| 根配置项 | 作用 |
| --- | --- |
| postgres:16 | 指定 PostgreSQL 镜像版本 |
| admin_postgres | 指定容器名 |
| POSTGRES_USER/PASSWORD/DB | 首次初始化 PostgreSQL 用户、密码和数据库 |
| admin_postgres_data:/var/lib/postgresql/data | 持久化 PostgreSQL 数据 |
| ./docker/postgres/init:/docker-entrypoint-initdb.d | 把本地初始化目录映射到镜像的初始化入口 |
| adminer:latest | 数据库网页管理工具镜像，不是业务后端 |
| 8081:8080 | 通过主机 8081 访问容器内 8080 |
| depends_on: postgres | 建立启动依赖顺序；未定义健康条件，不保证 PostgreSQL 已可连接 |

`01-init.sql` 的顺序是：启用 UUID 与加密扩展 → 创建 roles/users/menus/role_menus → 插入演示角色与菜单 → 创建演示管理员 → 绑定管理员菜单。镜像初始化目录的脚本用于空数据目录的首次初始化，不是每次启动都重新执行全部建表种子，见 [PostgreSQL 官方镜像说明](https://hub.docker.com/_/postgres)。

这些文件原样保留，没有为本次说明更换数据库或迁移数据。

## Docker 与 Python 和 Nginx 的关系

原本地开发方式是 Docker 运行数据库、终端运行应用；新增全栈方式将应用和 Nginx 也放入 Docker。两种配置独立，详见 [全栈操作说明](../../deploy/docker/README.md) 和 [同机部署说明](deployment.md)。

新增 compose.yaml 已包含镜像构建、服务网络、健康依赖、配置注入和缓存/数据挂载。原 npm run db:up 仍只启动旧 MySQL，不等同新的全栈启动命令。
