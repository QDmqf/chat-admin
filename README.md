# ChatAdmin · 智能运营管理台

一个开箱即用的 Vue 3 后台管理系统，面向智能客服 / 客户运营场景。前端使用 **Vue 3 + TypeScript + Vite + Ant Design Vue + Pinia + Less**，并提供基于 **Express 5 + MySQL 8 + JWT** 的可运行后端服务。支持真实接口联调，也保留完整 Mock 模式用于纯前端演示。

![ChatAdmin 订单管理](./docs/preview-orders.png)

## ✨ 功能特性

- **主流后台布局**：深色侧边栏、顶部操作栏、面包屑、多标签页、固定头部、响应式折叠。
- **完整权限体系**：登录鉴权、路由守卫、按角色过滤菜单、按钮级 `v-permission` 指令、401 自动跳转。
- **Axios 工程化封装**：请求自动注入 Token、统一错误提示、响应数据解包、业务错误处理、超时与网络异常处理。
- **Pinia 全局状态**：用户信息、登录态、主题设置、侧边栏状态、访问标签页缓存全部由 Pinia 管理。
- **真实后端**：`server/` 提供 Express + MySQL 服务，包含数据库初始化、JWT 登录、RBAC 权限、订单 CRUD、通知、登录日志和操作审计日志。
- **Mock 模式**：基于 `axios-mock-adapter`，覆盖全部页面与 CRUD 操作，可通过环境变量切换。
- **明暗主题**：支持明亮 / 深色模式与 7 种品牌色，设置持久化到 localStorage。
- **订单全流程管理**：支持订单新增、编辑、详情查看、删除、状态筛选、关键字搜索与数据导出。
- **实用业务页面**：用户、角色、菜单、订单、登录日志、操作日志、个人中心、403 / 404。
- **Less + 设计变量**：统一样式变量与混合宏，Ant Design Vue 主题 Token 与 CSS 变量协同工作。

## 🚀 快速开始

### 1. 启动后端（推荐）

前置条件：Node.js >= 20、Docker Desktop 已启动。

```bash
# 安装前端 + 后端依赖
npm install
npm --prefix server install

# 启动 MySQL 8.4
npm run db:up

# 首次初始化表结构和种子数据
npm run server:db:init

# 启动 Express 服务（端口 3000）
npm run server:dev
```

### 2. 启动前端

```bash
npm run dev
```

默认访问地址：<http://localhost:5173>。前端通过 Vite 代理将 `/api` 转发到 `http://127.0.0.1:3000`。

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

生产环境需要将 `/api` 反向代理到 Node 服务，或设置完整的 `VITE_API_BASE_URL`。

### 演示账号

| 角色 | 账号 | 密码 | 权限说明 |
| --- | --- | --- | --- |
| 超级管理员 | `admin` | `admin123` | 全部菜单与操作权限 |
| 运营管理员 | `operator` | `operator123` | 订单、日志、个人中心 |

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
| Less | 样式预处理 |

## 📁 目录结构

```text
chat-admin
├── server/                     # Express + MySQL 后端
│   ├── src/                    # 路由、中间件、服务、工具
│   ├── sql/                    # schema.sql / seed.sql
│   ├── scripts/                # 初始化、重置、冒烟测试
│   ├── docker-compose.yml      # MySQL 8.4
│   └── README.md               # 后端启动说明
├── public/
├── src/
│   ├── api/                    # 接口定义与 Axios 封装
│   │   ├── request.ts          # 请求/响应拦截器
│   │   ├── auth.ts
│   │   ├── system.ts
│   │   ├── business.ts
│   │   └── logs.ts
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
│   ├── types/                  # 业务类型与路由 Meta 扩展
│   ├── utils/                  # 存储、格式化、导出、权限
│   ├── views/                  # 页面
│   ├── App.vue                 # Ant Design Vue 主题配置
│   └── main.ts
├── .env.development
├── .env.production
├── vite.config.ts
└── package.json
```

## 🧭 菜单结构

```text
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
4. 侧边栏菜单根据权限动态过滤，运营管理员只能看到业务管理、系统监控等授权菜单。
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
Vue (5173) -> Vite /api proxy -> Express (3000) -> MySQL (3306)
```

- 后端启动与数据库说明：[server/README.md](./server/README.md)
- 完整数据库设计、30 个接口契约：[BACKEND_API.md](./BACKEND_API.md)
- 首次启动后端后执行 `npm run server:db:init`
- 需要重置演示数据时执行 `npm run server:db:reset`（会删除全部数据）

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
```

## 📝 开发约定

- 页面组件使用 `defineOptions({ name: 'XxxView' })`，以支持多标签页 `keep-alive` 缓存。
- 带权限的页面在路由 `meta` 中声明 `permission`；隐藏菜单使用 `meta.hidden`，不进入标签页使用 `meta.hideTab`。
- 新增页面后，同步在 `src/router/routes.ts` 注册，并在 `src/mock/db.ts` 补充对应菜单配置。

---

© 2026 ChatAdmin · Vue 3 + Ant Design Vue + Vite

## 🧩 后端开发

- 后端源码：[server/](server/)
- 启动说明：[server/README.md](server/README.md)
- 数据库表结构、接口入参出参、权限与 Node 实现参考：[BACKEND_API.md](BACKEND_API.md)
- 后端冒烟测试：`npm --prefix server run smoke`

