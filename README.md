# ChatAdmin · 智能运营管理台

新开发者接手智能助手，请先阅读 [智能助手接手指南与导图](docs/agent/README.md)，其中包含功能、架构、时序、动作状态和数据关系图。 没有 Python 基础时，按[零基础阅读路线](docs/agent/README.md#没有-python-基础时的阅读路线)学习功能与源码。

一个开箱即用的 Vue 3 后台管理系统，面向智能客服 / 客户运营场景。前端使用 **Vue 3 + TypeScript + Vite + Ant Design Vue + Pinia + Less**，后端使用 **Express 5 + MySQL 8 + JWT**，并额外提供 **FastAPI + LangChain + DeepSeek** 的智能运维 Agent：对话查询日志、订单、角色权限，或检索 GitHub 仓库代码；写操作先预览、人工确认后才执行。支持真实接口联调，也保留完整 Mock 模式用于纯前端演示。

![ChatAdmin 订单管理](./docs/preview-orders.png)

## ✨ 功能特性

- **主流后台布局**：深色侧边栏、顶部操作栏、面包屑、多标签页、固定头部、响应式折叠。
- **完整权限体系**：登录鉴权、路由守卫、按角色过滤菜单、按钮级 `v-permission` 指令、401 自动跳转。
- **Axios 工程化封装**：请求自动注入 Token、统一错误提示、响应数据解包、业务错误处理、超时与网络异常处理。
- **Pinia 全局状态**：用户信息、登录态、主题设置、侧边栏状态、访问标签页缓存全部由 Pinia 管理。
- **真实后端**：`server/` 提供 Express + MySQL 服务，包含数据库初始化、JWT 登录、RBAC 权限、订单 CRUD、通知、登录日志和操作审计日志。
- **智能运维 Agent**：`agent-service/` 提供 FastAPI + LangChain 服务，使用 `ChatOpenAI`/`AgentExecutor` 编排工具调用，支持 SSE 流式对话、按 trace_id 关联错误/操作日志、查询业务数据、GitHub 远程代码检索；创建订单、创建角色、调整权限必须先预览并由用户确认。
- **Mock 模式**：基于 `axios-mock-adapter`，覆盖全部页面与 CRUD 操作，可通过环境变量切换。
- **明暗主题**：支持明亮 / 深色模式与 7 种品牌色，设置持久化到 localStorage。
- **订单全流程管理**：支持订单新增、编辑、详情查看、删除、状态筛选、关键字搜索与数据导出。
- **实用业务页面**：用户、角色、菜单、订单、登录日志、操作日志、个人中心、403 / 404。
- **Less + 设计变量**：统一样式变量与混合宏，Ant Design Vue 主题 Token 与 CSS 变量协同工作。

## 🚀 快速开始

本地全栈 Docker 已支持前端、Express、Python Agent 和独立 MySQL，通过 `http://localhost:8080` 访问。配置准备、启动与日志命令见 [Docker 部署说明](deploy/docker/README.md)。

### 1. 启动 Docker 后端（默认）

先按 [Docker 部署说明](deploy/docker/README.md)准备配置并启动新栈。本机镜像与实际配置已准备时，可直接运行：

```bash
docker compose --env-file deploy/docker/.env -f compose.yaml up -d --no-build --pull never --wait --wait-timeout 180
```

### 2. 启动本地前端开发服务

```bash
npm ci
npm run dev
```

访问 <http://localhost:5173>。本地 Vue 热更新保留，`/api` 和 `/api/agent` 默认代理到新 Docker 入口 `http://127.0.0.1:8080`，再由 Nginx 分发到容器后端。5173 与部署页面 8080 使用同一新库。

```dotenv
# .env.development：DEV_* 只供 Vite 配置使用
VITE_API_BASE_URL=/api
VITE_USE_MOCK=false
DEV_API_PROXY_TARGET=http://127.0.0.1:8080
DEV_AGENT_PROXY_TARGET=http://127.0.0.1:8080
```

只使用部署版前端时访问 <http://localhost:8080>。开发代理只改变请求去向；修改 Node/Python 源码后仍需重新构建对应 Docker 镜像。

### 可选的本机后端调试

需要独立调试宿主机 Express/Python 时，先准备各自依赖与配置，再运行 `npm run server:dev` 和 `npm run agent:dev`。将开发配置显式切回：

```dotenv
DEV_API_PROXY_TARGET=http://127.0.0.1:3000
DEV_AGENT_PROXY_TARGET=http://127.0.0.1:8000
```

改后重启 Vite。旧开发库与新 Docker 库独立；切换后旧令牌可能失效，需重新登录。数据库和 Agent 首次设置见 [server README](server/README.md) 与 [Agent README](agent-service/README.md)。

### 纯前端 Mock 模式（可选）

```dotenv
# .env.development
VITE_USE_MOCK=true
```

Mock 请求会被浏览器端拦截，不会进入网络，因此 Vite 代理配置可以保留。当前默认配置连接真实后端，`.env.development` 中 `VITE_USE_MOCK=false`。

### 生产构建

```bash
npm run build
npm run preview
```

生产环境需要将 `/api` 反向代理到 Express，并将 `/api/agent` 代理到 FastAPI，或设置完整的 `VITE_API_BASE_URL`。

### 演示账号

| 角色 | 账号 | 密码 | 权限说明 |
| --- | --- | --- | --- |
| 超级管理员 | `admin` | `admin123` | 全部菜单与操作权限 |
| 运营管理员 | `operator` | `operator123` | 订单、日志、智能助手、个人中心 |

登录页内置“演示账号”快捷填充按钮，点击即可填入账号。登录后默认进入订单管理页面。

> 默认连接 MySQL 数据库，数据会持久化。Mock 模式下的数据只保存在浏览器内存中。

## 🧱 技术栈

| 技术 | 说明 |
| --- | --- |
| Vue 3.5 | Composition API + `<script setup>` |
| Vite 7 | 开发、构建与按路由代码分割 |
| TypeScript 5.9 | 严格类型检查 |
| Ant Design Vue 4 | 组件库、主题 Token、图标 |
| Pinia 3 | 用户、布局、标签页状态 |
| Vue Router 4 | 路由配置、权限守卫、页面缓存 |
| Axios | 请求封装与响应拦截 |
| axios-mock-adapter | 可选的全接口 Mock |
| Express 5 | Node.js 后端服务 |
| MySQL 8.4 | 业务数据库 |
| JWT + bcryptjs | 认证与密码哈希 |
| FastAPI | Agent 编排、SSE、工具调用 |
| aiomysql | Agent 会话与待确认动作存储 |
| LangChain + ChatOpenAI | 工具调用 Agent 编排（DeepSeek 兼容，可 mock） |
| Less | 样式预处理 |

## 📁 目录结构

```text
chat-admin
├── server/                     # Express + MySQL 业务后端
│   ├── src/                    # 路由、中间件、服务、工具
│   ├── sql/                    # schema.sql / seed.sql
│   ├── scripts/                # 初始化、重置、冒烟测试
│   ├── docker-compose.yml      # MySQL 8.4
│   └── README.md               # 后端启动说明
├── agent-service/              # FastAPI 智能运维 Agent
│   ├── app/                    # 配置、认证、工具、LLM、SSE 编排
│   ├── sql/schema.sql          # agent_* 四张表
│   ├── scripts/clear-data.py   # 清空 Agent 会话数据
│   ├── requirements.txt
│   └── README.md               # Agent 启动与工具说明
├── public/
├── src/
│   ├── api/                    # 接口定义与 Axios 封装
│   │   ├── request.ts          # 请求/响应拦截器
│   │   ├── auth.ts
│   │   ├── system.ts
│   │   ├── business.ts
│   │   ├── logs.ts
│   │   └── agent.ts            # Agent REST + SSE 客户端
│   ├── components/             # 通用组件
│   │   ├── AppLogo.vue
│   │   ├── MenuIcon.vue
│   │   ├── PageHeader.vue
│   │   ├── ThemeIcon.vue
│   │   └── UserAvatar.vue
│   ├── directives/             # v-permission 权限指令
│   ├── layouts/
│   │   ├── BasicLayout.vue     # 主布局
│   │   ├── RouteView.vue       # 分组路由容器
│   │   └── components/         # 侧边栏、顶栏、标签页、搜索、设置
│   ├── mock/
│   │   ├── index.ts            # Mock 注册入口
│   │   ├── db.ts               # Mock 数据源
│   │   ├── auth.ts
│   │   ├── system.ts
│   │   └── business.ts
│   ├── router/
│   │   ├── index.ts
│   │   ├── routes.ts           # 路由与菜单元信息
│   │   └── guard.ts            # 登录/权限守卫、NProgress
│   ├── stores/
│   │   ├── app.ts              # 主题、折叠、显示设置
│   │   ├── tabs.ts             # 多标签页与 keep-alive 缓存
│   │   └── user.ts             # 登录态、资料、权限
│   ├── styles/
│   │   ├── variables.less
│   │   └── index.less
│   ├── types/                  # 业务类型、Agent 类型与路由 Meta 扩展
│   ├── utils/                  # 存储、格式化、导出、权限
│   ├── views/                  # 页面（含 agent/ 智能助手工作台）
│   ├── App.vue                 # Ant Design Vue 主题配置
│   └── main.ts
├── .env.development
├── .env.production
├── vite.config.ts
└── package.json
```

## 🧭 菜单结构

```text
智能助手（agent:use）
系统管理
  ├── 用户管理
  ├── 角色管理
  └── 菜单管理
业务管理
  └── 订单管理（默认首页）
系统监控
  ├── 登录日志
  └── 操作日志
个人中心（用户菜单入口）
```

## 🔐 鉴权与权限

1. 登录成功后，Token 与用户信息写入 Pinia + localStorage。
2. 全局路由守卫校验 Token；无 Token 跳转 `/login?redirect=...`。
3. 路由通过 `meta.permission` 声明访问所需权限，守卫校验失败跳转 `/403`。
4. 侧边栏菜单根据权限动态过滤，运营管理员只能看到智能助手、业务管理、系统监控等授权菜单。
5. 操作按钮使用 `v-permission="'system:user:add'"`，无权限时自动移除。
6. 任何接口返回 `401`，Axios 响应拦截器清理登录态并跳转登录页。
7. 退出登录后清空 Pinia 状态、Token、标签页缓存。

## 🌐 接口与后端

接口统一返回结构：

```ts
interface ApiResponse<T> {
  code: number
  message: string
  data: T
}
```

Axios 响应拦截器会自动解包 `data`，业务层直接使用：

```ts
const list = await getUsersApi({ page: 1, pageSize: 10 })
```

当前默认链路：

```text
Vue 开发服务 (5173)
  └── /api/* → Vite proxy → Docker Nginx (8080)
                              ├── /api/agent/* → FastAPI Agent (容器 8000)
                              └── 其他 /api/* → Express (容器 3000)
                                                  └── 独立 Docker MySQL
```

浏览器直接访问 8080 时，使用构建后的前端，也连接同一套后端。Agent 通过当前用户 JWT 调 Express，按配置走 LangChain/DeepSeek 或本地规则，并提供 GitHub 只读代码检索。

- 后端启动与数据库说明：[server/README.md](./server/README.md)
- Agent 启动、工具与安全边界：[agent-service/README.md](./agent-service/README.md)
- 完整数据库设计、接口入参出参与 Node 实现参考：[BACKEND_API.md](./BACKEND_API.md)
- Docker 模式由 db-init 任务自动初始化新库；独立本机模式才执行 `npm run server:db:init`
- 需要重置业务演示数据时执行 `npm run server:db:reset`（会删除全部业务数据）
- 需要清空 Agent 会话数据时执行 `npm run agent:db:clear`（不影响业务表）

## 🤖 智能助手

智能助手入口位于侧边栏顶部，路由 `/agent`，要求 `agent:use` 权限。它把日志、订单、角色权限和远程代码作为证据，先查询再回答。

![智能助手](./docs/preview-agent.png)

- **诊断**：按关键词查错误日志、操作日志、登录失败日志；给一个 trace_id，联合错误日志与操作日志定位一次请求。
- **业务查询**：订单列表/详情、用户、角色与权限；工具按当前账号权限动态过滤，不会绕过 Express RBAC。
- **代码检索**：只读取 GitHub 仓库 `QDmqf/chat-admin` 的远程快照，返回文件路径和行号；不读取本地工作区。
- **写操作预览**：创建订单、创建角色、调整角色权限先生成待确认卡片；只有点击「确认执行」才会由 FastAPI 调用 Express 落库，取消不会产生变更。
- **流式交互**：POST SSE 返回 `session / thinking / tool_start / tool_result / action_preview / delta / done` 事件，支持停止生成、会话历史和工具轨迹。
- **无 Key 也能演示**：未配置 `DEEPSEEK_API_KEY` 时使用本地 mock 规划器，查询与写预览仍真实调用 Express。

写操作确认卡片：

![智能助手待确认动作](./docs/preview-agent-action.png)

确认后，工具轨迹和动作卡片会同步更新为「已完成 / 已执行」，并展示写库结果：

![智能助手确认执行](./docs/preview-agent-action-confirmed.png)

## 🎨 主题与样式

- Ant Design Vue 主题 Token 在 `src/App.vue` 中集中配置。
- 明暗色与品牌色由 `useAppStore` 管理并持久化。
- Less 变量与 Mixin 位于 `src/styles/variables.less`，通过 Vite `additionalData` 全局注入。
- 自定义组件使用 CSS 变量，随主题自动切换。

## 📦 可用脚本

```bash
# 前端
npm run dev              # Vite 开发服务器
npm run type-check       # vue-tsc 类型检查
npm run build            # 类型检查 + 生产构建
npm run preview          # 预览构建产物

# 数据库
npm run db:up            # 启动 MySQL 8.4
npm run db:down          # 停止 MySQL 容器
npm run server:db:init   # 初始化数据库
npm run server:db:reset  # 重建数据库并恢复种子数据

# 后端
npm run server:dev       # Express 开发模式（node --watch）
npm run server:start     # Express 生产启动

# 智能助手
npm run agent:dev        # FastAPI 开发模式（--reload）
npm run agent:start      # FastAPI 生产启动
npm run agent:db:clear   # 清空 Agent 会话/动作数据
```

## 📝 开发约定

- 页面组件使用 `defineOptions({ name: 'XxxView' })`，以支持多标签页 `keep-alive` 缓存。
- 带权限的页面在路由 `meta` 中声明 `permission`；隐藏菜单使用 `meta.hidden`，不进入标签页使用 `meta.hideTab`。
- 新增页面后，同步在 `src/router/routes.ts` 注册，并在 `src/mock/db.ts` 补充对应菜单配置。

---

© 2026 ChatAdmin · Vue 3 + Ant Design Vue + Vite

## 🧩 后端与 Agent 开发

- 业务后端：[server/](server/)
- 后端启动说明：[server/README.md](server/README.md)
- Agent 服务：[agent-service/](agent-service/)
- Agent 启动、工具、权限与安全边界：[agent-service/README.md](agent-service/README.md)
- 数据库表结构、接口入参出参、权限与 Node 实现参考：[BACKEND_API.md](BACKEND_API.md)
- 当前 Docker 全栈配置与运行说明：[deploy/docker/README.md](deploy/docker/README.md)
- 后端冒烟测试：`npm --prefix server run smoke`
- 当前开发链路的 Agent 健康检查：`curl http://127.0.0.1:5173/api/agent/health`（经 Vite 进入 Docker）

