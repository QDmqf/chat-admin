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

### 当前并行练习模块怎样使用本手册

主线命令默认面向独立 `chat-admin-learning` 副本。你若继续在当前项目的 `agent-service-learn` 和 `src/views/agent_learn` 练习，可从已经完成的步骤往下做，不必再次复制一套目录；按下表替换位置和路径。第 7 步再详细解释身份请求的对应关系。

| 内容 | 独立副本主线 | 当前并行练习模块 |
| --- | --- | --- |
| Python 源码根目录 | agent-service | agent-service-learn |
| 助手 URL 前缀 | /api/agent | /api/agent-learn |
| Python 监听端口 | 8000 | 8800，与练习代理保持一致 |
| 路由文件 | app/api.py | app/routers/api.py |
| 路由导入 app 下模块 | from .auth import ... | from ..auth import ... |
| 助手页面 | src/views/agent/index.vue | src/views/agent_learn/index.vue |
| 前端 http 请求路径 | /agent/... | /agent-learn/...，baseURL 已有 /api |
| Express 上游 | 练习本机 3000/api | 复用当前 Docker 登录时为 8080/api |
| Agent 数据库 | 主线示例为独立 MySQL 3307 中的 chat_admin | 当前配置为专用 MySQL 3307 中的 chat_admin_agent_learn，详见第 8 步 |

8800 是练习 Python 入口，8080 是当前 Docker 业务入口，二者不能互换。开发阶段可复用当前 Docker 业务后端；第 25 至 36 步仍以独立部署成果为练习目标。尚未完成的写入功能只使用明确的测试数据，并与当前业务环境区分。

所有代码示例都有所处阶段。示例函数引用的 db、router、principal 必须先按前序步骤实现，不应靠删除引用或固定假数据来通过检查。部署部分明确列出可复用的配置文件，但不要求把原项目完成的业务实现拷回练习项目。

每一步都按“功能目标 → 文件 → 动手操作 → 检查方式 → 完成标准 → 常见问题”执行。没有达到完成标准，先定位当前步骤，不继续堆后面的功能。建议完成一步就记录一次运行结果并提交练习项目代码。

每一步的“本步详细操作”先用实际场景解释为什么做，再追踪请求与数据流、拆解关键代码，最后指导你亲手验证；已有编码顺序与接口约定接在后面。第 7 步的身份详解也在本文内，按章节连续阅读即可。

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

#### 1.1 为什么先准备副本

你要练习的是“亲手把助手写出来”。原项目既是参考答案，也可能正在提供服务，所以先准备一个目录明确、配置独立的练习副本。这样今天写错一个函数，影响的是练习环境，而不是正在使用的助手。

这里“复用 Vue/Express 基础”表示保留登录、菜单、订单 API。重新开发的是助手页面与 Python 服务；不要求先重写整套管理系统。比如先保留管理台登录页，只把助手页变成“我的智能助手”占位页。

#### 1.2 复制命令究竟复制了什么

```text
原 chat-admin
  package.json、锁文件、Vue 基础、Express → 练习副本
  已完成的 Agent Python、助手页面/API/类型 → 不复制
  本机 node_modules、真实 .env → 不复制
练习副本
  创建空 app 目录 → 创建占位页 → 填练习代理地址
```

`cp` 复制指定文件，`rsync` 复制目录内容并按 exclude 规则排除文件，`mkdir -p` 创建所需目录。命令中 `src/` 末尾的斜杠表示复制里面的内容，不是在目标下再套一层 src。`../` 表示当前目录的上一层。

#### 1.3 先把文件角色认清

| 文件或目录 | 运行时负责什么 | 这一步怎么处理 |
| --- | --- | --- |
| package.json | 列出 npm 脚本与依赖 | 沿用，再用 npm ci 安装 |
| package-lock.json | 固定具体依赖版本 | 与 package.json 一起保留 |
| src | 编译成浏览器运行的前端 | 保留管理台，助手页先占位 |
| server | 运行在 Node 的业务接口 | 复用已有实现，配置练习库 |
| agent-service/app | 运行在 Python 的助手代码 | 从空目录逐步增加文件 |
| .env.development | Vite 的开发配置 | 显式连练习后端，不沿用默认 8080 |

路径是给操作系统找文件的，URL 是给浏览器或服务发请求的。`src/views/agent/index.vue` 与 `/agent` 不是同一种地址：前者是源码，后者是页面路由。

#### 1.4 亲手做完应该看到什么

先执行 pwd，再逐段复制命令。创建占位页后，用编辑器打开练习根目录；不要仍在原目录里编辑同名文件。下一步安装依赖并启动后，管理台可以登录，助手页只出现你刚写的标题和说明。

如果页面一开始就有完整工具卡、聊天和动作确认，说明你仍在看原服务，或复制了完整助手；回头核对目录、浏览器入口和代理。先定位来源，再继续学习。

#### 1.5 实际编码顺序和接口约定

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

#### 2.1 为什么先启动 Express 和数据库

Python 后面要问 Express“这个 token 属于谁”和“有哪些订单”。这两件事都依赖现有业务服务，因此先让登录和订单页面正常工作。此时没有 Python 也能验收这一步。

例如你能登录管理台，在订单页看到练习种子数据，就证明“浏览器 → Express → 练习 MySQL”已经通了。Python 接入后只是增加一个调用者，并不替代这条已有链路。

#### 2.2 三个端口怎样对应

```text
浏览器访问 Vite 5173
  → /api 普通业务请求由 Vite 转发到 Express 3000
  → Express 用 DB_PORT=3307 连接宿主机数据库入口
  → Docker 把主机 3307 转到 MySQL 容器 3306
```

`3307:3306` 左边是宿主机端口，右边是容器端口。Express 运行在宿主机时使用 127.0.0.1:3307；不要因为 MySQL 内部监听 3306，就把它改回旧库的主机 3306。

#### 2.3 不同密码分别给谁使用

| 配置 | 使用者 | 用途 |
| --- | --- | --- |
| MYSQL_ROOT_PASSWORD | 数据库管理员 | 管理 MySQL 的 root 账号 |
| MYSQL_USER / MYSQL_PASSWORD | Express、后续 Python | 连接练习业务数据库 |
| admin / admin123 | 浏览器中的演示用户 | 登录管理台 |
| JWT_SECRET | Express | 签发和核验登录令牌 |

这些值不能互相替代。`npm run server:db:init` 是向已配置的数据库建业务表、写种子；`npm run server:dev` 是启动 HTTP API。前者是一次性任务，后者是持续运行的服务。

Compose 的环境变量负责初始化 MySQL；server/.env 负责告诉 Express 怎样连接它。两处账号、密码、库名要一致。已有数据卷不会因为你改了初始化环境变量就自动重置账号。

#### 2.4 建议分三次验收

第一次只启动数据库，看状态和初始化日志。第二次执行业务初始化，再启动 Express，请求 `/api/health`，确认 database=up。第三次启动 Vue 并登录，查一次订单。

若健康接口能连上但登录失败，重点看种子是否成功、请求实际到哪套服务；若健康接口 database=down，先看 DB_*，不要先改登录页面。每次只定位当前失败的那一层。

#### 2.5 实际编码顺序和接口约定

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

#### 3.1 解释器和依赖是什么关系

Python 解释器负责执行 .py；FastAPI、httpx、aiomysql 等是这个解释器需要使用的库。你电脑上可能同时有几个 Python，“某个 pip 安装成功”不能保证启动服务的 Python 也能找到它。

`.venv` 为练习项目准备独立的解释器环境和库目录。它不是业务源码，也不应该复制进 Linux 镜像。`requirements.txt` 则记录需要安装哪些库及其版本。

#### 3.2 把命令拆开读

```text
python3 -m venv agent-service/.venv
  用当前 python3 创建项目虚拟环境
agent-service/.venv/bin/python -m pip install -r agent-service/requirements.txt
  用新环境的 Python 安装清单里的库
agent-service/.venv/bin/python -m uvicorn ...
  后面用同一个环境启动服务
```

本文使用完整路径，所以不要求先执行 activate。终端前面有没有出现环境名不影响判断，`sys.executable` 输出的路径才说明当前实际用哪个解释器。

#### 3.3 当前会用到哪些库

| 库或文件 | 通俗作用 | 从哪一步开始用 |
| --- | --- | --- |
| FastAPI | 把 HTTP 路径对应到 Python 函数 | 第 4 步 |
| Uvicorn | 监听端口，让外部请求进入 FastAPI | 第 4 步 |
| pydantic-settings | 从环境配置生成 settings | 第 5 步 |
| httpx | Python 给 Express 发 HTTP 请求 | 第 7 步 |
| aiomysql | Python 异步访问 MySQL | 第 8 步 |
| sse-starlette | 把多个事件组成流式响应 | 第 12 步 |
| app/__init__.py | 将 app 作为包来组织模块 | 本步创建，可为空 |

库装好不等于功能已经实现。依赖提供能力，你仍要写接口、权限和业务流程。

#### 3.4 出错时先检查哪一项

`ModuleNotFoundError` 先核对解释器与安装位置；`No such file` 先核对当前目录和 .venv 是否创建成功；安装报告 Python 版本不满足时，按项目要求选择解释器，再创建练习环境。

本步用 import 检查即可，不需要启动 MySQL、不需要模型 Key，也不需要通过删除 requirements 中“不认识的库”来让安装结束。

#### 3.5 实际编码顺序和接口约定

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

#### 4.1 从一个请求认识后端服务

这一阶段的 Python 只做一件事：收到健康检查请求，返回一段固定 JSON。先把“能访问自己的代码”弄明白，后续身份、数据库、模型都建立在这条链上。

在浏览器打开接口地址时，执行代码的是 Python 服务，浏览器收到的是 JSON 结果；浏览器不会自己执行 main.py。

#### 4.2 从启动到收到响应的顺序

```text
运行 Uvicorn
  → 导入 app/main.py
  → 创建 FastAPI 对象，登记 GET 路由
  → 监听 8000
浏览器/curl 发 GET /api/agent/health
  → 找到 health 函数并执行
  → return 字典，框架转为 JSON 响应
```

定义 health 时还没有处理任何用户请求。`@app.get(...)` 是登记路径与函数的关系，不表示启动时主动请求一次这个 URL。

#### 4.3 逐行读最小应用

| 代码 | 这里的意思 |
| --- | --- |
| from fastapi import FastAPI | 导入创建应用所需的框架类 |
| app = FastAPI(...) | 创建一个应用对象，变量名叫 app |
| @app.get("/api/agent/health") | 规定这个函数处理指定路径的 GET 请求 |
| async def health(): | 定义收到请求后执行的异步函数 |
| return {"status": "ok", ...} | 把字典作为结果交给框架 |

启动字符串 `app.main:app` 中，第一个 app 是目录包，main 是模块，冒号后的 app 是该模块的变量。启动时找不到模块，通常先查 --app-dir 和目录，而不是改接口地址。

#### 4.4 用一次小改动确认请求到了新代码

先得到 HTTP 200，再临时将 status 改成 `learning-ok` 并保存；reload 生效后重新请求，应看到新值，验证后改回 ok。这个小实验能排除“实际访问了旧 Python”的误判。

再做 POST 与不存在路径两个反例，观察 405 与 404。终端显示服务已启动，只证明监听建立；实际请求成功才能证明路由可用。

#### 4.5 实际编码顺序和接口约定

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

#### 5.1 为什么把一个文件拆成三个

随着接口变多，把启动、密码配置、路由全放在 main.py 会越来越难找。拆分后，新同事能按问题定位：服务如何启动看 main，接口做什么看 api，地址和参数从哪里来找 config。

拆分前后 URL 保持不变。重构文件组织，不应要求前端因为 Python 文件移动而修改请求路径。

#### 5.2 模块之间怎样连接

```text
Uvicorn 导入 main.py
  → main 导入 api.router
      → api 导入 config.settings
  → main 创建应用并 include_router
请求 /api/agent/health
  → router 找到 /health
  → health 读取 settings，返回 JSON
```

`prefix="/api/agent"` 与 `@router.get("/health")` 合成完整路径。不要在 router 已有前缀时再把装饰器写成 `/api/agent/health`，否则路径会重复。

#### 5.3 导入对象和执行函数要分清

| 写法 | 做了什么 |
| --- | --- |
| from .api import router | 从同一个包下的 api 模块取出 router 对象 |
| from .config import settings | 取得已经创建的配置对象 |
| app.include_router(router) | 将这些路由登记到主应用 |
| settings = Settings() | 真正创建配置对象并读取环境配置 |

点号代表包内相对位置，不能把它理解成 HTTP 地址。main 导入 api 后，api 不要再导入 main 中的 app；router 用于解除这种相互依赖。

配置有三个层次需要分清：类里写默认值、实际 .env 写本机值、进程环境可以再覆盖同名值。容器里 Compose 注入的变量属于进程环境。本步重点检查实际生效的非秘密字段，例如端口和模式。

#### 5.4 按最小变化验证

先创建 config 并尝试导入；再移动 health 到 router；最后让 main 挂 router。每移动一次请求同一个 URL。若 404，查 include_router 与前缀；若导入错误，查文件层级；若值不对，查实际 .env 与是否重启。

不要输出整个 settings 做调试，因为后面会包含数据库密码和模型 Key。只观察你正在核对的非秘密字段。

#### 5.5 实际编码顺序和接口约定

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

#### 6.1 前端和 Python 为什么还要经过 Vite

浏览器打开的是 5173 的 Vue 页面。页面请求 `/api/agent/health` 时，先到同一个 5173；Vite 根据 proxy 配置再转到 Python。这让页面统一使用相对 API 路径，开发时不必为每个请求写 8000。

到了生产环境，承担同类转发职责的是 Nginx，Vite 不会随 dist 一起部署。因此这一步的代理配置与后面的容器 Nginx 要分别理解。

#### 6.2 点击按钮后发生什么

```text
点击按钮 → check 函数
  → fetch 发 GET 请求
  → Vite 匹配 /api/agent，转发到 Python
  → Python 返回 JSON
  → response.json() 解析成 JavaScript 对象
  → 修改 result.value，Vue 更新页面
```

`await fetch` 得到的是响应对象，不是直接拿到 JSON 业务内容，所以还要 `await response.json()`。`JSON.stringify` 再把对象变成便于展示的文本。

#### 6.3 Vue 示例里的几个新写法

| 写法 | 在当前页面中的作用 |
| --- | --- |
| ref('尚未检查') | 创建会引起页面更新的状态 |
| result.value = ... | 在脚本中修改 ref 内的值 |
| @click="check" | 点击按钮时执行 check |
| {{ result }} | 在模板中显示状态，模板会自动解包 ref |
| response.ok | 判断 HTTP 状态是否表示成功 |
| catch | 把请求失败展示到页面，避免只有控制台报错 |

fetch 遇到 HTTP 404/500 并不一定自动抛异常，所以示例主动检查 response.ok。网络完全无法连接时，也会进入 catch。

#### 6.4 按浏览器证据排查

打开开发者工具 Network 后再点按钮，依次看有没有请求、URL 是否正确、HTTP 状态是什么、响应是不是 JSON。先证据后改代码。

对于当前并行练习模块，把本步路径对应为 `/api/agent-learn/health`、代理目标 8800；原项目 `/api/agent` 仍走 8080。不同模块使用各自前缀，不能通过误改原助手代理来“修好”练习页。

#### 6.5 实际编码顺序和接口约定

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

用一次具体操作理解：小王已经在管理台登录，点击“查看助手信息”；浏览器把登录令牌发给 Python，Python 再请 Express 核验，得到“小王的 ID、姓名、权限”。只有身份有效、且有 `agent:use` 或全权限标识，才执行助手接口；缺少登录凭证返回 401，有身份但无助手权限返回 403。

这一步复用已有登录功能。需要你新接通的是“浏览器携带令牌 → Python 转发给 Express → Express 返回身份 → Python 检查助手权限”这条链。`/meta` 只是先用来验证这条链的简单接口。

下面就在本步内按登录凭证、HTTPBearer、profile、principal、Depends 分段解释，附完整身份函数和验证方法，并说明当前 `agent-service-learn` 的目录与地址对应关系。

**涉及文件：** 新建 `express_client.py`、`auth.py`，修改已有 `api.py`、新建 `src/api/agent.ts` 与 `src/types/agent.ts`。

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

#### 7.1 先分清三个问题

| 问题 | 谁负责判断 | 项目里怎么做 |
| --- | --- | --- |
| 输入的账号密码是否正确 | Express | 登录接口查用户、检查密码、签发 token |
| 当前请求到底属于哪个用户 | Express 核验，Python取得核验结果 | Python 转发 token，请求 /api/auth/profile |
| 这个用户能否进入助手 | Python | 检查返回的权限是否包含 agent:use，或项目约定的全权限标识 |

第一项已经由管理台实现，本步主要接上第二项和第三项。“认证”是确定身份，“授权”是判断是否允许做某件事。不要因为用户有 token 就直接认为可以用助手：token 可能过期、被篡改，账号也可能被停用。

这里的“普通助手接口”指 meta、会话、聊天、动作确认等需要用户身份的接口。`/health` 只供健康检查，按本项目设计保持公开。

#### 7.2 一次请求实际怎样走

```mermaid
sequenceDiagram
    actor U as 用户
    participant V as Vue 页面
    participant E as Express
    participant P as Python 助手
    U->>V: 输入账号密码并登录
    V->>E: POST /api/auth/login
    E->>E: 校验账号密码和账号状态
    E-->>V: 返回 token 和用户信息
    V->>V: 保存 token
    U->>V: 打开助手并查看信息
    V->>P: GET /api/agent/meta 携带 token
    P->>P: HTTPBearer 提取 token
    P->>E: GET /api/auth/profile 转发同一个 token
    E->>E: 校验签名和有效期，查询账号与权限
    E-->>P: 返回可信的当前用户资料
    P->>P: 整理成 principal 并检查 agent:use
    P-->>V: 通过才返回助手信息，否则返回错误
```

图中省略了 Vite/Nginx 代理，它们负责把 HTTP 请求转到正确服务。`/meta` 不是登录接口；它只是选择一个简单、可见的接口来证明身份检查已经接通。

#### 7.3 登录后为什么不用反复提交密码

管理台登录时，浏览器把账号密码提交给 Express。Express 核验成功后签发 token。你可以暂时把 token 理解成“登录凭证”：后续请求携带它，Express 才能核验请求属于谁。

项目中的对应代码：

| 位置 | 做了什么 |
| --- | --- |
| [登录路由](../../server/src/routes/auth.js) | 校验账号密码，通过 jwt.sign 签发 token |
| [用户状态](../../src/stores/user.ts) | login 调用登录接口，保存 result.token |
| [浏览器存储](../../src/utils/storage.ts) | setToken 将 token 放进 localStorage，键是 chat-admin:token |
| [前端请求封装](../../src/api/request.ts) | 发送普通 HTTP 请求时，自动把 token 加入 Authorization 请求头 |

本步使用登录接口返回的 **token** 字段。不要改用 refreshToken，也不把账号密码再传给 Python。

后续请求的关键部分如下；`示意令牌` 是说明文字，实际请求用登录成功得到的长字符串：

```http
GET /api/agent/meta HTTP/1.1
Authorization: Bearer 示意令牌
```

逐项理解：

- `Authorization`：HTTP 请求头的名字，用来携带认证凭据。
- `Bearer`：告诉服务端“后面是一段令牌”，与后面的 token 之间有空格。
- token：Express 签发的登录凭证，不是用户名，不是用户 ID，也不是密码。

浏览器的本地用户信息方便展示，但服务端不能只相信浏览器传来的姓名或权限。Python 应把 token 发给 Express，由 Express 校验后返回资料。能够读出一段 JWT 中的字段，也不代表已经验证它合法。

#### 7.4 Python 不知道浏览器刚才登录过

Vue、Express 和 Python 是三个独立运行的程序。Vue 保存的 localStorage 在浏览器里，Python 不能直接读取。Python 也不会自动知道“当前打开页面的是小王”。

要让 Python 知道，浏览器必须**在这一次 HTTP 请求里携带 token**。后续每个受保护的助手请求都执行这套检查；不是访问一次 meta 后，其他接口就自动获得永久授权。

例如：

```text
浏览器本地：token = 登录接口返回的字符串
        ↓ 发送请求时放进请求头
Python 收到：Authorization: Bearer 登录接口返回的字符串
        ↓ 提取字符串，再转发给 Express
Express 核验后返回：当前用户资料和权限
```

如果手写 `fetch('/api/agent-learn/meta')`，不会经过项目的 Axios 请求拦截器，也就不会由它自动加 token。浏览器“登录过”并不意味着所有 fetch 都自动带上这个请求头。使用下文的 http 封装，或者像项目聊天流代码一样自行添加 Authorization。

#### 7.5 Python 怎样向 Express 确认身份

按手册的实现顺序，先在 `app/express_client.py` 完成 ExpressClient 的 `_url`、`_request`、`profile`、`close`。完整写法可对照 [已有客户端](../../agent-service/app/express_client.py)，本步仅需要其中的身份查询能力，不需要提前接订单工具。

其中 profile 的关键代码是：

```python
async def profile(self, token: str, trace_id: str = ""):
    # 使用传进来的当前用户 token，请求 Express 的身份接口。
    data = await self._request(
        "GET", "/auth/profile", token, trace_id=trace_id
    )
    # 按客户端约定，_request 已经解包了外层 data。
    return data if isinstance(data, dict) else {}
```

这段是 **ExpressClient 类里的方法**，要放在类的缩进内；`self` 是当前客户端对象。`async def` 声明异步方法，`await` 表示等待 HTTP 调用完成后再往下执行；它不是“跳过请求，直接执行下一行”。

假设设置为 `EXPRESS_API_BASE=http://127.0.0.1:8080/api`，`_url` 将基础地址与 `/auth/profile` 拼接，实际请求为：

```http
GET http://127.0.0.1:8080/api/auth/profile
Authorization: Bearer 与浏览器传来相同的令牌
```

Express 的 [认证中间件](../../server/src/middleware/auth.js) 校验 JWT 签名和有效期，再查用户是否存在、是否启用。[profile 路由](../../server/src/routes/auth.js) 再返回用户资料和当前角色权限。Python 不需要获得 JWT_SECRET，也不需要自己签发新 token。

下面是便于理解的响应示意，省略了邮箱等字段；用户和权限是示例，不是固定账号：

```json
{
  "code": 200,
  "message": "操作成功",
  "data": {
    "id": 7,
    "username": "xiaowang",
    "name": "小王",
    "permissions": ["agent:use", "business:order:list"]
  }
}
```

`ExpressClient._request` 已经返回里面的 data，因此 `profile` 变量是：

```python
# 这是数据形状示意，不要用它替代真实的 Express 请求。
profile = {
    "id": 7,
    "username": "xiaowang",
    "name": "小王",
    "permissions": ["agent:use", "business:order:list"],
}
```

后面应写 `profile.get("id")`，而不是再写 `profile["data"]["id"]`。若 Express 不可达、返回 401 或响应异常，必须按客户端约定抛出 UpstreamError，不能返回固定管理员身份来继续处理。

#### 7.6 principal 是整理后的当前用户资料

`profile` 是 Express 返回的字典。`principal` 是 Python 整理后的身份对象，供后续函数统一使用。它们描述的是同一个当前用户，字段形式有所不同。

在 `app/auth.py` 中，项目使用下面的结构；这是独立的数据类定义，可以与后面的 get_principal 放在同一文件：

```python
from dataclasses import dataclass
from typing import Set

@dataclass(frozen=True)
class AgentPrincipal:
    id: int                  # 用户 ID，之后用于区分各人的会话
    username: str            # 登录账号
    display_name: str        # 显示姓名
    token: str               # 后面调 Express 时继续使用的原始令牌
    permissions: Set[str]    # 当前用户的权限码集合

    def has(self, permission: str) -> bool:
        # 本项目约定的全权限标识，或明确具有目标权限，都算通过。
        return (
            "*:*:*" in self.permissions
            or "*" in self.permissions
            or permission in self.permissions
        )
```

`@dataclass` 帮你生成创建对象所需的初始化方法；`frozen=True` 禁止直接重新给字段赋值，集合本身仍然可变。`Set[str]` 表示由字符串组成、没有重复项的集合。

拿小王的数据举例：`profile.get("id")` 读出 7，整理后 `principal.id` 也是 7；`principal.has("agent:use")` 返回 True，`principal.has("business:order:add")` 返回 False。

**principal 保留在后端内部，不能整个返回给浏览器或打印到日志，因为里面有 token。** meta 只挑选 id、name、username 等需要展示的字段。

管理员通过 profile 通常得到 `permissions=["*:*:*"]`，这是 [getRolePermissions](../../server/src/services/user-service.js) 的项目约定。因此管理员即使没有单独列出 agent:use，也能通过 has 检查。验证“无权限”时不能拿管理员账号来测。

#### 7.7 get_principal 将提取 核验 授权串起来

先用文字读一遍这个函数的顺序，再看源码：

```text
1. 请求里有没有 Bearer 凭据？没有 → 401，停止。
2. 提取其中的 token。
3. 带这个 token 请求 Express /auth/profile。
4. Express 拒绝 → 返回相应错误，停止。
5. 身份资料有效 → 整理成 AgentPrincipal。
6. principal.has("agent:use") 是否为 True？否 → 403，停止。
7. return principal，交给后面的接口使用。
```

下面是与项目检查流程一致的本步实现示例。追加到上面的 `app/auth.py`，需要先完成客户端和 `express = ExpressClient()`：

```python
from typing import Optional
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from .express_client import UpstreamError, express

# 负责解析 Authorization: Bearer ...，此处还不验证 JWT 真伪。
# auto_error=False 让缺凭据时交给下面的函数统一返回 401。
bearer = HTTPBearer(auto_error=False)

async def get_principal(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer),
) -> AgentPrincipal:
    # credentials 由框架解析请求头得到，不是前端 JSON 里的字段。
    if (
        credentials is None
        or credentials.scheme.lower() != "bearer"
        or not credentials.credentials
    ):
        raise HTTPException(status_code=401, detail="缺少登录凭证，请重新登录")

    token = credentials.credentials
    trace_id = request.headers.get("X-Request-Id", "")
    try:
        # 真正的身份核验在 Express，本函数等待它返回用户资料。
        profile = await express.profile(token, trace_id=trace_id)
    except UpstreamError as exc:
        # 401/403 保留；其他上游问题转换成助手侧的 502。
        status = exc.status if exc.status in (401, 403) else 502
        raise HTTPException(status_code=status, detail=exc.message)

    user_id = profile.get("id")
    if user_id is None:
        raise HTTPException(status_code=502, detail="无法读取当前用户信息")
    try:
        user_id = int(user_id)
    except (TypeError, ValueError):
        raise HTTPException(status_code=502, detail="当前用户信息格式异常")

    values = profile.get("permissions") or []
    # 返回值不符合约定时，不授予任何权限。
    permissions = {str(value) for value in values} if isinstance(values, list) else set()
    principal = AgentPrincipal(
        id=user_id,
        username=str(profile.get("username") or ""),
        display_name=str(
            profile.get("name") or profile.get("displayName")
            or profile.get("username") or ""
        ),
        token=token,
        permissions=permissions,
    )
    if not principal.has("agent:use"):
        raise HTTPException(status_code=403, detail="当前账号没有智能助手使用权限")

    return principal
```

几个容易卡住的地方：

| 代码 | 这里应该怎样理解 |
| --- | --- |
| request: Request | 框架传入本次 HTTP 请求，可以读请求头 |
| credentials = Depends(bearer) | 先让 bearer 解析请求头，再把结果交给本函数 |
| Optional[...] | 结果可能是凭据对象，也可能是 None |
| credentials.credentials | 前者是变量名，后者是对象里保存 token 的属性 |
| try / except | 尝试请求上游，发生指定错误时转成当前接口的错误 |
| raise HTTPException(...) | 中断当前请求处理，交给框架返回对应 HTTP 错误 |
| return principal | 检查全部通过，把身份对象交给依赖它的路由 |

`HTTPBearer` 做的是“拆出令牌”，Express 做的是“核验令牌”，`has` 做的是“检查权限”。三件事都完成，才允许执行后面的助手接口。

#### 7.8 Depends 如何挡在 meta 前面

手册默认的文件是 `app/api.py`。保留已有 router 与 health，在这个文件新增：

```python
from fastapi import Depends
from .auth import AgentPrincipal, get_principal

@router.get("/meta")
async def meta(principal: AgentPrincipal = Depends(get_principal)):
    return {
        "mode": "mock", "engine": "mock", "model": "mock",
        "user": {
            "id": principal.id,
            "name": principal.display_name,
            "username": principal.username,
        },
        "tools": [],
        "repo": "https://github.com/QDmqf/chat-admin.git",
        "maxToolRounds": 4,
    }
```

`Depends(get_principal)` 的意思是：**这次执行 meta 之前，先执行 get_principal；成功后，把它的返回值放进参数 principal。**

框架处理顺序可以这样理解；下面是解释流程，不是实际路由代码：

```text
收到 GET /meta
  → 执行 bearer，提取凭据
  → 执行 get_principal，核验身份和助手权限
  → 成功：把返回对象作为 principal，执行 meta
  → 失败：直接返回错误，不进入 meta 函数体
```

这与前端请求 JSON 中传一个 `principal` 完全不同。前端不传这个对象；前端只携带 token，框架会在服务端准备参数。将来每个需要保护的会话/聊天/确认接口都要接入身份依赖，不能只给 meta 加上后就认为整个服务都受保护。

本步 tools 先返回空数组，因为工具功能还没开发。这里的 mock 只表示暂不调用真实模型，**身份仍然必须通过真实 Express 核验**。

#### 7.9 对照你现在的 agent-service-learn 目录

如果继续使用当前项目中新建的练习模块，按下面对应关系阅读和实现，实际业务代码按本步逐段编写：

| 内容 | 手册独立练习副本 | 当前项目的练习模块 |
| --- | --- | --- |
| Python 目录 | agent-service | agent-service-learn |
| Python 端口 | 8000 | 开发代理目标是 8800，启动命令也需监听 8800 |
| 路由文件 | app/api.py | app/routers/api.py |
| 路由前缀 | /api/agent | /api/agent-learn |
| 身份文件 | app/auth.py | 新建 app/auth.py |
| 客户端文件 | app/express_client.py | 新建 app/express_client.py |
| 路由内导入身份 | from .auth import ... | from ..auth import ...，多一个点是返回上一层 app |
| meta 请求 | /api/agent/meta | /api/agent-learn/meta |

**最需要核对的是 Express 地址。** 当前根 `.env.development` 的业务代理连接 Docker 入口 8080，而练习 `config.py` 的默认 Express 地址仍是 3000。浏览器在 8080 登录后拿到的令牌，交给另一套 3000 服务可能因为 JWT_SECRET 不同而被拒绝。

如果继续复用当前 Docker 登录，在实际的 `agent-service-learn/.env` 中设置：

```dotenv
EXPRESS_API_BASE=http://127.0.0.1:8080/api
```

这里只列出需设置的一行；已有 .env 应编辑，不覆盖整个文件，也不复制真实密码到文档。保存后重启练习 Python 服务。地址中的 `/api` 保留；后面客户端再拼 `/auth/profile`，不能重复拼 `/api/api`。8800 是练习 Python 的入口，不能作为 Express 基础地址。

当 Python 将来运行在容器里，内部上游应按 Compose 改为 `http://server:3000/api`；这里的 127.0.0.1:8080 仅适用于当前宿主机运行的练习 Python。

当前练习页面已经用 fetch 请求公开 health。接 meta 时，可以在 `src/views/agent_learn/index.vue` 的现有 script 中导入 http，然后让按钮调用新增的 checkIdentity：

```typescript
import { http } from '@/api/request'

// result 沿用练习页面已经声明的 ref，不再声明第二份。
async function checkIdentity() {
  try {
    // baseURL 已是 /api，这里只写 /agent-learn/meta。
    // http 的请求拦截器会读取已保存的 token 并添加 Authorization。
    const data = await http.get('/agent-learn/meta')
    result.value = JSON.stringify(data, null, 2)
  } catch (error) {
    result.value = error instanceof Error ? error.message : '身份检查失败'
  }
}
```

这是一段加入现有页面的函数，需在模板增加或调整按钮的 `@click="checkIdentity"`。原来的 health 按钮可以保留，它与身份按钮验证的是两件事。不需要再做一套登录表单，继续使用管理台已有登录。

#### 7.10 怎样检查自己是否实现正确

先做最短成功路径：登录管理台 → 点身份检查按钮 → Network 中看到 `/api/agent-learn/meta` 请求携带 Bearer → 返回 user 中的 ID/姓名与当前登录账号一致。不要在截图或公开日志中展示真实 token。

再按表验证失败路径：

| 场景 | 预期结果 | 原因 |
| --- | --- | --- |
| 不带 Authorization 请求公开 health | 200 | health 按设计公开 |
| 不带 Authorization 请求 meta | 401 | 不知道当前请求是谁 |
| 带伪造、过期或另一套服务签发的 token | 401 | Express 核验不通过 |
| 有效账号，但无 agent:use 且无全权限标识 | 403 | 身份有效，但不能进入助手 |
| 有效账号，有 agent:use | 200 | 身份和助手入口权限均通过 |
| 管理员，权限数组是全权限标识 | 200 | has 按项目约定放行 |
| Python 无法连接配置的 Express | 502 | 客户端上游错误经 get_principal 映射，不应冒充登录成功 |

可以用不含令牌的命令验证公开/受保护的区别。下面命令面向当前练习 Python，前提是你已实现 meta 并在 8800 启动：

```bash
curl -i http://127.0.0.1:8800/api/agent-learn/health
curl -i http://127.0.0.1:8800/api/agent-learn/meta
```

第一条应成功，第二条应 401。若 meta 不带 token 也成功，检查是否漏写 Depends；若是 404，先查路由前缀和 include_router；若是 502，查 Express 地址及可用性。登录后仍 401，核对浏览器 token 与 Python 访问的 Express 是否属于同一套服务。

“无权限”测试使用已有的普通测试账号，并确认其实际权限；不要修改正式管理员来做实验。前端隐藏菜单或按钮只能改善页面展示，后端接口仍必须执行检查。

#### 7.11 入口权限通过以后还要检查什么

`agent:use` 只允许进入助手。小王有它，不代表能读取所有业务或所有人的会话：

```text
agent:use               → 可以进入助手
business:order:list     → 可以使用订单查询工具
business:order:add      → 可以准备创建订单，正式执行仍需人工确认
principal.id           → 读取会话时限制为当前用户所属的数据
```

后续工具层检查业务权限，Express 业务接口再复核，store 查询用当前用户 ID 限制会话归属。这些是后续步骤；本步完成标准是：**Python 能从可信的身份核验结果取得当前用户，并在缺凭据或缺入口权限时阻止 meta 执行。**

**检查方式：** 登录后在页面请求 meta；用不带 Authorization 的 curl 请求 meta 应为 401；用无 agent:use 的有效账号应为 403。health 仍公开。

**完成标准：** 页面能显示真实当前用户与模式；缺凭证时不会进入后续业务函数。

**常见问题：** `VITE_USE_MOCK=true` 会使用前端模拟登录令牌，不能交给真实 Express 验证；Depends 注入的 principal 不来自前端 JSON。

## 第 8 步 连接 MySQL 并创建助手表

**功能目标：** 让助手用自己的四张表保存会话、消息、工具记录和待确认动作。“独立于订单/角色表”表示数据职责分开；是否与旧助手隔离，还要由数据库和表名配置决定。

**涉及文件：** 独立副本主线中新建 `agent-service/sql/schema.sql`、`agent-service/app/db.py`，修改 `agent-service/app/main.py`。如果只新增了并行练习模块，则对应新建 `agent-service-learn/sql/schema.sql`、`agent-service-learn/app/db.py`，修改 `agent-service-learn/app/main.py`；原 `agent-service` 文件作为参考保留。

**动手操作：** 先按本步 8.6 至 8.8 选定数据库目标，明确是共享旧助手记录还是隔离练习记录，再使用原项目 [schema.sql](../../agent-service/sql/schema.sql) 的四张表结构。创建 SQL 文件只是准备说明书；只有客户端手工执行 SQL，或启动时调用数据库初始化方法，才会真的执行建表。DDL 属于字段契约，可复用后逐列阅读：

| 表 | 保存什么 | 以后在哪一步使用 |
| --- | --- | --- |
| agent_conversations | 会话归属与标题 | 第 9 步 |
| agent_messages | 用户/助手正文与元信息 | 第 13 步 |
| agent_tool_calls | 工具输入、结果、耗时 | 第 15 步 |
| agent_pending_actions | 预览参数及执行状态 | 第 20 步 |

实现 Database 的 connect、fetchone、fetchall、execute、close。连接池使用 DictCursor，SQL 返回字典；execute 返回 lastrowid 和 rowcount。用参数化 SQL 传值，不拼接用户输入。

在 main 的 lifespan 中启动前 `await db.connect()` 并执行建表，yield 后 finally 关闭 db 与 express；将 lifespan 传给 FastAPI。此时才导入并使用这些已经实现的对象。

### 本步详细操作

#### 8.1 为什么要保存助手自己的数据

之前 Python 只知道当前请求和用户，进程退出后内存中的内容就没了。现在要让用户刷新页面还能看到会话，因此需要 MySQL 保存记录。

业务订单仍由 Express 管理。Python 新增的四张表只描述“聊过什么、查过什么、准备确认什么”，不会取代业务表，也不会绕过 Express 直接创建订单。

#### 8.2 用文件夹理解四张表

```text
agent_conversations：一个会话文件夹，归属某个 user_id
  ├─ agent_messages：文件夹中的用户消息和助手消息
  ├─ agent_tool_calls：本轮用了什么工具及结果
  └─ agent_pending_actions：待用户确认的业务操作
```

假设小王创建会话 12，随后问一次订单：会话表记录 12 属于小王，消息表保存一问一答，工具表保存订单查询。只有提出写入需求时才有动作记录，不是每轮聊天都要生成动作。

#### 8.3 读懂连接池与查询代码

| 写法或概念 | 在这里的意思 |
| --- | --- |
| create_pool | 准备一组可复用数据库连接，不是每次请求重连 |
| DictCursor | 查询行返回字典，可按 row['id'] 读取 |
| async with db.acquire() | 临时借连接，用完归还池 |
| await cursor.execute(sql, params) | 执行带参数的 SQL，等待结果 |
| fetchone / fetchall | 分别读取一行或多行 |
| lastrowid / rowcount | 新增记录 ID / 受影响记录数量 |

`%s` 是交给驱动绑定的占位符，不是让你用字符串格式化把输入拼进 SQL。`(conversation_id,)` 最后的逗号表示“只有一项的元组”，不是多写了一个符号。

#### 8.4 lifespan 为什么有 yield

启动时建立连接池并准备表，之后执行到 yield，应用开始处理请求；退出时从 yield 后继续，关闭资源。这是“服务启动和结束”的生命周期，不是“每次请求都关一次数据库”。

采用独立库时，先确认空练习库与账号权限已经准备好，再实现连接方法、建表、关闭，最后接 main。采用共享旧表时，则先核对已有结构和共享范围。启动后查四张表；停掉再启动，原表仍在。故意改错练习端口，应看到明确连接失败，不能静默回退到内存假库。

#### 8.5 实际编码顺序和接口约定

先写数据库底层，再写启动生命周期，最后检查表。下面是接口契约，不是整份 db.py 的复制代码：

| 方法 | 调用方式 | 约定 |
| --- | --- | --- |
| connect | await db.connect() | 只初始化一次连接池，必要时建 Agent 表 |
| fetchone | await db.fetchone(sql, params) | 返回一条字典或 None |
| fetchall | await db.fetchall(sql, params) | 返回字典列表 |
| execute | await db.execute(sql, params) | 返回 lastrowid、rowcount |
| close | await db.close() | 关闭连接池并等待连接释放 |

写每个查询方法时使用相同结构：async with 获取连接 → async with 获取 cursor → await cursor.execute(sql, tuple(params)) → 读取结果。主业务函数不自己反复建立连接。

独立副本主线的 main.py 在本步升级为以下完整结构，替换第 5 步的简单版本。当前 `agent-service-learn` 的路由位于 app/routers/api.py，使用此结构时把 `from .api import router` 改成 `from .routers.api import router`；db 和 express_client 仍放在 app 下：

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

需要先完成 db 和 express.close 才能用这段。启动连接失败不应被静默忽略，否则服务会“看起来启动”，请求时才全部报错。选择独立练习库后，不需要导入原项目的业务表和数据；登录与业务查询继续通过 Express。

#### 8.6 新文件夹为什么不会自动带来新数据表

Python 文件目录只是源码位置，数据库并不知道你的文件夹叫 agent-service 还是 agent-service-learn。决定表是否共享的是三个条件：**连接哪一个 MySQL 实例、使用哪个数据库、SQL 操作哪个表名。**

例如原助手和练习助手都连到同一个 `127.0.0.1:3306`，DB_NAME 都是 chat_admin，SQL 都写 agent_conversations，那么它们操作的就是同一张表。换 Python 端口为 8800、换 API 前缀为 /api/agent-learn，都不会改变这个结果。

原建表文件使用：

```sql
CREATE TABLE IF NOT EXISTS agent_conversations (...);
```

这一行只是语法形状示意，省略号不应执行；实际执行使用原 schema.sql 的完整字段定义。`IF NOT EXISTS` 表示同一库内表已存在就跳过创建，不会再生成第二张同名表，也不会清空已有记录或自动升级字段。

| 数据库目标与表名 | 运行原建表语句会怎样 | 之后的数据关系 |
| --- | --- | --- |
| 同一实例、同一库、同一表名 | 已有表跳过；没有的表会新建 | 新旧助手共用记录，新增/删除会互相可见 |
| 同一实例、不同库、相同表名 | 在新库创建四张表 | 助手记录按库隔离 |
| 同一实例、同一库、不同表前缀 | 新建另一组表 | 按表隔离，但需一起改 schema、外键/约束名及 store SQL |
| 不同 MySQL 实例、相同库名/表名 | 分别在各实例创建或复用 | 数据由实例隔离 |

第一种不叫“生成重复表”，但也不是独立练习环境。比如你用练习代码删除某个会话，原助手读取同一库时也看不到它；外键还会级联删除该会话的消息等子记录。

#### 8.7 只重新开发 Agent 时推荐怎么安排

建议保留当前管理台与 Express，给练习 Agent 单独准备一个数据库，例如 **chat_admin_agent_learn**。新库只放四张助手表，不复制用户、订单、角色表；这样可以继续沿用 agent_* 表名，不必逐条改 store SQL。

```text
管理台登录 → Docker 8080 业务入口 → 原 Express 与业务数据库
练习 Python → 同一个 8080 /api/auth/profile → 核验当前用户
练习 Python → 同一个 8080 业务 API → 按权限查询业务
练习 Python → 选定 MySQL 的 chat_admin_agent_learn → 保存自己的助手记录
```

这种安排在现有表结构下可行：四张 Agent 表的外键只引用 agent_conversations，user_id 保存 Express 返回的用户 ID，没有外键依赖业务 users 表。身份校验继续交给 Express，不需要在练习库再注册一份用户。

当前并行练习模块已经提供 [专用数据库 Compose](../../agent-service-learn/compose.yaml) 和 [练习建表 SQL](../../agent-service-learn/sql/schema.sql)。它使用独立 MySQL 容器、独立数据卷和本机 3307，不重启原业务栈。首次启动由 MySQL 镜像创建练习库与专用账号，并执行四张表的 SQL；之后重复启动保留已有数据。

在项目根目录操作：

```bash
# 使用已有私有配置启动，等待数据库健康。
docker compose --env-file agent-service-learn/.env -f agent-service-learn/compose.yaml up -d --pull never --wait --wait-timeout 180
# 查看练习数据库状态。
docker compose --env-file agent-service-learn/.env -f agent-service-learn/compose.yaml ps
```

已配置机器上的 `agent-service-learn/.env` 保存实际随机密码，不用再次复制 example 或重新生成密码。其他机器首次使用时，需要先根据 example 准备自己的两个独立秘密。`--pull never` 适合本机已有 mysql:8.4 镜像的情况；新机器需要先获取该镜像。当前建库建表已经由数据库容器完成，练习 app/db.py 与 main.py 生命周期仍可按本步继续实现。

操作顺序如下；这是供你配置时执行的步骤，不会因为阅读或编辑本手册自动创建数据库：

1. 选定练习 Python 可连接的 MySQL 实例。可以复用已有实例的运行环境，但数据库名称要区分。
2. 使用具有管理权限的账号创建 chat_admin_agent_learn，并给练习连接账号授予该库所需的权限。原账号可能只获准访问 chat_admin，不能假设换个库名就已经有权限。
3. 在实际 `agent-service-learn/.env` 中设置 DB_NAME=chat_admin_agent_learn，DB_HOST/DB_PORT 和凭据填写该实例的真实值。配置库名不会自动创建数据库；db.connect 的建表逻辑也不负责建库或授权。
4. 在练习目录准备 schema.sql 与 db.py，核对初始化读取的是 `agent-service-learn/sql/schema.sql`。
5. 将练习 main.py 接入 lifespan，启动后只在新库创建四张 Agent 表；不执行 Express 的业务初始化脚本。
6. 写入一条练习会话，确认它只出现在练习库，不出现在原助手库。

下面是当前“练习 Python 在宿主机运行、连接专用 MySQL 主机 3307、复用 Docker 8080 登录”的配置片段；已有 .env 应编辑对应行，不覆盖全部配置：

```dotenv
EXPRESS_API_BASE=http://127.0.0.1:8080/api
DB_HOST=127.0.0.1
DB_PORT=3307
DB_USER=agent_learn
DB_NAME=chat_admin_agent_learn
```

**8080 是 HTTP 业务入口，3307 是当前练习数据库入口，二者互不替代。** 原全栈 Compose 的 MySQL 没有发布主机端口；本次可连接的 3307 来自单独的练习容器。不要直接把 DB_HOST=mysql 写给宿主机 Python。若同时运行第 2 步的完整独立副本，它的示例也占 3307，需要先为其中一套调整映射及连接配置；只重写当前 Agent 模块时，无需额外启动第 2 步那套 MySQL。

独立助手库隔离的是会话、消息、工具记录和预览，不会隔离经 Express 确认执行的订单/角色写入。后续写功能仍需明确使用业务测试环境或测试数据。

#### 8.8 启动前如何确认没有连到旧助手表

用与练习 Python 相同的数据库目标和账号，在数据库客户端执行只读查询：

```sql
SELECT DATABASE() AS current_database, @@port AS mysql_internal_port;
SELECT TABLE_NAME
  FROM information_schema.TABLES
 WHERE TABLE_SCHEMA = DATABASE()
   AND TABLE_NAME IN (
       'agent_conversations', 'agent_messages',
       'agent_tool_calls', 'agent_pending_actions'
   );
```

第一项核对当前选中的库。@@port 是 MySQL 内部端口，不一定等于 Docker 发布的主机端口；实例地址还要对照连接配置。第二项在初始化前可能为空、初始化后应为四张表；旧库已有表时，不会因为查询为空之外的结果就需要删除它们。

若选择独立库，先核对 current_database=chat_admin_agent_learn，再启动带初始化的练习服务。不要为了重新练习而 DROP 原助手表，也不需要重跑 `server:db:init`。

还要核对 Settings 中的端口字段写成 **`db_port: int`**。如果练习 config.py 仍写的是 `db_post`，它与 DB_PORT、db.py 中的 settings.db_port 不对应，必须在接入数据库前修正；extra="ignore" 会使未声明的配置字段被忽略，不会自动把拼写补对。

**检查方式：** 先查当前选中的库和实例连接配置，再启动练习 Agent，核对四张表；重复启动不重复建表。独立库方案还需确认一条练习会话只进入练习库。故意写错练习 DB 端口，应明确启动失败。

**完成标准：** 四张表存在，数据库目标与所选共享/隔离方案一致，没有改动订单/角色表。停止服务能走资源清理。

**常见问题：** 3307 仅属于第 2 步独立 MySQL 副本示例，并行练习模块没有“必须使用 3307”的要求。`CREATE TABLE IF NOT EXISTS` 只是避免同库同名重复创建，不提供数据隔离或字段迁移；新建 Python 文件夹也不提供数据库隔离。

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

#### 9.1 会话是什么 还不是什么

会话先理解成用户自己的“聊天文件夹”。本步只实现文件夹的创建、列表、读取、删除；文件夹里暂时没有消息也完全正常。模型和 SSE 都不是完成本步的前提。

例如小王新建“排查订单”，得到 ID=12；小李新建“查看日志”，得到另一个 ID。数字 ID 用来定位记录，不能当作访问口令。

#### 9.2 从请求追到数据库

```text
POST /conversations，提交 title
  → Depends 取得小王的 principal
  → create_conversation(principal.id, title)
  → INSERT 保存 user_id 与 title
  → 用 lastrowid 读回记录并转换字段
  → 返回前端会话对象
```

读取或删除时同样先拿身份，SQL 再同时使用会话 ID 和当前用户 ID。即使小李猜到 12，也不能因为路径存在就拿到小王的内容。

#### 9.3 API 层与 store 层各做什么

| 层 | 负责的工作 | 不应混进去的工作 |
| --- | --- | --- |
| api.py | 收路径/请求体、依赖身份、返回结果或 404 | 拼所有 SQL |
| store.py | 查本人记录、写数据、转换日期和字段 | 决定用户怎样登录 |
| db.py | 执行参数化 SQL、管理连接 | 理解会话归属的业务意义 |

`conversation_record` 将数据库的 created_at 变成 createdAt。前端和接口约定一旦统一，就不应该因为换了一个 SQL 查询而突然换回下划线字段。

局部读取示意是 `await get_conversation(conversation_id, principal.id)`；两个参数都重要。返回 None 代表当前用户没有找到可访问记录，路由再转换为 404。

#### 9.4 用两个人的视角验收

先用一个账号创建、列出、读取、删除，确认正向流程。再用另一个也具有 agent:use 的普通测试账号读取和删除同一 ID，应因归属不符返回 404；这样才能验证会话隔离，而不是只测到入口权限不足。最后刷新页面、重启 Python，尚未删除的会话仍可查到。

若新建后只得到数字而页面需要对象，检查 create 是否在 INSERT 后读回记录。删除成功还在列表里，检查前端是否重新取列表，不要先怀疑数据库没有执行。

#### 9.5 实际编码顺序和接口约定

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

#### 10.1 页面现在要管理哪几份状态

后端会话接口已经可用，现在让用户不用接口调试器也能操作。左侧 conversations 是“有哪些文件夹”，activeId 是“正在打开哪个”，detail/messages/actions 是“这个文件夹里有什么”。

这几份状态要分开。点击列表一项，只更改标题文本不会自动把消息切过去；必须请求该会话详情并替换当前数据。

#### 10.2 选择一个会话的完整过程

```text
点击会话 12
  → selectConversation(12)
  → 设置详情加载中
  → GET /conversations/12
  → 成功后更新 activeId、messages、actions
  → 结束加载，模板按新状态渲染
```

加载失败时显示错误，不能把旧会话的内容继续展示成“会话 12 的详情”。本步页面可以很朴素，数据正确比三栏布局更先验收。

#### 10.3 类型 请求 页面为什么分文件

| 文件 | 这里放什么 |
| --- | --- |
| src/types/agent.ts | 会话及详情的字段约定 |
| src/api/agent.ts | 请求路径与 http.get/post/delete 封装 |
| 助手 index.vue | 何时调用 API、如何显示加载和错误 |

TypeScript 类型帮助发现字段拼错，但不会替后端验证权限，也不会把错误 JSON 自动变正确。http 封装会处理 token 与响应解包，页面直接使用约定的数据即可。

列表渲染使用稳定的会话 ID 作为 key。删除按钮若在可点击列表行内，要注意点击事件传播，否则删一项的同时又可能触发选择该项。

#### 10.4 用两段会话观察状态变化

先创建 A、B，选 A 再选 B，右侧标题和详情都应切换。删除 B 后刷新列表；若 B 正在选中，清空 activeId 与其消息/动作，显示空状态。再刷新浏览器，A 仍在、B 不再出现。

本步“新建”先真实发 POST，便于观察接口。第 13 步再统一为“清空选择，首次发送才建会话”，不要把两个阶段的按钮行为混起来。

#### 10.5 实际编码顺序和接口约定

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

#### 11.1 为什么暂时只做固定回答

一次加入模型、存库、流解析，会让失败原因难以定位。先让“输入一句话 → Python 收到 → 返回一句话 → 页面显示”成立，就能确认发送按钮、请求体、身份和基本响应都正确。

用户输入“你好”，返回“收到你的问题：你好”，此时没有任何智能推理。这是有意设置的中间检查点，后面会整体替换响应形式。

#### 11.2 一条消息怎样从输入框到函数参数

```text
输入框 question = "你好"
  → 前端发送 JSON {message:"你好"}
  → FastAPI 解析请求，执行身份依赖与 ChatRequest 校验
  → 身份与输入均通过
  → chat 得到 body.message
  → 返回 {content:"收到你的问题：你好"}
  → 页面增加助手消息
```

body 是请求数据，principal 是服务端查出的身份；两者来源不同。即使前端请求体里多写 username，也不能拿它替代 principal。

#### 11.3 Pydantic 和手动检查各拦什么

下表假设请求已携带有效 token，并具有助手入口权限；缺少身份时可能先被依赖函数以 401/403 拒绝，不能拿未登录请求验收输入字段校验。

| 输入 | 哪层处理 | 本步结果 |
| --- | --- | --- |
| 没有 message | ChatRequest 必填校验 | 422 |
| message 为空字符串 | Field(min_length=1) | 422 |
| message 只有空格 | strip 后手动检查 | 400 |
| conversationId 为 0 | Field(ge=1) | 422 |
| 正常中文文本 | chat 继续处理 | 返回 content |

`class ChatRequest(BaseModel)` 描述接收的数据结构；`body.message` 是校验后的值。`.strip()` 去掉两端空白，不是删除句子中间所有空格。

#### 11.4 先保持发送按钮能恢复

发送前把问题存进局部 text，设置 sending=true；请求成功显示 content，失败显示错误，finally 恢复 sending。finally 表示无论前面成功或抛错都要执行的清理。

连续快速点击应只发一次；停止 Python 后点击，应看到失败且能再次编辑/发送。暂时刷新会丢失消息，因为持久化尚未开发，不要把它误判为本步失败。

#### 11.5 实际编码顺序和接口约定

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

#### 12.1 SSE 解决什么问题

普通 JSON 要等一个结果返回后再更新。助手后面需要先显示“正在查订单”，再显示工具结果和答案，因此同一次请求需要陆续返回多个事件。SSE 就是用一条 HTTP 响应持续传这些事件。

这仍然是浏览器先发请求、服务端再响应。项目使用 POST 加 fetch 读取响应流，方便同时发送问题 JSON 和 Authorization；不是直接用只能按其接口方式连接的原生 EventSource 替代。

#### 12.2 网络中的文本长什么样

```text
event: delta
data: {"content":"你"}

event: delta
data: {"content":"好"}

event: done
data: {"content":"你好"}

```

event 表示种类，data 是 JSON 文本，空行结束一个事件。delta 的 content 要追加，done 的 content 是完整答案，要覆盖同步，不能把“你好”再追加一次变成“你好你好”。

#### 12.3 两端的关键代码怎样配合

| Python 端 | 浏览器端 | 配合结果 |
| --- | --- | --- |
| async def generate 中 yield | reader.read 持续读取 | 不必等所有事件完成再展示 |
| json.dumps(..., ensure_ascii=False) | JSON.parse | 在 data 内传结构化中文数据 |
| EventSourceResponse | response.body.getReader | HTTP 响应保持流式读取 |
| ping 心跳 | 忽略注释帧 | 心跳不变成聊天消息 |
| error 事件 | onEvent 中处理 | HTTP 200 后也能说明处理失败 |

yield 每执行一次产出一项，下一次迭代从原位置继续；与 return 结束函数不同。前端网络分片可能只有半个 JSON，也可能包含三个事件，不能每读到一块就立刻 JSON.parse 整块。

#### 12.4 用拆开和合并检验解析器

准备一段完整 SSE 文本，再人为切成几块，尤其切在中文 UTF-8 字节中间或 data 中间。TextDecoder 用流模式解码，buffer 保留半个事件；完整空行出现后才解析，最终应得到同样事件顺序。

完成本步时，旧的 JSON chat 路由和调用方式要替换掉，不能注册两份相同 POST 路径。先验证固定回答的 delta/done，再在下一步加入会话与保存。

#### 12.5 实际编码顺序和接口约定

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

#### 13.1 刷新以后还能继续聊天靠什么

第 12 步看到的文字只在页面内存里，刷新就没了。本步让会话与一问一答进入 MySQL，下次打开再从数据库读回。SSE 负责及时展示，数据库负责长期保存，两者不互相替代。

例如小王第一次问“有哪些待支付订单”，系统创建会话 12，保存用户消息和助手消息；刷新后按 12 读取详情，就能恢复这轮内容。继续发送时传 12，而不是再建一个会话。

#### 13.2 首次发送和继续发送的区别

```text
首次：没有 conversationId → 按 principal.id 建会话
继续：有 conversationId → 先核验属于 principal.id
共同：保存问题 → session 告诉前端正式会话 ID
      → 取最近历史 → 形成答案 → 保存答案
      → delta 展示 → done → 前端读取正式详情
```

前端收到 session，才知道后端分配的 ID。临时消息 ID 只服务于页面渲染，不应拿它去请求正式详情。最终以数据库返回的 ID、内容和时间替换占位记录。

#### 13.3 为什么要先倒序查 再正序交给模型

假设数据库已有 43 条消息，窗口大小 20。模型要理解最近一段对话，因此应取第 24 至 43 条，再按从旧到新的顺序读取。

| 处理 | 得到什么 | 问题或作用 |
| --- | --- | --- |
| ASC + LIMIT 20 | 1 至 20 | 取成了最早历史 |
| DESC + LIMIT 20 | 43 至 24 | 取到了最近范围，顺序仍反着 |
| DESC + LIMIT 20，再 reverse | 24 至 43 | 范围和阅读顺序都正确 |

消息条数不是对话轮数。user 和 assistant 各是一条；本项目取历史时已经保存当前 user，所以窗口包含当前问题。真实模型分支再去掉末尾重复的当前问题，通过 input 单独传一次。

#### 13.4 失败时要区分展示和保存

固定答案形成后可能先存库再切片发给浏览器，所以用户停止接收时，数据库可能已存下完整答案。刷新后出现完整记录与这套顺序一致，不应在页面提示“所有操作已撤销”。

按“新建发送、继续发送、刷新恢复、超过窗口、别人的 ID、生成中再发”分别验收。active 集合只防当前进程内同会话重入，finally 必须清理；不要把它当成多进程共享锁。

#### 13.5 实际编码顺序和接口约定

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

#### 14.1 从固定文字走到真实业务数据

现在聊天能保存，但答案还没有业务依据。本步只接一个订单查询函数，让“查询待支付订单”的回复来自真实 Express 结果。

Python 不需要知道 orders 表怎么建，也不自己写订单 SQL。它和订单管理页一样，通过业务 API 获取数据，并继续使用当前用户的 token。

#### 14.2 顺着一次订单问题看数据流

```text
问题：查询待支付订单
  → 临时固定分发到 search_orders
  → args={status:"pending",pageSize:6}
  → express.list_orders(ctx.principal.token, params, ctx.trace_id)
  → Express 检查登录与 business:order:list
  → 返回 list 与 total
  → Python 取 orders/total 组织答案
```

浏览器发给 Python 的是自然语言，Express 接收的是规范查询参数。search_orders 位于两者之间，把工具参数变成业务 API 参数，再把结果整理为助手可消费的数据。

#### 14.3 args 和 ctx 分别是谁提供的

| 对象 | 里面放什么 | 由谁决定 |
| --- | --- | --- |
| args | status、keyword、pageSize 等业务条件 | 当前阶段固定分发，后面由规划器生成 |
| ctx.principal | 当前用户 ID、权限与 token | 服务端身份依赖 |
| ctx.conversation_id | 当前正式会话 ID | 服务端会话流程 |
| ctx.trace_id | 本次调用追踪号 | HTTP 请求/服务端生成 |

不能让 args 里自带 token 或 user_id 来替换 ctx。将来模型能选择查询条件，也不能自己选择以哪个管理员身份执行。

响应里 total 是符合条件的总记录数，list 是当前页。比如 total=37、返回 6 条，答案应说明“共 37 条，本次展示 6 条”，不能说总共只有 6 条。

#### 14.4 不先依赖自然语言理解来验收工具

先直接验证明确参数的 handler，再通过演示问题调用。记一个返回的订单 ID/订单号，与管理台同筛选条件核对。再试没有匹配结果、业务权限不足、Express 不可达。

空结果表示查询成功但没数据；连接失败表示没有取得可靠结果。两者不能都显示成“没有订单”，否则排错和用户判断都会被误导。

#### 14.5 实际编码顺序和接口约定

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

#### 15.1 为什么要建立工具目录

如果每接一个业务能力都在编排器里堆一段 if 和 HTTP 请求，很快会分不清有哪些能力、需要什么权限、参数怎样校验。工具目录把这些信息统一起来。

可以把每个工具理解成一个“带说明书的受控函数”：模型能读说明书，服务端决定函数是否允许执行。模型看到工具名称，不等于获得任意执行 Python 的能力。

#### 15.2 一个工具从登记到执行

```text
TOOLS 注册 search_orders
  → tool_definitions 按当前用户权限生成可见说明
  → 规划器选择 name 与 arguments
  → execute_tool 再查名称、参数和权限
  → 执行 handler(args, ctx)
  → 保存工具记录、发送 tool_result
```

第一道权限过滤减少模型选到无权工具；执行前第二道检查才保证猜名称也绕不过去。前端显示哪些按钮，不能替代这两层服务端检查。

#### 15.3 函数引用与调用有什么区别

| 写法 | 这里表示什么 |
| --- | --- |
| handler=search_orders | 把函数本身登记起来，暂时不执行 |
| await tool.handler(args, ctx) | 找到工具后，真正执行这个函数 |
| parameters | 输入参数的 JSON Schema 说明 |
| permission | 该工具要求的权限码 |
| kind | read 查询或 write 预览类别 |

如果注册时写成调用函数的结果，就变成启动时执行业务，而不是等用户请求。模型可见定义不能包含 handler 对象或 token，只提供名称、描述和参数规则。

#### 15.4 先把一次调用的证据串起来

给每次工具调用一个 ID。tool_start、tool_result、数据库审计和后续动作关联使用同一个调用 ID；同名工具执行两次也要分开。

先只注册订单工具，观察一次开始、一次结束、一次查询记录。然后测试未知工具名、非字典参数、无权限，确认失败时没有实际业务调用。成功后再扩工具数量。

#### 15.5 实际编码顺序和接口约定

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

#### 16.1 规划器究竟负责哪一段

上一步已经能“按名称执行工具”，这一步再决定“该选哪个工具、带什么参数、何时给出答案”。mock 规划器先按关键词规则实现，目的是看清流程，暂时不消耗模型 API。

对于订单问题，第一次 complete 返回工具意图；执行器拿真实结果回来，第二次 complete 才生成摘要。规划器不能把“想查订单”直接写成“已经查到订单”。

#### 16.2 一轮对话为什么可能调用 complete 两次

```text
本轮 user：查询待支付订单
  → complete：返回 search_orders + {status:"pending"}
  → 编排器执行工具，得到真实 orders/total
  → 将调用及结果补入本轮 messages
  → complete：读工具结果，返回最终 content
  → 保存答案，发送 delta/done
```

messages 是本轮规划上下文，包含消息角色和工具中间结果；不是页面中用于渲染气泡的 ref，也不是数据库表本身。

#### 16.3 ToolCall 与工具结果不是同一份东西

| 数据 | 示例形状 | 含义 |
| --- | --- | --- |
| ToolCall.name | search_orders | 想执行哪个已注册工具 |
| ToolCall.arguments | JSON 文本 {"status":"pending"} | 想传哪些业务参数 |
| 工具 result | orders、total 或错误 | 实际执行取得的证据 |
| Completion.content | 本次查到多少订单的文字 | 解释证据或直接回答 |

arguments 是 JSON 文本，执行前先 json.loads 得到字典，再校验。将工具结果以 role=tool 回填时，要保留与调用的关联，不能只把结果当成用户又问了一句话。

#### 16.4 如何避免永远循环或回答旧问题

只有本轮最新 user 之后的工具结果，才用于决定本轮是否已经执行；早先问题的结果不能冒充当前查询结果。下一次用户问“你能做什么”，不应再次因为旧历史含“订单”而查订单。

设置有限循环：没有 tool_calls 就结束；有调用就执行并回填；达到上限给出明确停止结果。故意让测试规划器永远返回调用，验证不会无限请求，然后再测失败结果也能被如实摘要。

#### 16.5 实际编码顺序和接口约定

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

#### 17.1 扩工具数量时保持同一套执行流程

订单链路已通后，日志、用户、角色只是增加不同的业务适配函数。编排器仍使用统一 execute_tool，不应该每加一个工具就新建一条绕过权限和审计的执行路径。

把工具当成一组遵守相同接入规范的函数。每组先能独立运行，再交给规则规划器，最后连到页面。

#### 17.2 十个业务查询工具怎样组成

| 组别 | 工具 | 返回数据的重点 |
| --- | --- | --- |
| 订单两项 | search_orders、get_order | 列表筛选与单条订单详情 |
| 日志四项 | 三类日志查询、diagnose_trace | 不同日志字段，以及追踪号关联 |
| 用户两项 | search_users、get_user | 分页用户列表与指定用户详情 |
| 角色两项 | list_roles、get_permissions | 角色记录与权限树 |

这十个不包含后面的两个代码工具，也不包含三种写预览。数量用于检查目录是否齐全，不代表每个账号都能看到全部工具。

#### 17.3 以 trace 诊断为例认识两个 ID

```text
原请求 R 失败，日志中有 traceId=R
用户问：帮我排查 R
当前助手查询本身的追踪号是 Q
  → 用 R 作为查询条件
  → 用 Q 作为当前 HTTP 调用的 X-Request-Id
  → 汇总属于 R 的错误日志和操作日志
```

R 表示“被查的事故”，Q 表示“这次谁来查”。混用会查到诊断请求自己的日志，导致以为原问题没有记录。

同样，orderId 是数据库数字 ID，不是界面展示的 orderNo；userId 是被查询用户，不一定等于当前 principal.id。当前用户身份始终来自 ctx，不能从查询参数替换。

#### 17.4 每个新工具都过四道检查

选一条已知存在的记录做成功测试，再试空结果、非法参数、无权限。对照业务接口实际字段，再写摘要；不要把订单的 list 字段假设套到所有角色接口，返回列表或树时按各自契约处理。

日志没有匹配记录不能推断“系统从未出错”，需要说明查询条件和范围。诊断结论保留来自日志的证据，不把推测写成已经证实的原因。

#### 17.5 实际编码顺序和接口约定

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

#### 18.1 助手为什么能读代码

本项目的代码工具下载指定 GitHub 仓库到受控缓存，再做文本搜索和区间阅读。它不会直接浏览开发电脑上的整个项目目录，也没有在这里建立向量数据库。

用户问“权限校验在哪里”，先搜索关键词找到路径和行号，再读附近代码，最后引用证据。模型自己说一个函数名不构成代码依据。

#### 18.2 下载 缓存 搜索 阅读各做什么

```text
收到 query
  → ensure_repo 检查缓存是否存在、是否需要刷新
  → 必要时下载固定仓库分支快照
  → 过滤后替换缓存
  → search_code 返回 path/line/snippet
  → read_repo_file 按相对路径与行号读上下文
```

先下载成功再替换正式缓存，避免半个快照被其他请求读到。刷新失败如使用旧缓存，要连同 stale/warning 说明来源状态，不能让用户误认为已经看到最新远程代码。

#### 18.3 哪些参数需要限制

| 输入或配置 | 限制原因 |
| --- | --- |
| 固定仓库 URL、分支 | 搜索来源可解释，不让请求随意访问未知本地路径 |
| path 为缓存内相对路径 | 避免 ../ 或绝对路径越过缓存读取其他文件 |
| startLine / endLine | 按行阅读，限制一次返回体积 |
| limit | 限制命中条数，避免把整个仓库塞给模型 |
| TTL | 降低重复下载；访问时检查，实际实现有最小值限制 |

路径校验需要在解析后的真实目录关系上成立，不能只用字符串 startswith 判断；同名前缀目录不是同一个受控目录。解压快照也要检查路径和文件类型。

#### 18.4 如何证明引用可靠

选远程仓库中已知存在的关键词，搜索后按命中路径与行号读取，人工核对引用。再试不存在文件、越界行号、`../`、网络失败和过期缓存。

在本机修改一行但未推到配置的远程分支，工具仍看不到，这是来源设计。要解释本地未发布代码，不能误把远程检索结果当成本地实时状态。

#### 18.5 实际编码顺序和接口约定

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

#### 19.1 接入模型后哪些部分变化

之前由关键词规则决定工具，现在改为让真实模型根据问题、历史和工具说明选择。权限、业务 handler、会话数据库、人工确认规则继续沿用；模型只替换“规划和生成文字”的部分。

LangChain 负责组织模型与工具的循环。它不是新的业务后端，不能因为用了 AgentExecutor 就省略 execute_tool 的权限检查。

#### 19.2 一次真实模型查询的过程

```text
共同会话流程保存当前问题，取得最近历史
  → 整理提示词、chat_history、input 与工具定义
  → AgentExecutor 请求模型
  → 模型选择 search_orders，框架执行受控工具包装
  → 真实结果回给模型，直到形成最终答案
  → 翻译工具事件、保存答案、发项目自己的 SSE
```

前端继续识别 tool_start/delta/done 等约定，不直接依赖 LangChain 的内部事件结构。框架事件变化应由适配层消化。

#### 19.3 四个提示位置分别存什么

| 位置 | 本次订单问题中的含义 |
| --- | --- |
| system | 助手职责、证据规则、禁止越权和写前确认要求 |
| chat_history | 当前用户该会话的旧问答 |
| input | 本次“查询待支付订单” |
| agent_scratchpad | 本轮模型调用工具与读取结果的过程 |

当前问题已经在数据库历史末尾时，转换历史只去掉末尾那条当前 user，再作为 input 传一次。早先一模一样的问题仍属于真实历史，不应全局去重。

StructuredTool 的包装函数需要绑定本轮工具名称与服务端 context。循环里不绑定 name，可能出现所有包装都指向最后一个工具的问题。模型参数不能覆盖 principal 或 token。

#### 19.4 逐层验证模型接入

先用一个明确只读订单问题，验证模型确实调用工具并引用真实结果，再开放全部已完成工具。health 显示 deepseek/langchain 只证明选择了该分支，不证明 Key、网络和模型调用成功。

本项目拿到最终答案、保存后才切片展示，并未直接转发每个实时模型 token。测试模型错误时检查 error 提示；测试回到 mock 时检查同一业务工具仍可用，不能把规则回退误报为真实模型成功。

#### 19.5 实际编码顺序和接口约定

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

#### 20.1 为什么先开发预览 再开发执行

查询只读取数据，创建订单会改变业务，因此先把用户需求整理成待确认内容，让用户核对客户、产品、金额。此时允许新增 Agent 动作记录，但订单数量必须不变。

例如用户说“给李女士创建 3288 元套餐订单”，助手先展示预览卡。卡片出现表示参数已准备好，不代表已经创建订单。

#### 20.2 三份数据各保存什么

```text
payload：准备交给业务 API 的规范参数
preview：把参数转成用户能读懂的字段和说明
action：把 payload、preview、归属、类型、状态存成一条记录
```

payload 中 amount 是可执行的金额值，preview 可显示货币格式；不能反过来从展示文字解析执行参数。正式确认时使用数据库保存的 payload，而不是信任浏览器重新传来的金额。

#### 20.3 状态名称为什么不完全一样

| 位置 | 值 | 意思 |
| --- | --- | --- |
| 数据库动作 status | pending | 这个动作还没被确认或取消 |
| 工具结果 status | pending_confirmation | 本次工具成功准备了一个需要确认的动作 |
| 工具 kind | write | 这是写入预览能力类别 |
| 页面按钮 | 确认执行 | 用户之后明确触发正式写入 |

kind=write 不能被解释成 handler 立即 POST 订单。本步 handler 校验参数、保存预览并返回动作即可，确认入口尚未完成时按钮保持禁用或不接。

#### 20.4 怎样证明没有提前写业务

生成前记下订单总数，生成预览后再查，应不变；动作表多一条本人、当前会话所属的 pending。刷新详情应恢复卡片，金额负数、手机号错误则不产生可确认的动作。

预览正文用清楚的“待确认”提示，不写“创建成功”。真正成功的提示只能依据下一步业务接口返回的结果。

#### 20.5 实际编码顺序和接口约定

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

#### 21.1 连点确认为什么会产生竞争

两个请求可能几乎同时读到 pending，然后都向 Express 创建订单。禁用前端按钮只能减少操作，阻止不了重复 HTTP、两个浏览器或两个 Python 进程。

因此同一动作的确认和取消要先竞争同一把共享锁，拿到锁之后再读当前状态，再决定是否允许写入。

#### 21.2 把两个确认请求放在同一时间轴看

```text
请求 A：拿到动作锁 → 读 pending → 调 Express → 保存 confirmed → 释放
请求 B：同一时间拿同一锁失败 → 返回“正在处理中”
请求 C：稍后再次确认 → 拿锁 → 读 confirmed → 返回原结果
```

如果先读状态再拿锁，读到的 pending 可能已经过时。锁要覆盖读取、业务调用、状态保存和结果消息，不能发出业务请求前就释放。

#### 21.3 async with 和数据库命名锁分别做什么

| 代码或约定 | 作用 |
| --- | --- |
| async with _action_lock(...) | 进入前取锁，离开时清理；异常时也要清理 |
| GET_LOCK(name, 0) | 在同一 MySQL 实例上竞争指定名称，失败不等待 |
| 同一连接 RELEASE_LOCK | 锁属于取得它的连接，不能换连接释放 |
| 独立短连接 | 持锁时不占业务查询池，避免等待池连接相互卡住 |
| 库名、用户、动作组成键 | 需要互斥的请求拿同一名称，不同动作可分别执行 |

Python 的内存 Lock 只协调当前进程。MySQL 命名锁协调连接到同一实例的进程，但不把 Express 写入与 Agent 状态更新合成一个事务。

#### 21.4 确认 取消和失败如何分别验收

先确认一笔练习动作：一次业务写入、一次成功消息。再重复确认，结果不再新增。另建预览先取消再确认，后者应拒绝；取消不等于撤销已成功的订单。

并发测试要让第一个请求停在业务调用中，再发第二个，才是在检查竞争。还要模拟异常和取消任务，检查锁连接最终关闭。若 Express 已成功但 Agent 保存失败，先核对业务结果，不能直接反复重试。

#### 21.5 实际编码顺序和接口约定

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

#### 22.1 新写能力复用哪些已有部分

订单预览和确认完成后，新增角色、调整角色权限都走同一骨架：参数校验 → 保存预览 → 用户确认 → 锁内调用业务 API → 记录结果。不是为角色再做一套跳过确认的快捷接口。

新增加的是动作类型、参数规则和 Express 方法；归属、状态检查、并发保护继续复用。

#### 22.2 创建角色和修改角色权限的区别

```text
创建角色：name/code/description/可选 permissions
  → 预览 create_role → 确认后 POST /system/roles
修改权限：roleId/完整 permissions 列表
  → 预览 set_role_permissions
  → 确认后 PUT /system/roles/{roleId}/permissions
```

roleId 是要修改的业务角色，actionId 是这次待确认操作。确认接口路径用 actionId；工具 payload 再保存 roleId，不能把两种数字当成一个。

#### 22.3 全量替换是什么意思

假设角色原有权限 A、B，本次 payload.permissions 是 B、C。执行后变成 B、C，A 被移除；不是把 C 追加到 A、B 后面。空列表则意味着清空，不是“不修改”。

| 检查 | 为什么要做 |
| --- | --- |
| 角色 code 格式与唯一性 | 避免非法标识或重复创建 |
| 权限码存在于有效权限树 | 避免保存模型编造的权限 |
| 目标角色存在 | 防止对不存在对象声称成功 |
| 禁止调整 admin | 遵守当前项目的管理员保护规则 |

当前项目这两种能力使用 system:role:list 权限，按现有后端契约实现；不要凭名称自行发明一个不同权限码导致前后端不一致。

#### 22.4 用专用测试角色练习

在练习库准备一个不会影响现有人员的角色，先取消一次预览，确认权限不变；再确认一次，核对目标权限集合；重复 code、未知权限码和 admin 修改都应明确拒绝。

预览要让人能判断最终权限内容，结果提示依据接口返回与最终状态。没有确认或确认失败时，不能显示“角色已更新”。

#### 22.5 实际编码顺序和接口约定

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

#### 23.1 为什么功能能跑还要补页面状态

正常网络下发一问一答只是其中一种情况。请求失败、用户停止、页面切换、登录过期都可能发生。如果状态没有清理，用户会遇到一直转圈、按钮无法再点、A 会话显示 B 内容。

本步把页面当成多个状态相互配合的界面，而不是几个独立按钮。每次状态变化都要对应一个真实事件。

#### 23.2 一次发送的状态变化

```text
空闲：sending=false
  → 发送前校验输入与登录，建立本次 AbortController
  → sending=true，禁重复发送与会话切换
  → 收 session/工具事件/delta，更新各自区域
  → done 后同步正式消息
  → 成功、失败或停止都 finally 恢复 sending
```

停止按钮调用 abort，中断浏览器接收；它不是数据库事务回滚。离开页面时也关闭本次流，避免旧连接持续更新已离开的页面。

#### 23.3 四份列表不要混用

| 状态 | 是什么 | 刷新来源 |
| --- | --- | --- |
| conversations | 会话索引列表 | 列表 API |
| messages | 用户和助手消息 | 详情 API / 当前流 |
| tools | 本轮临时工具进度 | 本轮 SSE |
| actions | 持久化的待确认/已处理动作 | 详情 API / action_preview |

消息正文先转义 HTML，再渲染有限 Markdown。模型输出里出现 `<script>` 时应作为文本显示；不能因为来源叫“助手”就直接信任原始 HTML。

#### 23.4 用反常操作检查恢复能力

分别试网络断开、401、SSE error、连点发送、停止后刷新、离开后返回。每次都问：按钮是否恢复、已收到文字是否保留、页面是否准确说明已发生什么。

快速读取不同会话详情时，也要防旧响应覆盖新选择，可在练习实现中禁用加载期间的切换，或校验本次请求/选择标识。生成中先采用禁止切换的简单规则，理解清楚后再扩并行体验。

#### 23.5 实际编码顺序和接口约定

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

#### 24.1 测试是在证明哪件事

“我点了一次成功”不能证明长历史、竞争、失败释放都正确。把这些难靠手点稳定复现的条件写成测试，下一次修改后才能知道有没有破坏关键行为。

同时，单元测试使用替身，不代表真实 Docker、真实模型一定可用；验收记录要写清楚是在什么环境、用什么数据、证明了哪条行为。

#### 24.2 从容易定位的检查开始

```text
语法与类型 → 单元测试 → 真实 MySQL 命名锁测试
  → 本机前后端只读联调 → 明确测试数据的写入验收
  → 记录通过结果与已知限制 → 再准备部署
```

先看哪个层次失败，再修那个层次。编译失败时没必要先重建数据库，竞争测试失败时也不该用前端禁按钮代替服务端修复。

#### 24.3 测试代码里的替身是什么

| 替身 | 替代什么 | 用来观察什么 |
| --- | --- | --- |
| 内存 SQL 适配 | 真实数据库响应 | 最近窗口与顺序是否正确 |
| 模拟 Express 方法 | 实际业务写 API | 确认一次到底调用了几次 |
| 可暂停业务调用 | 网络等待中的请求 | 第二个确认/取消是否进入竞争 |
| 模拟模型 | 计费网络调用 | 历史、工具选择和错误事件流程 |

替身必须模拟边界并断言结果，不能把正确答案写死后只检查自己返回了它。真实命名锁测试仍需实际练习 MySQL，并确认显式开启的测试没有被 skip。

#### 24.4 留下一条别人能复现的验证记录

记录代码版本、解释器/依赖、配置中的非秘密目标地址、执行命令、实际通过数量、只读问题与结果，以及一次写预览/确认/取消的证据。真实 Key、密码和 token 不放记录里。

请接手者只看记录再跑一次。如果他需要你口头补充“其实这个端口还要改”，说明交接还没完成，应将该条件写回对应步骤。

#### 24.5 实际编码顺序和接口约定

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

### 本步详细操作

#### 25.1 开发可运行与可部署相差在哪里

本机可能已经安装依赖、留着旧配置、手工建过表，所以“在我的终端能启动”还不够。部署要求新环境仅靠源码、依赖清单、配置和初始化步骤也能启动。

本步先整理发布输入。例如 app 中新增 import 某个库，却没写进 requirements，当前电脑可能正常，容器安装时就会缺库。先把这些隐含前提变成明确文件。

#### 25.2 把发布输入分成三类

```text
源码与依赖：Vue、Express、Python、锁文件、requirements
公开构建参数：前端 /api 路径、关闭前端 mock
私有运行参数：DB_PASSWORD、JWT_SECRET、模型 Key
```

公开构建参数会进入浏览器产物，应按用户能看到它来设计。后端秘密只注入对应容器运行环境；不要因为部署方便就给它们添加 VITE_ 前缀。

#### 25.3 本步逐项检查什么

| 检查 | 具体看哪里 | 出错会怎样 |
| --- | --- | --- |
| 所有 import 有依赖来源 | package/锁文件/requirements | 新镜像中导入失败 |
| 聊天已替换阶段性 JSON | 路由与前端调用 | SSE 解析拿到普通 JSON |
| 身份来自 Express | auth 与客户端 | 假登录或不同服务的 token 失败 |
| 数据库初始化明确 | server/scripts 与 Agent schema | 空库无法启动 |
| 前端不含真实秘密 | VITE_* 与源码 | 打包后浏览器可读取秘密 |

部署没有自动补全功能的能力。若第 21 步确认竞争仍失败，先修功能，再发布，不能指望多一个容器解决并发。

#### 25.4 给准备发布的版本留下标记

先记录代码版本和检查结果，再开始构建。未提交练习代码时，至少明确还有哪些本地改动；真正交接时应以可以找回的版本为准。

用第 24 步的证据确认当前成果，再列出运行时需要的配置名称，记录说明而不记录秘密值。这样下一步复制 Docker 骨架时，知道每个文件服务于什么应用。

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

### 本步详细操作

#### 26.1 三个 Dockerfile 为什么还需要 Compose

Dockerfile 只说明“一个镜像怎么打包”，不会自动描述 MySQL 在哪里、Python 如何找到 Express。Compose 再把这些服务、地址、网络和数据卷组织起来。

本项目打包三份应用镜像，数据库直接使用 MySQL 基础镜像；db-init 复用 server 镜像，只换启动命令，因此不是再维护第四套业务源码。

#### 26.2 这些文件怎样合作

```text
Dockerfile.frontend → 前端镜像，运行 Nginx
Dockerfile.server → 业务镜像，运行 Express 或一次性初始化任务
Dockerfile.agent → 助手镜像，运行 Uvicorn
compose.yaml → 引用这些镜像，设置环境、网络、卷和启动依赖
nginx.conf → 前端容器内按 URL 转发两类 API
```

复制的是配置骨架。Docker build 的 context 是当前练习目录，因此 COPY 读取当前练习源码，不会因为 Dockerfile 来自原项目就自动去打包原项目源码。

#### 26.3 项目名 镜像名 服务名不能混为一谈

| 名称 | 示例 | 作用 |
| --- | --- | --- |
| Compose 项目名 | chat-admin-learning-docker | 管理一组容器、网络和卷的前缀 |
| 镜像标签 | chat-admin-learning-agent:local | 指定使用哪个打包产物 |
| 服务名 | agent | Compose 内部通信与命令选择使用 |
| 主机端口 | 8082 | 浏览器从宿主机进入的入口 |

只改项目名，仍可能在 build 时覆盖原项目的镜像标签；只改镜像名，仍可能操作原 Compose 项目的容器与卷。本步要同时完成前两项隔离，下一步再隔离端口/网段。

#### 26.4 修改后先读文件 不急着 up

逐项确认顶层 name、三个 image 标签已经改好，服务名 server/agent 保持与 Nginx 上游一致。替换脚本找不到旧值时应停下查看是否已执行过，而不是重复追加配置。

确认 Dockerfile 中 COPY 所需的目录都存在。此时没有启动新容器；原助手和练习成果可以继续分别存在。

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

### 本步详细操作

#### 27.1 为什么不能把 .env.example 当实际配置

example 是给所有开发者阅读的公开模板，其中是占位密码和默认地址。实际 .env 属于这一套部署，保存真实秘密；生成一次后再有针对性地编辑，不能每次启动都重新随机密码。

例如第一次 MySQL 初始化已经使用密码 A，再把文件改成 B 并重启，已有数据库账号不会自动改成 B，应用反而可能连不上。

#### 27.2 Compose 到容器有两个传值阶段

```text
--env-file deploy/docker/.env
  → Compose 读取变量，替换 ${DB_PASSWORD} 等占位
compose services.environment
  → 选择哪些值放进哪个容器
Python Settings / Express config
  → 从各自进程环境读取，作为应用配置
```

私有文件里定义一个变量，不代表每个容器都会收到它。前端 Nginx 不应收到模型 Key；server 和 agent 都需要相同的业务数据库参数。

#### 27.3 脚本里几个看不懂的写法

| 写法 | 本步作用 |
| --- | --- |
| Path.cwd().name | 确认在练习目录，减少操作错项目 |
| target.exists() | 已有真实配置时停止，保留当前凭据 |
| secrets.token_hex(32) | 为每个秘密生成独立随机值 |
| os.O_EXCL | 创建时拒绝覆盖已存在文件 |
| 0o600 | 文件所有者可读写，其他用户无权直接读取 |
| text.replace | 将模板占位值及练习端口/网段替换为实际值 |

`0o` 是 Python 八进制数字前缀，用于文件权限。脚本不打印密码，是因为“生成成功”不需要把秘密输出到终端记录。

#### 27.4 先核对非秘密值

生成后检查 WEB_PORT、APP_SUBNET、CORS、模式；用 git check-ignore 验证私有文件不进入提交。首次留空模型 Key，先以 mock 跑通身份和真实业务查询。

若需要改现有密码，按数据库账号变更与应用配置一起安排，不通过再次运行生成脚本碰运气。模板更新也不应自动覆盖已有私有配置。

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

### 本步详细操作

#### 28.1 build 做了什么 没做什么

build 根据 Dockerfile 下载基础环境、安装依赖、复制源码、生成镜像。它在准备一个 Linux 运行包，此时并不等于已经启动网站，也不应该连接业务数据库做初始化。

本机 .venv 可能含 macOS 的库，不能直接复制给 Linux；容器按 requirements 重新安装。前端 node_modules 同理，按锁文件在构建环境中安装。

#### 28.2 用前端镜像理解多阶段构建

```text
构建阶段：Node + npm ci + Vue 源码 → 类型检查与 dist
运行阶段：Nginx + dist + nginx.conf → 对外提供静态页面与代理
```

最终前端容器里不需要运行 Vite，也不需要为页面访问保留一整套 Node 开发工具。改 Vue 源码后，要重新构建 dist 并更新 web 镜像，旧运行容器不会自动看到源码变化。

#### 28.3 Dockerfile 的常用指令怎样读

| 指令 | 在本项目中的意思 |
| --- | --- |
| ARG / FROM | 选择构建参数和基础镜像 |
| WORKDIR | 后续文件操作与启动使用的工作目录 |
| COPY | 从构建上下文复制明确文件 |
| RUN | 构建期间执行安装或编译 |
| USER | 运行进程使用的账号，例如 Agent 普通用户 |
| EXPOSE | 说明容器预期监听端口，不等于发布主机端口 |
| CMD | 容器启动时默认执行的命令 |

.dockerignore 决定哪些文件不交给构建器；Git 是否忽略某个文件不是 Docker 的排除规则。公开 .env.production 是前端构建输入，后端私有 .env 应排除。

#### 28.4 根据失败发生的位置排查

下载基础镜像失败看网络与镜像地址；npm ci 失败看锁文件/依赖；类型失败回到前端代码；COPY 失败核对工作目录、上下文和排除规则。不要将所有失败都归为 Docker 有问题。

构建成功后看三个 learning 标签的镜像 ID。镜像存在只证明打包成功，下一步仍要配置启动，再通过真实请求验收。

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

### 本步详细操作

#### 29.1 为什么需要容器网络

容器各有自己的网络环境。Python 容器里的 127.0.0.1 指 Python 自己，不是宿主机，也不是另一个 Express 容器。Compose 的同一网络让它们能通过服务名相互访问。

因此 Agent 访问 `server:3000`，两个后端访问 `mysql:3306`；浏览器只访问主机 8082，再由 Nginx 进入内部网络。

#### 29.2 画出三个方向的地址

```text
浏览器 → 127.0.0.1:8082 → web 容器 80
web → server:3000 或 agent:8000
agent → server:3000/api
server、agent → mysql:3306
```

这些地址属于不同视角。浏览器不能把 server 当公网域名；宿主机也不能因为配置写了内部 3306，就认为 MySQL 已发布到本机 3306。

#### 29.3 卷和依赖条件分别保护什么

| 配置 | 作用 |
| --- | --- |
| mysql_data | MySQL 数据跨容器替换保留 |
| repo_cache | 远程代码缓存跨 Agent 替换保留 |
| service_healthy | 依赖服务健康后再创建启动后续服务 |
| service_completed_successfully | 等一次性初始化成功退出 |
| APP_SUBNET | 当前部署的独立网络地址段，也用于受控代理信任范围 |

缓存挂父目录是因为实现会替换 repo 子目录；如果把挂载点本身当成可重命名目录，刷新会出问题。数据库卷保留数据，不等于提供备份或表结构迁移。

#### 29.4 config --quiet 能证明什么

它验证 Compose 可以解析、必填变量已提供，不启动容器，也不证明镜像可下载、端口未占用或模型网络可达。静态检查通过后，再人工核对端口、网段与项目名，然后才进入首次启动。

Nginx 分流表也在本步核对：更具体的助手路径进 Python，其余 API 进 Express，页面路由回 index。检查 SSE 缓冲关闭和授权头转发后，再看下方逐项说明。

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

### 本步详细操作

#### 30.1 首次启动有两套建表职责

MySQL 镜像先创建账号和空数据库；db-init 再创建业务表与种子；Python 启动时创建 Agent 四张表。三件事相互衔接，不是单独启动一个 MySQL 容器就自动拥有全部应用数据。

本步必须指向练习独立卷。已有原项目数据库无需清空，也不需要为了试部署把旧数据目录挂到新容器。

#### 30.2 为什么不是所有服务同时盲目启动

```text
mysql 健康
  → db-init 成功退出
  → server 健康
  → agent 健康
  → web 在两个后端健康后启动
```

如果只等数据库进程出现，它可能还在初始化，业务就会连接失败；依赖条件等待的是各自配置的就绪标准。启动失败时看卡在哪个条件，不是不断执行相同 up。

#### 30.3 把 up 命令的参数拆开

| 参数 | 意思 |
| --- | --- |
| --project-name | 操作指定的练习服务组 |
| --env-file / -f | 明确实际变量文件与 Compose 文件 |
| up | 创建或更新需要的容器并启动 |
| -d | 后台运行，终端退出后容器继续运行 |
| --no-build | 使用已经构建的镜像，不在这次临时构建 |
| --wait | 等待运行/健康状态，超时或失败要检查原因 |
| --wait-timeout 180 | 等待上限，不是每个请求的超时时间 |

ps -a 显示退出的 db-init；它是 Exited(0) 才算本次初始化成功，Exited(1) 不是“它本来就会退出所以没事”。

#### 30.4 日志和请求一起看

先看 mysql、db-init、server、agent 的日志，再请求业务与助手健康接口。健康接口通过后，仍需下一步登录和查订单证明全链路。

若初始化脚本检测已有角色而跳过种子，这是当前脚本行为。需要升级表结构时设计迁移，不靠反复删除卷、重跑种子来升级已有业务库。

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

### 本步详细操作

#### 31.1 为什么镜像构建成功还要验收页面

构建只能证明代码能打包。部署后还有 Nginx 转发、JWT 是否匹配、数据库是否初始化、SSE 是否及时传递等运行条件，必须发真实请求确认。

本步选择只读订单问题，既覆盖完整助手链路，也避免自动验收脚本随意创建业务订单。登录日志和助手消息仍会保存，应把它们与业务写入区分。

#### 31.2 脚本按什么顺序证明功能

```text
登录取得 token → meta 确认真实身份和 mock 模式
  → 记录订单总数 → 发聊天请求并读取 SSE
  → 检查 session、工具开始/结束、答案和 done
  → 按会话 ID 查询正式消息
  → 再查订单总数，确认查询未新增订单
```

订单数相同不是所有功能正确的充分条件；还要核对事件、工具结果、消息保存和页面。反过来 HTTP 200 也不够，流里出现 error 仍需按失败定位。

#### 31.3 脚本里关键对象怎么读

| 代码或数据 | 作用 |
| --- | --- |
| urllib.request.Request | 组合目标 URL、请求头和可选 JSON 请求体 |
| token 局部变量 | 仅保留本次验收凭证，不打印 |
| response.read().decode() | 在验收脚本中等待整轮流结束后统一检查 |
| raw.split 空行 | 将完整 SSE 分成事件块 |
| assert | 条件不满足时立即报错，不能继续声称通过 |
| conversation_id | 用 session 中的正式 ID 找回持久化结果 |

脚本整轮读完再断言，是为了验收；产品前端仍应逐分片读取并及时渲染。不要把验收脚本的整块读取方式移回正式聊天页面。

#### 31.4 页面和脚本各查一遍

浏览器测试登录、直接打开 /agent、刷新页面、订单查询、工具进度、会话恢复。脚本再核对结构和数量。没有其他并发修改订单的条件下比较前后总数，避免把外部数据变化误判为查询写入。

部署入口的 Network 应停留在 8082 下的 API；若还请求宿主机旧端口，先核对前端构建参数与代理。真实模型模式留到第 33 步，本步明确验证 mock 内部链路。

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

### 本步详细操作

#### 32.1 本地开发前端为何能复用容器后端

你希望修改 Vue 后立即看到变化，同时使用 Docker 中已经运行的登录、订单和助手。这时只让 Vite 启动前端，API 统一代理到所选部署入口即可。

它没有将 Python 或 Node 源码同步进容器；只有前端获得热更新。改后端代码仍要重建对应镜像或另行选择明确的本机后端调试路径。

#### 32.2 两个浏览器入口最终落在同一套后端

```text
开发页面 5173 → Vite /api 代理 → 练习 Nginx 8082
部署页面 8082 → 同一 Nginx
Nginx → 同一 server/agent → 同一练习数据库
```

两个页面可以看到同一账号的会话，但它们不是同一个浏览器来源。来源由协议、主机和端口组成；5173 与 8082 的 localStorage 不共用，localhost 与 127.0.0.1 也不同。

#### 32.3 三个环境变量分别管什么

| 配置 | 意思 |
| --- | --- |
| VITE_API_BASE_URL=/api | 浏览器使用相对 API 根路径 |
| DEV_API_PROXY_TARGET | Vite 将普通业务请求转到哪里 |
| DEV_AGENT_PROXY_TARGET | Vite 将助手请求转到哪里 |

DEV_* 是 Vite 进程读取的代理配置，不是让浏览器直连内部服务名的参数。改后重启 Vite，已有浏览器页再刷新并重新登录所选后端。

#### 32.4 用一条数据证明目标统一

在开发页查一段已有会话，再去部署页用同账号登录，应能看到同一记录。若不同，检查两个代理目标和 token 来源；不要直接导入旧库来掩盖实际连错服务。

如果练习与原项目 Vite 同时运行，给练习指定 5174 --strictPort；相应登录态属于新的来源。当前 agent-learn 8800 是另一条练习代理，保持它的用途明确，不与成品 Agent 混淆。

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

### 本步详细操作

#### 33.1 为何最后才填真实模型 Key

先跑通 mock，可以把数据库、身份、工具、代理问题先排除。现在再引入真实模型，失败范围集中到模型配置、出网、兼容性和工具适配。

mock 不等于假业务：之前已经真实查 Express、保存消息。填 Key 改变的是规划和生成答案的分支。

#### 33.2 环境修改怎样进入新容器

```text
编辑私有 deploy/docker/.env
  → Compose 重新读取变量
  → up 重新创建受影响 Agent 容器
  → Agent 启动时 Settings 读取新进程环境
  → effective 模式决定 mock 或 LangChain
```

restart 只是重启已有容器里的进程，不会自动把 Compose 文件外部修改的环境注入旧容器。修改运行环境时用 up 应用配置；仅配置变化不需要重新安装全部依赖。

#### 33.3 Key 地址和模型名分别是什么

| 字段 | 用途 | 常见混淆 |
| --- | --- | --- |
| DEEPSEEK_API_KEY | 模型服务认证凭据 | 不是管理台 JWT |
| DEEPSEEK_BASE_URL | Python 发模型请求的 API 根地址 | 不是网站页面地址或 Nginx 入口 |
| DEEPSEEK_MODEL | 模型服务识别的模型名 | 填了名字不保证账号有权使用 |
| LLM_MODE | 模式选择规则 | 无 Key 时本项目实际回 mock |

Key 非空只能使代码尝试真实模式，不代表有效。日志和 meta 可以记录模式/模型标识，但不能把 Key 输出给浏览器。

#### 33.4 用工具证据确认真实调用

检查 health/meta 的实际模式，再问一个明确订单查询问题，看到模型选工具、工具成功和最终结果。只出现一段自然语言回答，不足以证明业务查询发生。

失败时分别核对请求地址、模型名、凭据、容器出网和事件错误。回到 mock 也通过修改实际配置后 up；恢复可用不等于证明真实模型问题已修复。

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

### 本步详细操作

#### 34.1 为什么要保留发布前镜像

新的源码 build 后，local 标签会指向新镜像。如果没有记录旧版本，就无法明确“退回哪一个运行包”。发布前为已知正常镜像加保留标签，是让旧产物可以找回。

标签像给某个镜像 ID 起名字，不会备份数据库，也不把当前 .env 保存成历史版本。发布记录还应说明配置与表结构是否有变化。

#### 34.2 发布和回滚分别怎样走

```text
发布：正常旧镜像加保留标签 → 构建新源码 → up 更新 → 健康及业务验收
回滚：确认旧标签 → 将 local 指回旧镜像 → --no-build up → 再验收
```

回滚再加 --build，会按当前源码重建，可能又把标签指回刚才失败的新版本。因此回退命令明确禁构建，并禁止意外拉取另一个同名镜像。

#### 34.3 哪类变化不能只靠镜像处理

| 变化 | 要额外核对什么 |
| --- | --- |
| 前后端接口字段 | 两端镜像版本是否兼容 |
| 数据库表结构 | 旧代码是否还能读取当前表，是否有独立迁移方案 |
| 运行秘密或地址 | 当前私有配置是否适合旧代码，不随意回滚账号凭据 |
| 业务数据写入 | 旧镜像不会自动撤销已经创建的订单 |

db-init 是初始化，不是发布版本迁移系统。应用回滚与数据库恢复是不同操作，不能因为新版本异常就直接覆盖当前数据库。

#### 34.4 做一次可说明的更新演练

先选一个简单、可见的练习改动并记录发布前镜像 ID，更新后用页面与只读链路验收。再按回退命令恢复旧产物，确认显示和镜像 ID 对应。

每次发布使用新的保留标签，避免后一次把前一次的正常版本覆盖掉。回滚后的状态也要记录，接手者应能判断实际运行版本，而不是只看源码文件修改时间。

**检查方式：** 新版本健康、关键只读流程通过，日志无新异常；镜像 ID 能对应发布记录。

**完成标准：** 知道当前运行哪一版、怎样替换、失败时回到哪一版。

**常见问题：** restart 旧容器不会带入新代码；用 --build 回滚会重新构建当前源码，覆盖保留版本的意义；不要先删除数据卷再研究回退。

## 第 35 步 备份并在独立环境恢复验证

**功能目标：** 证明“有持久卷”之外还具备可恢复的备份，不拿当前工作库试恢复。

**涉及文件：** 私有 backups 目录、备份 SQL、独立恢复用 .env。

**动手操作：** 将 backups/ 加入练习 .gitignore 和 .dockerignore，再创建目录。首次示例使用固定文件名；已有文件时换新名字，避免覆盖：

```bash
mkdir -p backups
umask 077
# 在练习栈导出；密码从容器变量读取，不写进命令文本
# 先写 partial，仅导出成功后才形成正式备份文件
if docker compose --project-name chat-admin-learning-docker --env-file deploy/docker/.env -f compose.yaml exec -T mysql sh -c 'MYSQL_PWD="$MYSQL_PASSWORD" mysqldump --single-transaction --no-tablespaces --set-gtid-purged=OFF -u"$MYSQL_USER" "$MYSQL_DATABASE"' > backups/chat-admin-learning.sql.partial; then
    mv backups/chat-admin-learning.sql.partial backups/chat-admin-learning.sql
else
    printf '%s\n' '导出失败，请检查错误；不要将 partial 当作有效备份' >&2
    false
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

### 本步详细操作

#### 35.1 数据卷和备份为什么都需要

命名卷让数据库数据不随容器替换丢失，但误删记录、错误迁移和卷损坏仍会影响数据。SQL 备份把某一时刻的数据导出为可独立保存、验证的文件。

“有一个非空 .sql 文件”也不够。只有在新的独立环境实际导入、核对记录与业务内容，才知道它具备恢复价值。

#### 35.2 备份与恢复各连接哪套服务

```text
源练习项目 learning-docker 的 mysql → 导出 SQL 文件
SQL 文件 → 新项目 learning-restore 的空 mysql
源项目继续保留；恢复项目不复用源卷
```

两者可以都使用 mysql 这个服务名，因为 Compose 项目不同。实际数据卷由不同项目前缀区分，命令中的 --project-name 是防止目标混淆的关键。

#### 35.3 备份命令里的参数怎样读

| 片段 | 本步用途 |
| --- | --- |
| exec -T mysql | 在指定项目的 mysql 容器内执行命令，关闭伪终端 |
| MYSQL_PWD="$MYSQL_PASSWORD" | 从容器已有变量提供密码，不把明文写在示例参数里 |
| mysqldump | 将指定数据库结构和数据导出为 SQL |
| --single-transaction | 事务表按一致性快照导出；期间不要做表结构变更 |
| --no-tablespaces | 不导出表空间相关语句，减少不需要的权限要求 |
| > 文件.partial | 宿主机 shell 把导出输出存到临时文件 |
| < 备份.sql | 宿主机 shell 把文件内容交给恢复容器的 mysql 客户端 |

shell 单引号里的数据库变量交给容器 shell 展开，不是在宿主机展开。重定向符号在容器命令引号外，因此备份文件存放在当前宿主机目录。

#### 35.4 不仅检查导入是否报错

先核对目标项目名、网段和新卷，确认是明确的空恢复库，再导入。比较用户数、订单数、会话数，抽查一段旧会话和一笔订单；必要时只在恢复环境启动应用进行验证。

恢复 SQL 可能重建表，绝不向正在工作的源库试导入。只在独立恢复目标验证，记录备份时间、来源、文件和结果；确认完成后 down 保留卷，不把删除卷写成必需步骤。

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

### 本步详细操作

#### 36.1 接手者需要能判断哪一层出问题

遇到“助手不能用”，原因可能在页面、Nginx、Python、Express、MySQL 或模型服务。直接重建所有容器会丢掉定位线索，也可能让问题暂时消失却没有解释。

先记录具体 URL、时间、HTTP 状态与 trace ID，再沿请求路径看日志。分享日志前遮盖真实 token、密码、用户敏感正文。

#### 36.2 从入口向内部逐层缩小范围

```text
页面打不开 → 主机端口、web 状态、Nginx 日志
页面开了但 API 失败 → 请求路径、代理与上游
401/403 → token 来源、账号状态、入口/业务权限
502/超时 → 对应上游是否健康、地址与容器网络
HTTP 200 但聊天失败 → SSE error、工具和模型事件
数据不一致 → 数据库目标、账号与会话归属
```

浏览器看到 Nginx 502 与 Python 鉴权映射的 502 都需要看响应内容和日志来区分；单个状态码不能唯一确定故障位置。

#### 36.3 常用命令会不会删数据

| 操作 | 对容器和数据的影响 |
| --- | --- |
| ps -a / logs | 查看状态与输出，不重建业务数据 |
| restart | 重启现有容器，不带入新镜像或外部修改的环境 |
| up | 按当前镜像/配置创建或更新服务，命名卷继续挂载 |
| down | 停止并移除项目容器与网络，默认保留命名卷 |
| 删除卷或向库导入 SQL | 会改变数据边界，不作为普通排错第一步 |

restart: unless-stopped 处理进程退出后的重启策略；健康检查显示 unhealthy 本身不等于 Docker 一定会自动重启这个容器。先读日志和实际进程状态。

#### 36.4 交接记录至少能支持四个动作

让接手者独立完成启动、只读验收、停止、再次启动；再能找到更新回退记录和独立恢复验证记录。记录配置在哪里、秘密怎样由负责人提供、哪套卷属于哪套项目，秘密本身不写进公开手册。

若记录里只有“全部通过”而没有命令、目标和结果，就无法复现。按每次实际执行更新证据，也明确哪些真实模型或恢复场景尚未运行。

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
