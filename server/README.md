# ChatAdmin Server

ChatAdmin 的 Node.js 后端服务，技术栈为 **Express 5 + MySQL 8 + JWT**。完整接口契约与数据库设计见根目录 [BACKEND_API.md](../BACKEND_API.md)。

## 前置条件

- Node.js >= 20
- Docker Desktop（用于运行 MySQL 8.4）
- 端口 `3000`、`3306` 可用

## 首次启动

```bash
# 1. 启动 MySQL（在项目根目录执行）
npm run db:up

# 2. 安装依赖
npm install

# 3. 初始化数据库
npm run db:init

# 4. 启动服务
npm run dev
```

服务地址：<http://127.0.0.1:3000/api>  
健康检查：<http://127.0.0.1:3000/api/health>

## 常用命令

```bash
npm run dev        # node --watch 开发模式
npm start          # 生产启动
npm run db:init    # 首次建表 + 种子数据
npm run db:reset   # 删除并重建全部表 + 种子数据（谨慎）
```

在项目根目录也可执行：

```bash
npm run db:up
npm run db:down
npm run server:dev
npm run server:db:init
npm run server:db:reset
```

## 默认连接信息

MySQL 由 `docker-compose.yml` 启动：

| 项 | 值 |
| --- | --- |
| 容器名 | `chat-admin-mysql` |
| 版本 | MySQL 8.4 |
| Host | 127.0.0.1 |
| Port | 3306 |
| Database | chat_admin |
| App user | chat_admin |
| App password | chat_admin_dev_2026 |

后端配置在 `.env`（已被 git 忽略）。`JWT_SECRET` 已生成，请勿提交 `.env`。

## 演示账号

| 角色 | 账号 | 密码 |
| --- | --- | --- |
| 超级管理员 | admin | admin123 |
| 运营管理员 | operator | operator123 |

新增用户和重置密码后的初始密码均为 `Chat@123456`。

## 主要目录

```text
server/
├── src/
│   ├── app.js                 # Express 入口
│   ├── config.js              # 环境变量
│   ├── db.js                  # mysql2 连接池
│   ├── middleware/            # JWT、权限、操作日志、错误处理
│   ├── routes/                # 认证、通知、用户、角色、菜单、订单、日志
│   ├── services/              # 用户/权限查询
│   └── utils/                 # 响应、分页、序列化、校验
├── scripts/
│   ├── init-db.js
│   ├── reset-db.js
│   └── smoke-test.js
├── sql/
│   ├── schema.sql
│   └── seed.sql
├── docker-compose.yml
└── .env
```

## 自动化验证

MySQL 与服务启动后可执行：

```bash
npm run smoke
```

该脚本会登录、验证 CRUD、权限、401/403、订单统计、日志等所有核心流程。

## 智能助手支持

`server/` 同时为根目录的 FastAPI Agent 提供业务数据和可观测性支撑：

- 每个请求生成 `X-Request-Id`/`trace_id`，响应头回写 `X-Request-Id`。
- 失败请求写入 `error_logs`（含 trace_id、方法、路径、状态码、消息、堆栈、脱敏后的请求体）。
- 操作日志增加 `trace_id` 和失败堆栈，可按 trace_id、用户、关键词过滤。
- 新增详情接口：`GET /api/system/users/:id`、`GET /api/business/orders/:id`。
- 新增错误日志接口：`GET /api/monitor/error-logs`（需要 `monitor:log:list`）。
- 种子数据新增权限 `agent:use` 和顶层菜单 `/agent`，admin 与 operator 默认拥有。

Agent 服务不会直接写业务表：只读查询、写操作预览和确认后的写入都通过本服务的 HTTP API 完成。Agent 的启动和工具说明见 [agent-service/README.md](../agent-service/README.md)。

## 生产环境说明

- 生产环境需使用反向代理把 `/api` 转发到 Node 服务，或设置前端 `VITE_API_BASE_URL` 为完整后端地址。
- 修改 `.env` 中的数据库密码和 `JWT_SECRET`。
- `npm run db:reset` 会删除全部数据，仅用于本地开发。
