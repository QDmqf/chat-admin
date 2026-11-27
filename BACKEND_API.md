# ChatAdmin 后端接口与数据库设计文档

> 适用前端：ChatAdmin（Vue 3 + Ant Design Vue + Pinia）  
> 目标技术栈：**Node.js + Express + MySQL 8**  
> 文档更新时间：2026-11-27
> 前端 API Base URL：`/api`

本文档以当前前端代码、TypeScript 类型和 Mock 行为为唯一依据，梳理了前端实际调用的全部接口、字段和业务规则。对应后端实现已落地在 `server/` 目录（Express + MySQL 8），前端默认通过 `/api` 代理连接该服务。

---

## 1. 当前功能范围

当前前端包含以下模块：

- 登录 / 退出 / 个人资料 / 修改密码
- 通知中心
- 系统管理：用户管理、角色管理、菜单管理
- 业务管理：订单管理（增删改查）
- 系统监控：登录日志、操作日志
- 智能助手：FastAPI 服务提供的日志诊断、业务查询、GitHub 代码检索与写操作预览/确认
- 个人中心

已移除、**不需要开发**的模块：

- 工作台
- 数据分析
- 部门管理
- 会话管理

> 订单导出、日志导出、用户导出目前是前端本地 CSV 导出，不请求后端，因此不需要提供导出接口。权限中的 `business:order:export`、`monitor:log:export` 仅作为后续扩展预留。

---

## 2. 后端技术栈建议

```text
Node.js >= 20
Express 4/5
mysql2/promise
jsonwebtoken
bcryptjs（或 bcrypt）
cors
dotenv
zod / express-validator（参数校验，可选）
dayjs（时间格式化，可选）
```

当前仓库已包含完整的 `server/` 工程，直接安装依赖即可：

```bash
cd server
npm install
```

当前实现目录（已落地）：

```text
server/
├── src/
│   ├── app.js                 # Express 入口
│   ├── db.js                  # mysql2 连接池
│   ├── config.js              # 环境变量
│   ├── middleware/
│   │   ├── auth.js            # JWT 鉴权
│   │   ├── permission.js      # 权限校验
│   │   ├── operationLog.js    # 操作日志
│   │   └── errorHandler.js
│   ├── routes/
│   │   ├── auth.js
│   │   ├── notifications.js
│   │   ├── users.js
│   │   ├── roles.js
│   │   ├── menus.js
│   │   ├── orders.js
│   │   └── logs.js
│   └── utils/
│       ├── response.js
│       ├── pagination.js
│       └── serializers.js
├── sql/
│   ├── schema.sql
│   └── seed.sql
├── .env
└── package.json
```

环境变量示例：

```dotenv
PORT=3000

DB_HOST=127.0.0.1
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_password
DB_NAME=chat_admin

JWT_SECRET=please-change-to-a-random-secret
JWT_EXPIRES_IN=2h
JWT_REFRESH_EXPIRES_IN=7d

CORS_ORIGIN=http://localhost:5173
TZ=Asia/Shanghai
```

---

## 3. 通用接口约定

### 3.1 URL 与请求头

所有接口统一挂载在 `/api` 下，例如：

```text
POST /api/auth/login
GET  /api/business/orders
```

除登录接口外，所有接口必须携带：

```http
Authorization: Bearer <access_token>
Content-Type: application/json;charset=UTF-8
```

前端还会发送可选请求头：

```http
X-Request-Id: chat-admin-1720000000000-abcd12
```

后端可用于链路追踪，不强制使用。

### 3.2 统一响应结构

成功和失败都必须返回统一 JSON 信封：

```json
{
  "code": 200,
  "message": "success",
  "data": {}
}
```

```ts
interface ApiResponse<T = unknown> {
  code: number
  message: string
  data: T
}
```

- HTTP 成功请求通常使用 `HTTP 200 + code 200`。
- 列表数据放入 `data.list`。
- 无返回数据的接口（删除、修改密码、标记已读）返回 `data: null`。
- 前端 Axios 响应拦截器会自动解包 `data`，业务代码直接拿到 `data` 内容，因此**不要把业务数据再包一层 `data` 字段**。

### 3.3 HTTP 状态码与业务状态码

前端同时兼容“HTTP 200 + 业务 code 非 200”的 Mock 方式，也兼容标准 HTTP 错误码。推荐后端使用标准 HTTP 状态码：

| HTTP | code | 场景 | 前端表现 |
| --- | --- | --- | --- |
| 200 | 200 | 成功 | 正常返回数据 |
| 400 | 400 | 参数错误、重复账号、原密码错误、业务校验失败 | 显示 message |
| 401 | 401 | 未登录、Token 无效/过期 | 清理登录态并跳转登录页 |
| 403 | 403 | 无接口权限、账号停用 | 显示 message |
| 404 | 404 | 资源不存在 | 显示 message |
| 429 | 429 | 请求过于频繁（可选） | 显示 message |
| 500 | 500 | 未捕获异常 | 显示 message |

错误响应示例：

```json
{
  "code": 400,
  "message": "客户手机号格式不正确",
  "data": null
}
```

**注意：`401` 必须返回真实 HTTP 401，前端才会自动清理 Token 并跳转登录页。**

### 3.4 分页约定

所有列表分页接口统一入参：

| 字段 | 类型 | 必填 | 默认 | 说明 |
| --- | --- | --- | --- | --- |
| page | number | 否 | 1 | 页码，从 1 开始 |
| pageSize | number | 否 | 10 | 每页数量，建议限制最大 100 |

统一分页响应：

```ts
interface PageResult<T> {
  list: T[]
  total: number
  page: number
  pageSize: number
}
```

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "list": [],
    "total": 0,
    "page": 1,
    "pageSize": 10
  }
}
```

空字符串查询参数按“未传”处理。

### 3.5 鉴权与权限

- 登录成功后签发 JWT。
- JWT 建议 payload：

```json
{
  "sub": 1,
  "username": "admin",
  "roleCode": "admin"
}
```

- 每次请求鉴权时重新查询用户状态，禁止 `status = disabled` 的用户继续访问。
- 超级管理员角色 `admin` 直接拥有全部权限，不依赖 `role_permissions` 校验。
- 普通角色通过 `role_permissions` 查询权限。
- 前端侧边栏和按钮权限来自 `GET /api/auth/profile` 返回的 `permissions` 字段。
- 后端仍必须对每个接口做权限校验，不能只依赖前端隐藏按钮。

建议权限校验的中间件逻辑：

```js
export function requirePermission(code) {
  return async (req, res, next) => {
    if (req.user.roleCode === 'admin') return next()

    const [rows] = await pool.query(
      `SELECT 1
         FROM role_permissions rp
         JOIN permissions p ON p.id = rp.permission_id
        WHERE rp.role_id = ? AND p.code = ?
        LIMIT 1`,
      [req.user.roleId, code],
    )

    if (!rows.length) {
      return res.status(403).json({
        code: 403,
        message: '当前账号没有操作权限',
        data: null,
      })
    }
    next()
  }
}
```

### 3.6 数据格式

| 数据 | 格式要求 |
| --- | --- |
| 日期时间 | 字符串 `YYYY-MM-DD HH:mm:ss` |
| 日期 | 字符串 `YYYY-MM-DD` |
| 金额 | JSON 返回 number，MySQL 使用 `DECIMAL(12,2)`，查询后 `Number(row.amount)` |
| 布尔值 | JSON 返回 `true / false`，MySQL 使用 `TINYINT(1)` |
| 空时间 | `lastLogin` 无值时返回字符串 `"-"` |
| 主键 | 返回 number；当前前端类型为 `number` |
| 排序 | 用户按创建时间/ID 倒序；订单、日志按创建时间倒序；菜单按 `sort ASC` |

### 3.7 权限标识

当前系统全部权限节点如下（与 `GET /api/system/permissions` 返回一致）：

```text
system                          系统管理（分组）
├── system:user:list            用户查询
│   ├── system:user:add         新增用户
│   ├── system:user:edit        编辑用户 / 重置密码
│   └── system:user:delete      删除用户 / 批量删除
├── system:role:list            角色管理（含角色增删改、分配权限）
└── system:menu:list            菜单管理

business                        业务管理（分组）
├── business:order:list         订单查询、订单统计
├── business:order:add          新增订单
├── business:order:edit         编辑订单
├── business:order:delete       删除订单
└── business:order:export       导出订单（前端本地导出预留）

monitor                         系统监控（分组）
├── monitor:log:list            登录日志、操作日志查询
└── monitor:log:export          导出日志（前端本地导出预留）

profile:view                    个人中心

agent                           智能助手（分组）
└── agent:use                   使用智能助手（代码检索、会话与工具）
```

`system`、`business`、`monitor`、`agent` 只是分组节点，不写入 `role_permissions`；其余为可分配权限。

默认角色权限建议：

| 角色 | code | 默认权限 |
| --- | --- | --- |
| 超级管理员 | admin | 全部权限，接口层使用 `*:*:*` |
| 运营管理员 | operator | 订单全部权限、日志查看、智能助手、个人中心 |
| 客服主管 | service | 用户查询、个人中心 |
| 财务专员 | finance | 订单查询、导出、个人中心 |
| 只读访客 | guest | 个人中心 |

---

## 4. 数据库设计

### 4.1 表清单

| 表名 | 用途 | 关联关系 |
| --- | --- | --- |
| roles | 角色 | 1 个角色对应多个用户 |
| users | 用户账号 | `role_id -> roles.id` |
| permissions | 权限树 | `parent_id -> permissions.id` |
| role_permissions | 角色-权限关系 | 多对多中间表 |
| menus | 后台菜单树 | `parent_id -> menus.id` |
| orders | 订单 | 独立业务表 |
| notifications | 站内通知 | `user_id -> users.id` |
| login_logs | 登录日志 | `user_id -> users.id`（可为空） |
| operation_logs | 操作审计日志 | `operator_user_id -> users.id`（可为空） |
| error_logs | API 异常日志（供智能助手只读诊断） | `user_id -> users.id`（可为空） |

不需要创建 `departments` 表。用户表中的 `department` 是普通字符串字段，前端提供的可选值固定为：

```text
技术中心
产品设计部
市场运营部
客户成功部
财务部
人力资源部
```

### 4.2 完整 DDL

```sql
CREATE DATABASE IF NOT EXISTS chat_admin
  DEFAULT CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE chat_admin;

SET NAMES utf8mb4;
SET time_zone = '+08:00';

-- =========================================================
-- 1. 角色
-- =========================================================
CREATE TABLE roles (
  id          INT UNSIGNED NOT NULL AUTO_INCREMENT,
  name        VARCHAR(50) NOT NULL COMMENT '角色名称',
  code        VARCHAR(32) NOT NULL COMMENT '角色标识，如 admin/operator',
  description VARCHAR(255) NOT NULL DEFAULT '' COMMENT '角色说明',
  color       CHAR(7) NOT NULL DEFAULT '#6366f1' COMMENT '角色标识色',
  status      ENUM('active', 'disabled') NOT NULL DEFAULT 'active',
  created_at  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_roles_code (code)
) ENGINE = InnoDB COMMENT = '角色表';

-- =========================================================
-- 2. 用户
-- =========================================================
CREATE TABLE users (
  id            INT UNSIGNED NOT NULL AUTO_INCREMENT,
  name          VARCHAR(50) NOT NULL COMMENT '姓名',
  username      VARCHAR(50) NOT NULL COMMENT '登录账号',
  password_hash VARCHAR(255) NOT NULL COMMENT 'bcrypt 密码哈希',
  email         VARCHAR(120) NOT NULL,
  phone         VARCHAR(20) NOT NULL,
  department    VARCHAR(64) NOT NULL DEFAULT '' COMMENT '所属部门名称',
  role_id       INT UNSIGNED NOT NULL,
  status        ENUM('active', 'disabled') NOT NULL DEFAULT 'active',
  avatar_color  CHAR(7) NOT NULL DEFAULT '#6366f1',
  bio           VARCHAR(255) NULL,
  location      VARCHAR(64) NULL,
  last_login_at DATETIME NULL,
  created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_users_username (username),
  KEY idx_users_role (role_id),
  KEY idx_users_status (status),
  KEY idx_users_department (department),
  CONSTRAINT fk_users_role
    FOREIGN KEY (role_id) REFERENCES roles (id)
    ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE = InnoDB COMMENT = '后台用户表';

-- =========================================================
-- 3. 权限树
-- =========================================================
CREATE TABLE permissions (
  id        INT UNSIGNED NOT NULL AUTO_INCREMENT,
  parent_id INT UNSIGNED NULL COMMENT 'NULL 表示根分组',
  code      VARCHAR(64) NOT NULL COMMENT '权限标识，如 system:user:add',
  title     VARCHAR(64) NOT NULL COMMENT '权限名称',
  sort      INT NOT NULL DEFAULT 0,
  PRIMARY KEY (id),
  UNIQUE KEY uk_permissions_code (code),
  KEY idx_permissions_parent (parent_id),
  CONSTRAINT fk_permissions_parent
    FOREIGN KEY (parent_id) REFERENCES permissions (id)
    ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE = InnoDB COMMENT = '权限节点表';

-- =========================================================
-- 4. 角色-权限关系
-- =========================================================
CREATE TABLE role_permissions (
  role_id       INT UNSIGNED NOT NULL,
  permission_id INT UNSIGNED NOT NULL,
  PRIMARY KEY (role_id, permission_id),
  CONSTRAINT fk_rp_role
    FOREIGN KEY (role_id) REFERENCES roles (id)
    ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT fk_rp_permission
    FOREIGN KEY (permission_id) REFERENCES permissions (id)
    ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE = InnoDB COMMENT = '角色权限关系表';

-- =========================================================
-- 5. 菜单
-- =========================================================
CREATE TABLE menus (
  id         INT UNSIGNED NOT NULL AUTO_INCREMENT,
  parent_id  INT UNSIGNED NULL COMMENT 'NULL 表示一级菜单',
  title      VARCHAR(64) NOT NULL,
  name       VARCHAR(64) NOT NULL COMMENT '前端路由 name',
  path       VARCHAR(255) NOT NULL DEFAULT '',
  icon       VARCHAR(64) NOT NULL DEFAULT 'menu',
  type       ENUM('directory', 'menu', 'button') NOT NULL DEFAULT 'menu',
  permission VARCHAR(64) NOT NULL DEFAULT '' COMMENT '权限标识，可为空',
  sort       INT NOT NULL DEFAULT 1,
  status     ENUM('active', 'disabled') NOT NULL DEFAULT 'active',
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_menus_parent (parent_id),
  KEY idx_menus_permission (permission),
  CONSTRAINT fk_menus_parent
    FOREIGN KEY (parent_id) REFERENCES menus (id)
    ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE = InnoDB COMMENT = '后台菜单表';

-- =========================================================
-- 6. 订单
-- =========================================================
CREATE TABLE orders (
  id         INT UNSIGNED NOT NULL AUTO_INCREMENT,
  order_no   VARCHAR(32) NOT NULL COMMENT '订单号，全局唯一',
  customer   VARCHAR(50) NOT NULL,
  phone      VARCHAR(20) NOT NULL,
  product    VARCHAR(100) NOT NULL COMMENT '产品快照名称',
  amount     DECIMAL(12, 2) NOT NULL DEFAULT 0.00,
  status     ENUM('paid', 'pending', 'refunding', 'closed') NOT NULL DEFAULT 'pending',
  pay_method ENUM('微信支付', '支付宝', '银行卡', '余额支付') NOT NULL,
  channel    VARCHAR(32) NOT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_orders_order_no (order_no),
  KEY idx_orders_status_created (status, created_at),
  KEY idx_orders_customer (customer),
  KEY idx_orders_phone (phone),
  KEY idx_orders_created (created_at)
) ENGINE = InnoDB COMMENT = '订单表';

-- =========================================================
-- 7. 站内通知
-- =========================================================
CREATE TABLE notifications (
  id          INT UNSIGNED NOT NULL AUTO_INCREMENT,
  user_id     INT UNSIGNED NOT NULL COMMENT '接收用户',
  title       VARCHAR(100) NOT NULL,
  description VARCHAR(255) NOT NULL DEFAULT '',
  type        ENUM('system', 'order', 'warning') NOT NULL DEFAULT 'system',
  is_read     TINYINT(1) NOT NULL DEFAULT 0,
  read_at     DATETIME NULL,
  created_at  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_notifications_user_read (user_id, is_read, created_at),
  CONSTRAINT fk_notifications_user
    FOREIGN KEY (user_id) REFERENCES users (id)
    ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE = InnoDB COMMENT = '站内通知表';

-- =========================================================
-- 8. 登录日志
-- =========================================================
CREATE TABLE login_logs (
  id         INT UNSIGNED NOT NULL AUTO_INCREMENT,
  user_id    INT UNSIGNED NULL COMMENT '登录成功时写入，失败时可为空',
  username   VARCHAR(50) NOT NULL,
  ip         VARCHAR(45) NOT NULL DEFAULT '',
  location   VARCHAR(100) NOT NULL DEFAULT '未知',
  browser    VARCHAR(64) NOT NULL DEFAULT '未知',
  os         VARCHAR(64) NOT NULL DEFAULT '未知',
  status     ENUM('success', 'failed') NOT NULL,
  message    VARCHAR(255) NOT NULL DEFAULT '',
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_login_logs_username (username),
  KEY idx_login_logs_status (status),
  KEY idx_login_logs_created (created_at),
  CONSTRAINT fk_login_logs_user
    FOREIGN KEY (user_id) REFERENCES users (id)
    ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE = InnoDB COMMENT = '登录日志表';

-- =========================================================
-- 9. 操作日志
-- =========================================================
CREATE TABLE operation_logs (
  id               INT UNSIGNED NOT NULL AUTO_INCREMENT,
  operator_user_id INT UNSIGNED NULL,
  operator         VARCHAR(50) NOT NULL,
  module           VARCHAR(50) NOT NULL,
  action           VARCHAR(50) NOT NULL,
  method           ENUM('GET', 'POST', 'PUT', 'DELETE') NOT NULL,
  path             VARCHAR(255) NOT NULL,
  ip               VARCHAR(45) NOT NULL DEFAULT '',
  duration         INT UNSIGNED NOT NULL DEFAULT 0 COMMENT '耗时，毫秒',
  status           ENUM('success', 'failed') NOT NULL DEFAULT 'success',
  message          VARCHAR(255) NOT NULL DEFAULT '',
  trace_id         VARCHAR(64) NULL COMMENT '前后端链路追踪 ID',
  error_stack      TEXT NULL COMMENT '失败操作的异常堆栈，供智能诊断使用',
  created_at       DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_operation_logs_operator (operator),
  KEY idx_operation_logs_module (module),
  KEY idx_operation_logs_status (status),
  KEY idx_operation_logs_trace (trace_id),
  KEY idx_operation_logs_created (created_at),
  CONSTRAINT fk_operation_logs_user
    FOREIGN KEY (operator_user_id) REFERENCES users (id)
    ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE = InnoDB COMMENT = '操作审计日志表';

CREATE TABLE error_logs (
  id            BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  trace_id      VARCHAR(64) NOT NULL DEFAULT '' COMMENT '请求链路 ID',
  user_id       INT UNSIGNED NULL,
  username      VARCHAR(50) NOT NULL DEFAULT '' COMMENT '登录账号，匿名请求可为空',
  method        VARCHAR(10) NOT NULL,
  path          VARCHAR(255) NOT NULL,
  status_code   INT NOT NULL COMMENT 'HTTP 状态码',
  business_code INT NULL COMMENT '兼容历史响应中的业务 code',
  message       VARCHAR(255) NOT NULL DEFAULT '',
  error_stack   TEXT NULL,
  request_body  TEXT NULL COMMENT '脱敏后的请求体，敏感字段会被抹除',
  ip            VARCHAR(45) NOT NULL DEFAULT '',
  created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_error_logs_trace (trace_id),
  KEY idx_error_logs_user (user_id, created_at),
  KEY idx_error_logs_path (path),
  KEY idx_error_logs_created (created_at),
  CONSTRAINT fk_error_logs_user
    FOREIGN KEY (user_id) REFERENCES users (id)
    ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE = InnoDB COMMENT = 'API 异常日志表，供智能助手只读诊断';
```

---

## 5. 初始化数据

以下密码哈希均为 bcrypt（10 轮）：

| 明文密码 | bcrypt 哈希 |
| --- | --- |
| admin123 | `$2b$10$fHWd2pu27gzQZqzhEE16Vu43.r79Z4zeVSarU749bJg0bkpT92hcO` |
| operator123 | `$2b$10$eNbwcK/OJuLx.xUVqggbrO6d.t/WbtdkVcZsJy.drORaEuqo4LU4W` |
| Chat@123456 | `$2b$10$5.HC1ky.WPfigCkbWhM7j.qB.rkJapS7PB5lP2bWp49.QaSMdGxwC` |

> `Chat@123456` 用于“新增用户初始密码”和“重置密码”接口。

### 5.1 角色与用户

> 初始化脚本只执行一次；重复执行可能产生重复通知/订单数据。

```sql
INSERT INTO roles (id, name, code, description, color, status) VALUES
  (1, '超级管理员', 'admin', '拥有平台全部功能与数据权限，可管理账号、角色与系统配置。', '#6366f1', 'active'),
  (2, '运营管理员', 'operator', '负责日常运营、订单跟进与业务数据处理。', '#0ea5e9', 'active'),
  (3, '客服主管', 'service', '查看用户资料与基础数据，协助日常业务协同。', '#14b8a6', 'active'),
  (4, '财务专员', 'finance', '查看订单流水、处理退款与导出财务对账单。', '#f59e0b', 'active'),
  (5, '只读访客', 'guest', '仅可浏览业务数据，不具备任何写操作权限。', '#94a3b8', 'disabled');

> 只预置 `admin / admin123` 和 `operator / operator123` 两个可登录账号。其他角色没有预置登录账号，可在用户管理页面新增用户后用初始密码 `Chat@123456` 登录。
>
> 前端登录后固定进入订单管理页，并校验 `business:order:list`。如果需要让 `service`、`guest` 角色登录后不进入 403，请额外给对应角色授予 `business:order:list`，或调整前端默认首页逻辑。

INSERT INTO users
  (id, name, username, password_hash, email, phone, department, role_id, status,
   avatar_color, bio, location, last_login_at, created_at)
VALUES
  (1, '林晓梦', 'admin',
   '$2b$10$fHWd2pu27gzQZqzhEE16Vu43.r79Z4zeVSarU749bJg0bkpT92hcO',
   'linxiaomeng@chatadmin.cn', '13812017391', '技术中心', 1, 'active',
   '#6366f1', '专注于客户体验与智能服务运营，让每一次沟通更有温度。', '上海 · 徐汇', NOW(), NOW()),
  (2, '苏晚晴', 'operator',
   '$2b$10$eNbwcK/OJuLx.xUVqggbrO6d.t/WbtdkVcZsJy.drORaEuqo4LU4W',
   'suwanqing@chatadmin.cn', '13812020013', '市场运营部', 2, 'active',
   '#0ea5e9', '负责订单运营与客户跟进。', '上海 · 徐汇', NOW(), NOW());
```

### 5.2 权限树

```sql
-- 先插入根节点，再插入子节点，避免自关联外键顺序问题
INSERT INTO permissions (id, parent_id, code, title, sort) VALUES
  (1,  NULL, 'system',     '系统管理', 1),
  (8,  NULL, 'business',   '业务管理', 2),
  (14, NULL, 'monitor',    '系统监控', 3),
  (17, NULL, 'profile:view', '个人中心', 4),
  (18, NULL, 'agent',      '智能助手', 5);

INSERT INTO permissions (id, parent_id, code, title, sort) VALUES
  (2,  1,  'system:user:list',       '用户管理', 1),
  (6,  1,  'system:role:list',       '角色管理', 2),
  (7,  1,  'system:menu:list',       '菜单管理', 3),
  (9,  8,  'business:order:list',    '订单管理', 1),
  (10, 8,  'business:order:add',     '新增订单', 2),
  (11, 8,  'business:order:edit',    '编辑订单', 3),
  (12, 8,  'business:order:delete',  '删除订单', 4),
  (13, 8,  'business:order:export',  '导出订单', 5),
  (15, 14, 'monitor:log:list',       '日志查看', 1),
  (16, 14, 'monitor:log:export',     '导出日志', 2),
  (19, 18, 'agent:use',              '智能助手', 1);

INSERT INTO permissions (id, parent_id, code, title, sort) VALUES
  (3, 2, 'system:user:add',    '新增用户', 1),
  (4, 2, 'system:user:edit',   '编辑用户', 2),
  (5, 2, 'system:user:delete', '删除用户', 3);
```

### 5.3 角色权限

```sql
-- 超级管理员：全部动作权限（权限接口仍返回全部权限 code，鉴权时可按 admin 通配）
INSERT INTO role_permissions (role_id, permission_id) VALUES
  (1, 2), (1, 3), (1, 4), (1, 5), (1, 6), (1, 7),
  (1, 9), (1, 10), (1, 11), (1, 12), (1, 13),
  (1, 15), (1, 16), (1, 17), (1, 19);

-- 运营管理员：订单全部权限 + 日志查看 + 智能助手 + 个人中心
INSERT INTO role_permissions (role_id, permission_id) VALUES
  (2, 9), (2, 10), (2, 11), (2, 12), (2, 13), (2, 15), (2, 17), (2, 19);

-- 客服主管：用户查询 + 个人中心
INSERT INTO role_permissions (role_id, permission_id) VALUES
  (3, 2), (3, 17);

-- 财务专员：订单查看、导出 + 个人中心
INSERT INTO role_permissions (role_id, permission_id) VALUES
  (4, 9), (4, 13), (4, 17);

-- 只读访客：个人中心
INSERT INTO role_permissions (role_id, permission_id) VALUES
  (5, 17);
```

### 5.4 菜单树

```sql
-- 先插入一级目录
INSERT INTO menus
  (id, parent_id, title, name, path, icon, type, permission, sort, status)
VALUES
  (1, NULL, '系统管理', 'System', '/system', 'setting', 'directory', '', 1, 'active'),
  (2, NULL, '业务管理', 'Business', '/business', 'shopping', 'directory', '', 2, 'active'),
  (3, NULL, '系统监控', 'Monitor', '/monitor', 'monitor', 'directory', '', 3, 'active'),
  (4, NULL, '智能助手', 'Agent', '/agent', 'robot', 'menu', 'agent:use', 4, 'active');

-- 再插入子菜单
INSERT INTO menus
  (id, parent_id, title, name, path, icon, type, permission, sort, status)
VALUES
  (11, 1, '用户管理', 'SystemUsers', '/system/users', 'team', 'menu', 'system:user:list', 1, 'active'),
  (12, 1, '角色管理', 'SystemRoles', '/system/roles', 'safety', 'menu', 'system:role:list', 2, 'active'),
  (13, 1, '菜单管理', 'SystemMenus', '/system/menus', 'menu', 'menu', 'system:menu:list', 3, 'active'),
  (21, 2, '订单管理', 'BusinessOrders', '/business/orders', 'file-text', 'menu', 'business:order:list', 1, 'active'),
  (31, 3, '登录日志', 'MonitorLoginLogs', '/monitor/login-logs', 'login', 'menu', 'monitor:log:list', 1, 'active'),
  (32, 3, '操作日志', 'MonitorOperationLogs', '/monitor/operation-logs', 'history', 'menu', 'monitor:log:list', 2, 'active');
```

### 5.5 通知（可选但建议）

```sql
INSERT INTO notifications (user_id, title, description, type, is_read, created_at)
SELECT u.id, '新的企业版订单', '张明远提交了企业版年度套餐订单，金额 ¥12,999.00', 'order', 0, DATE_SUB(NOW(), INTERVAL 5 MINUTE)
  FROM users u WHERE u.username IN ('admin', 'operator');

INSERT INTO notifications (user_id, title, description, type, is_read, created_at)
SELECT u.id, '待支付订单提醒', '有 12 个订单等待客户支付，请及时跟进。', 'order', 0, DATE_SUB(NOW(), INTERVAL 12 MINUTE)
  FROM users u WHERE u.username IN ('admin', 'operator');

INSERT INTO notifications (user_id, title, description, type, is_read, created_at)
SELECT u.id, '系统版本更新', 'ChatAdmin v3.8.0 已发布，管理体验与数据安全能力全面升级。', 'system', 0, DATE_SUB(NOW(), INTERVAL 1 HOUR)
  FROM users u WHERE u.username IN ('admin', 'operator');

INSERT INTO notifications (user_id, title, description, type, is_read, created_at)
SELECT u.id, '账号安全提醒', '检测到一次来自新设备的登录，如非本人操作请及时修改密码。', 'warning', 1, DATE_SUB(NOW(), INTERVAL 1 DAY)
  FROM users u WHERE u.username IN ('admin', 'operator');
```

### 5.6 演示订单（可选）

```sql
INSERT INTO orders
  (order_no, customer, phone, product, amount, status, pay_method, channel, created_at)
VALUES
  ('CA202611220001', '赵可欣', '18610293847', '企业版 · 年度套餐', 13099.00, 'refunding', '银行卡', '代理商', DATE_SUB(NOW(), INTERVAL 30 MINUTE)),
  ('CA202611220002', '杨欣然', '13955781230', '智能客服机器人包', 4599.00, 'pending', '支付宝', '销售直签', DATE_SUB(NOW(), INTERVAL 2 HOUR)),
  ('CA202611220003', '陈奕辰', '18810293847', '私有化部署服务', 27200.00, 'paid', '微信支付', '官网自助', DATE_SUB(NOW(), INTERVAL 4 HOUR)),
  ('CA202611220004', '刘雨桐', '13677520987', 'AI 质检增值服务', 3599.00, 'closed', '余额支付', '小程序', DATE_SUB(NOW(), INTERVAL 6 HOUR)),
  ('CA202611220005', '王皓然', '15822067419', '智能坐席扩容包', 1799.00, 'refunding', '银行卡', '代理商', DATE_SUB(NOW(), INTERVAL 8 HOUR)),
  ('CA202611220006', '李思嘉', '13788102645', '专业版 · 月度套餐', 999.00, 'pending', '支付宝', '销售直签', DATE_SUB(NOW(), INTERVAL 1 DAY));
```

---

## 6. 数据模型

后端返回字段必须使用前端对应的 camelCase 字段。数据库 snake_case 在序列化时转换。

### 6.1 通用类型

```ts
interface ApiResponse<T = unknown> {
  code: number
  message: string
  data: T
}

interface PageResult<T> {
  list: T[]
  total: number
  page: number
  pageSize: number
}
```

### 6.2 用户

```ts
type UserStatus = 'active' | 'disabled'

interface UserRecord {
  id: number
  name: string
  username: string
  email: string
  phone: string
  department: string
  role: string              // 角色名称，如「运营管理员」
  roleCode: string          // 角色标识，如「operator」
  status: UserStatus
  avatarColor: string       // 十六进制颜色
  createdAt: string         // YYYY-MM-DD HH:mm:ss
  lastLogin: string         // YYYY-MM-DD HH:mm:ss，从未登录返回 "-"
}

interface UserProfile extends Omit<UserRecord, 'role'> {
  role: string
  roles: string[]           // 当前无多角色，返回 [角色名]
  roleCodes: string[]       // 当前无多角色，返回 [角色code]
  permissions: string[]     // admin 返回 ["*:*:*"]，其他角色返回权限 code 数组
  bio?: string
  location?: string
}
```

`UserRecord` 示例：

```json
{
  "id": 2,
  "name": "苏晚晴",
  "username": "operator",
  "email": "suwanqing@chatadmin.cn",
  "phone": "13812020013",
  "department": "市场运营部",
  "role": "运营管理员",
  "roleCode": "operator",
  "status": "active",
  "avatarColor": "#0ea5e9",
  "createdAt": "2025-11-17 09:30:00",
  "lastLogin": "2026-11-22 09:10:00"
}
```

### 6.3 角色

```ts
interface RoleRecord {
  id: number
  name: string
  code: string
  description: string
  color: string
  status: UserStatus
  memberCount: number       // 动态 COUNT(users)
  permissions: string[]     // 权限叶子 code 数组
  createdAt: string
}
```

### 6.4 菜单与权限树

```ts
type MenuType = 'directory' | 'menu' | 'button'

interface MenuRecord {
  id: number
  parentId: number          // 根节点返回 0
  title: string
  name: string
  path: string
  icon: string
  type: MenuType
  permission: string
  sort: number
  status: UserStatus
  children?: MenuRecord[]   // 有子节点时返回，树形有序
}

interface PermissionNode {
  key: string
  title: string
  children?: PermissionNode[]
}
```

### 6.5 订单

```ts
type OrderStatus = 'paid' | 'pending' | 'refunding' | 'closed'
type PayMethod = '微信支付' | '支付宝' | '银行卡' | '余额支付'

interface OrderRecord {
  id: number
  orderNo: string
  customer: string
  phone: string
  product: string
  amount: number
  status: OrderStatus
  payMethod: PayMethod
  channel: string
  createdAt: string
}

interface OrderStats {
  total: number
  totalAmount: number
  paid: number
  pending: number
  refunding: number
  today: number
}
```

状态中文映射（前端本地映射，后端仍返回英文枚举）：

| status | 中文 | 前端颜色 |
| --- | --- | --- |
| paid | 已支付 | success |
| pending | 待支付 | warning |
| refunding | 退款中 | processing |
| closed | 已关闭 | default |

### 6.6 日志

```ts
interface LoginLogRecord {
  id: number
  username: string
  ip: string
  location: string
  browser: string
  os: string
  status: 'success' | 'failed'
  message: string
  createdAt: string
}

interface OperationLogRecord {
  id: number
  operator: string
  module: string
  action: string
  method: 'GET' | 'POST' | 'PUT' | 'DELETE'
  path: string
  ip: string
  duration: number          // 毫秒
  status: 'success' | 'failed'
  createdAt: string
}
```

### 6.7 通知

```ts
interface NotificationItem {
  id: number
  title: string
  description: string
  time: string              // 后端返回可直接展示的相对时间，如「5 分钟前」
  read: boolean
  type: 'system' | 'order' | 'warning'
}
```

> 前端不自行格式化通知时间，后端需根据 `created_at` 输出“刚刚 / N 分钟前 / N 小时前 / 昨天 HH:mm / YYYY-MM-DD”等字符串。

### 6.8 登录结果

```ts
interface LoginResult {
  token: string
  refreshToken: string      // 当前前端仅保存，不主动刷新；后端可返回长期 JWT
  expiresIn: number         // 秒，当前 Mock 为 7200
  user: UserProfile
}
```

---

## 7. 接口总览

| 模块 | 方法 | 路径 | 权限 |
| --- | --- | --- | --- |
| 认证 | POST | `/api/auth/login` | 公开 |
| 认证 | POST | `/api/auth/logout` | 登录 |
| 认证 | GET | `/api/auth/profile` | 登录 |
| 认证 | PUT | `/api/auth/profile` | 登录 |
| 认证 | PUT | `/api/auth/password` | 登录 |
| 通知 | GET | `/api/notifications` | 登录 |
| 通知 | PUT | `/api/notifications/read-all` | 登录 |
| 用户 | GET | `/api/system/users` | `system:user:list` |
| 用户 | GET | `/api/system/users/:id` | `system:user:list` |
| 用户 | POST | `/api/system/users` | `system:user:add` |
| 用户 | PUT | `/api/system/users/:id` | `system:user:edit` |
| 用户 | DELETE | `/api/system/users/:id` | `system:user:delete` |
| 用户 | POST | `/api/system/users/batch-delete` | `system:user:delete` |
| 用户 | POST | `/api/system/users/:id/reset-password` | `system:user:edit` |
| 角色 | GET | `/api/system/roles` | `system:role:list` |
| 角色 | POST | `/api/system/roles` | `system:role:list` |
| 角色 | PUT | `/api/system/roles/:id` | `system:role:list` |
| 角色 | DELETE | `/api/system/roles/:id` | `system:role:list` |
| 角色 | PUT | `/api/system/roles/:id/permissions` | `system:role:list` |
| 角色 | GET | `/api/system/permissions` | `system:role:list` |
| 菜单 | GET | `/api/system/menus` | `system:menu:list` |
| 菜单 | POST | `/api/system/menus` | `system:menu:list` |
| 菜单 | PUT | `/api/system/menus/:id` | `system:menu:list` |
| 菜单 | DELETE | `/api/system/menus/:id` | `system:menu:list` |
| 订单 | GET | `/api/business/orders` | `business:order:list` |
| 订单 | GET | `/api/business/orders/:id` | `business:order:list` |
| 订单 | GET | `/api/business/orders/stats` | `business:order:list` |
| 订单 | POST | `/api/business/orders` | `business:order:add` |
| 订单 | PUT | `/api/business/orders/:id` | `business:order:edit` |
| 订单 | DELETE | `/api/business/orders/:id` | `business:order:delete` |
| 日志 | GET | `/api/monitor/login-logs` | `monitor:log:list` |
| 日志 | GET | `/api/monitor/operation-logs` | `monitor:log:list` |
| 日志 | GET | `/api/monitor/error-logs` | `monitor:log:list` |

---

## 8. 接口详情

### 8.1 认证模块

#### 8.1.1 POST `/api/auth/login`

**说明**：账号密码登录，不需要 Token。

**请求体**

| 字段 | 类型 | 必填 | 规则 / 说明 |
| --- | --- | --- | --- |
| username | string | 是 | 登录账号 |
| password | string | 是 | 至少 6 位 |
| remember | boolean | 否 | 前端“记住登录状态”，当前 Mock 不改变 Token 时长；后端可据此签发 7 天 Token |

```json
{
  "username": "admin",
  "password": "admin123",
  "remember": true
}
```

**成功响应 `data`**

```json
{
  "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refreshToken": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "expiresIn": 7200,
  "user": {
    "id": 1,
    "name": "林晓梦",
    "username": "admin",
    "email": "linxiaomeng@chatadmin.cn",
    "phone": "13812017391",
    "department": "技术中心",
    "role": "超级管理员",
    "roleCode": "admin",
    "roles": ["超级管理员"],
    "roleCodes": ["admin"],
    "permissions": ["*:*:*"],
    "status": "active",
    "avatarColor": "#6366f1",
    "bio": "专注于客户体验与智能服务运营，让每一次沟通更有温度。",
    "location": "上海 · 徐汇",
    "createdAt": "2025-10-18 09:00:00",
    "lastLogin": "2026-11-22 15:30:00"
  }
}
```

**业务规则**

1. 按 `username` 查询用户并 JOIN 角色。
2. 用户不存在或 bcrypt 校验失败：HTTP 400，message 为“账号或密码错误，请检查后重试”。
3. `status=disabled`：HTTP 403，message 为“账号已停用，请联系管理员”。
4. 登录成功：更新 `users.last_login_at`，写入 `login_logs`（status=success）。
5. 登录失败：写入 `login_logs`（status=failed，user_id 可为空），不得回显密码。
6. 返回的 `permissions`：admin 固定为 `["*:*:*"]`；其他角色查询 role_permissions 的权限 code 数组。
7. Token 有效期默认 7200 秒，响应中的 `expiresIn` 必须与 JWT 实际有效期保持一致。

#### 8.1.2 POST `/api/auth/logout`

**说明**：退出登录。当前前端只清理本地 Token，不依赖服务端黑名单。

**请求体**：无。

**成功响应 `data`**：`null`

```json
{
  "code": 200,
  "message": "已安全退出",
  "data": null
}
```

> 如果后端使用 JWT 且无刷新令牌表，直接返回成功即可。若实现 Token 黑名单，可在此处加入 Redis。

#### 8.1.3 GET `/api/auth/profile`

**说明**：获取当前登录用户信息，前端刷新页面、路由守卫都会使用。

**请求参数**：无。

**成功响应 `data`**：`UserProfile`（字段见 6.2）。

前端依赖字段：`name`、`avatarColor`、`roles`、`permissions`、`roleCode`、`email`、`phone`、`department`、`bio`、`location`、`createdAt`、`lastLogin`。

#### 8.1.4 PUT `/api/auth/profile`

**说明**：修改当前登录用户的个人资料。

**请求体**

| 字段 | 类型 | 必填 | 规则 |
| --- | --- | --- | --- |
| name | string | 是 | 最长 50 |
| email | string | 是 | 合法邮箱，最长 120 |
| phone | string | 是 | 中国大陆 11 位手机号 `/^1[3-9]\d{9}$/` |
| department | string | 是 | 最长 64，前端个人中心中为只读展示 |
| bio | string | 否 | 最长 160 |
| location | string | 否 | 最长 64 |

```json
{
  "name": "林晓梦",
  "email": "linxiaomeng@chatadmin.cn",
  "phone": "13812017391",
  "department": "技术中心",
  "bio": "专注于客户体验与智能服务运营。",
  "location": "上海 · 徐汇"
}
```

**成功响应 `data`**：更新后的 `UserProfile`

**业务规则**

- 只能修改当前 Token 对应用户，禁止传入 `id` 修改他人。
- 手机号、邮箱是否允许重复由业务决定；当前前端只要求格式正确。
- 返回最新用户资料，前端会覆盖 Pinia 和 localStorage 中的用户信息。

#### 8.1.5 PUT `/api/auth/password`

**说明**：修改当前登录用户密码。

**请求体**

| 字段 | 类型 | 必填 | 规则 |
| --- | --- | --- | --- |
| oldPassword | string | 是 | 当前密码 |
| newPassword | string | 是 | 至少 6 位 |

```json
{
  "oldPassword": "admin123",
  "newPassword": "newAdmin123"
}
```

**成功响应 `data`**：`null`

**业务规则**

- 校验旧密码（bcrypt.compare），错误返回 HTTP 400 “原密码不正确”。
- 新密码长度少于 6 位返回 HTTP 400 “新密码至少需要 6 位”。
- 更新 `password_hash` 后，当前 Token 仍可使用；如需强制重新登录可由前端自行处理。

---

### 8.2 通知模块

#### 8.2.1 GET `/api/notifications`

**说明**：获取当前登录用户的站内通知列表，按 `created_at DESC` 排序。

**请求参数**：无。

**成功响应 `data`**：`NotificationItem[]`

```json
[
  {
    "id": 1,
    "title": "新的企业版订单",
    "description": "张明远提交了企业版年度套餐订单，金额 ¥12,999.00",
    "time": "5 分钟前",
    "read": false,
    "type": "order"
  }
]
```

**输出规则**

- 只返回当前用户的记录。
- `read` 对应 `is_read`，必须是 boolean。
- `time` 必须由后端根据 `created_at` 生成可直接展示的中文相对时间。
- `type` 只允许 `system`、`order`、`warning`。

#### 8.2.2 PUT `/api/notifications/read-all`

**说明**：将当前登录用户全部通知标记为已读。

**请求体**：无。

**成功响应 `data`**：`null`

**SQL 建议**

```sql
UPDATE notifications
   SET is_read = 1, read_at = NOW()
 WHERE user_id = ? AND is_read = 0;
```

---

### 8.3 用户管理模块

#### 8.3.1 GET `/api/system/users`

**权限**：`system:user:list`

**Query 参数**

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| page | number | 否 | 默认 1 |
| pageSize | number | 否 | 默认 10，最大 100 |
| keyword | string | 否 | 模糊匹配姓名、账号、邮箱、手机号、部门、角色名 |
| status | string | 否 | `active` / `disabled` |
| roleCode | string | 否 | 角色 code 精确筛选 |
| department | string | 否 | 部门名称精确筛选 |

**成功响应 `data`**

```json
{
  "list": [
    {
      "id": 2,
      "name": "苏晚晴",
      "username": "operator",
      "email": "suwanqing@chatadmin.cn",
      "phone": "13812020013",
      "department": "市场运营部",
      "role": "运营管理员",
      "roleCode": "operator",
      "status": "active",
      "avatarColor": "#0ea5e9",
      "createdAt": "2025-11-17 09:30:00",
      "lastLogin": "2026-11-22 09:10:00"
    }
  ],
  "total": 24,
  "page": 1,
  "pageSize": 10
}
```

**排序**：建议 `users.id DESC` 或 `users.created_at DESC`，与当前 Mock 的 ID 倒序一致。

**注意**：`role`、`roleCode` 必须 JOIN `roles` 返回；不要返回 `password_hash`。

#### 8.3.2 POST `/api/system/users`

**权限**：`system:user:add`

**请求体**

| 字段 | 类型 | 必填 | 规则 |
| --- | --- | --- | --- |
| name | string | 是 | 最长 50 |
| username | string | 是 | `/^[a-zA-Z][a-zA-Z0-9._]{2,19}$/`，唯一 |
| email | string | 是 | 合法邮箱 |
| phone | string | 是 | `/^1[3-9]\d{9}$/` |
| department | string | 是 | 部门名称 |
| roleCode | string | 是 | 已存在且启用的角色 code |
| status | string | 是 | `active` / `disabled` |

```json
{
  "name": "测试用户",
  "username": "testuser01",
  "email": "testuser01@chatadmin.cn",
  "phone": "13900001111",
  "department": "技术中心",
  "roleCode": "operator",
  "status": "active"
}
```

**成功响应 `data`**：新建后的 `UserRecord`

**业务规则**

- `username` 重复返回 HTTP 400 “该登录账号已存在，请更换”。
- 后端为新用户设置初始密码：`Chat@123456`（使用 bcrypt(10) 存储）。
- `avatarColor` 无需前端传入，后端从调色板中选取或使用默认 `#6366f1`。
- `lastLogin` 新建时为 `"-"`。
- 建议在事务中创建用户（后续如需增加通知/关联表）。

#### 8.3.3 PUT `/api/system/users/:id`

**权限**：`system:user:edit`

**Path 参数**

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| id | number | 用户 ID |

**请求体**：与新增用户一致（前端可能携带 `id`，后端忽略 body 中的 id，统一以 path 为准）。

**成功响应 `data`**：更新后的 `UserRecord`

**业务规则**

- 用户不存在：HTTP 404 或 HTTP 400 “用户不存在”。
- 用户名唯一性排除当前用户。
- `roleCode` 必须存在，更新后重新 JOIN 返回角色名。
- 不允许修改密码，不返回密码哈希。
- `id=1` 为系统超级管理员，建议禁止停用或至少禁止删除。

#### 8.3.4 DELETE `/api/system/users/:id`

**权限**：`system:user:delete`

**Path 参数**：`id`（number）

**成功响应 `data`**：`null`

**业务规则**

- `id=1` 返回 HTTP 400 “系统超级管理员不可删除”。
- 建议同时禁止删除当前登录账号。
- 用户删除后：
  - 其通知通过外键级联删除；
  - 登录日志、操作日志的 `user_id` 置 NULL，历史日志保留。
- 用户不存在返回 HTTP 404 或 HTTP 400。

#### 8.3.5 POST `/api/system/users/batch-delete`

**权限**：`system:user:delete`

**请求体**

```json
{
  "ids": [3, 4, 5]
}
```

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| ids | number[] | 是 | 至少一个用户 ID |

**成功响应 `data`**

```json
{
  "count": 3
}
```

**业务规则**

- `ids` 为空返回 HTTP 400 “请选择需要删除的用户”。
- 包含 `id=1` 返回 HTTP 400 “系统超级管理员不可删除”。
- 建议在同一事务内删除。
- 返回实际删除数量。

#### 8.3.6 POST `/api/system/users/:id/reset-password`

**权限**：`system:user:edit`

**Path 参数**：`id`（number）

**请求体**：无。

**成功响应 `data`**：`null`

**业务规则**

- 将目标用户密码重置为 `Chat@123456`，使用 bcrypt(10) 存储。
- 用户不存在返回 404。
- 前端提示固定为“密码已重置为 Chat@123456”，建议后端 message 与之一致。

---

### 8.4 角色管理模块

#### 8.4.1 GET `/api/system/roles`

**权限**：`system:role:list`

**请求参数**：无分页，返回全部角色。

**成功响应 `data`**：`RoleRecord[]`

```json
[
  {
    "id": 1,
    "name": "超级管理员",
    "code": "admin",
    "description": "拥有平台全部功能与数据权限，可管理账号、角色与系统配置。",
    "color": "#6366f1",
    "status": "active",
    "memberCount": 2,
    "permissions": [
      "system:user:list",
      "system:user:add",
      "business:order:list"
    ],
    "createdAt": "2025-10-18 09:30:00"
  }
]
```

**查询逻辑**

- `memberCount` 使用 `COUNT(users.id)` 按 `role_id` 统计。
- `permissions` 通过 role_permissions + permissions 查询权限 code。
- admin 角色也返回所有动作权限 code；接口鉴权仍可直接按 admin 通配处理。
- 排序建议 `roles.id ASC`。

#### 8.4.2 POST `/api/system/roles`

**权限**：`system:role:list`

**请求体**

| 字段 | 类型 | 必填 | 规则 |
| --- | --- | --- | --- |
| name | string | 是 | 最长 50 |
| code | string | 是 | `/^[a-z][a-z0-9_]{2,19}$/`，唯一 |
| description | string | 是 | 最长 255 |
| color | string | 否 | `#RRGGBB`，默认 `#6366f1` |
| status | string | 否 | `active` / `disabled`，默认 active |
| permissions | string[] | 否 | 权限 code 数组，默认 `["profile:view"]` |

```json
{
  "name": "运营主管",
  "code": "operations_lead",
  "description": "负责订单运营与数据维护。",
  "color": "#0ea5e9",
  "status": "active",
  "permissions": ["profile:view"]
}
```

**成功响应 `data`**：新建后的 `RoleRecord`（`memberCount=0`）

**业务规则**

- `code` 重复返回 HTTP 400 “角色标识已存在”。
- `permissions` 只接受 `permissions` 表中存在的动作权限 code；分组 code 不可分配。
- 写入角色和 role_permissions 应使用同一事务。

#### 8.4.3 PUT `/api/system/roles/:id`

**权限**：`system:role:list`

**Path 参数**：`id`（number）

**请求体**

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| name | string | 是 | 角色名称 |
| code | string | 否 | 前端会回传；**建议后端不允许修改 code** |
| description | string | 是 | 角色说明 |
| color | string | 否 | 标识色 |
| status | string | 否 | active / disabled |

**成功响应 `data`**：更新后的 `RoleRecord`

**业务规则**

- 角色不存在返回 404。
- `code=admin` 的角色标识不建议修改。
- 修改基本信息不影响 role_permissions；分配权限走独立接口。
- 如果允许修改 code，必须重新校验唯一性，并同步所有依赖 code 的地方（不建议）。

#### 8.4.4 DELETE `/api/system/roles/:id`

**权限**：`system:role:list`

**Path 参数**：`id`（number）

**成功响应 `data`**：`null`

**业务规则**

- `code=admin` 返回 HTTP 400 “超级管理员角色不可删除”。
- 角色下存在用户时返回 HTTP 400 “该角色下仍有成员，暂不可删除”。
- 删除角色时 role_permissions 级联删除。

#### 8.4.5 PUT `/api/system/roles/:id/permissions`

**权限**：`system:role:list`

**Path 参数**：`id`（number）

**请求体**

```json
{
  "permissions": [
    "profile:view",
    "business:order:list",
    "business:order:export"
  ]
}
```

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| permissions | string[] | 是 | 权限动作 code 数组，可为空数组 |

**成功响应 `data`**：`null`

**业务规则**

- 事务内先删除角色原 role_permissions，再插入新权限。
- 校验所有 code 存在且是动作权限；分组 code 不写入。
- `admin` 角色权限不建议允许修改，可直接返回 HTTP 400。
- 前端在权限树中提交的是叶子权限 code，子节点勾选后由后端自行过滤分组合法性。

#### 8.4.6 GET `/api/system/permissions`

**权限**：`system:role:list`

**说明**：返回权限树，供角色页面勾选。

**成功响应 `data`**：`PermissionNode[]`

```json
[
  {
    "key": "system",
    "title": "系统管理",
    "children": [
      {
        "key": "system:user:list",
        "title": "用户管理",
        "children": [
          { "key": "system:user:add", "title": "新增用户" },
          { "key": "system:user:edit", "title": "编辑用户" },
          { "key": "system:user:delete", "title": "删除用户" }
        ]
      },
      { "key": "system:role:list", "title": "角色管理" },
      { "key": "system:menu:list", "title": "菜单管理" }
    ]
  },
  {
    "key": "business",
    "title": "业务管理",
    "children": [
      { "key": "business:order:list", "title": "订单管理" },
      { "key": "business:order:add", "title": "新增订单" },
      { "key": "business:order:edit", "title": "编辑订单" },
      { "key": "business:order:delete", "title": "删除订单" },
      { "key": "business:order:export", "title": "导出订单" }
    ]
  },
  {
    "key": "monitor",
    "title": "系统监控",
    "children": [
      { "key": "monitor:log:list", "title": "日志查看" },
      { "key": "monitor:log:export", "title": "导出日志" }
    ]
  },
  { "key": "profile:view", "title": "个人中心" }
]
```

**实现建议**

1. 一次查询 `permissions` 全表，按 `parent_id` 组装树；
2. 使用 `sort ASC, id ASC` 排序；
3. 没有子节点的节点不返回 `children`；
4. 根节点 `parent_id IS NULL`。

---

### 8.5 菜单管理模块

#### 8.5.1 GET `/api/system/menus`

**权限**：`system:menu:list`

**说明**：返回完整菜单树。它用于菜单管理页面，不用于前端动态路由（前端路由在代码中固定配置）。

**成功响应 `data`**：`MenuRecord[]`

```json
[
  {
    "id": 1,
    "parentId": 0,
    "title": "系统管理",
    "name": "System",
    "path": "/system",
    "icon": "setting",
    "type": "directory",
    "permission": "",
    "sort": 1,
    "status": "active",
    "children": [
      {
        "id": 11,
        "parentId": 1,
        "title": "用户管理",
        "name": "SystemUsers",
        "path": "/system/users",
        "icon": "team",
        "type": "menu",
        "permission": "system:user:list",
        "sort": 1,
        "status": "active"
      }
    ]
  }
]
```

**字段转换**

- 数据库 `parent_id IS NULL` → JSON `parentId: 0`
- 有子节点时返回 `children`，叶子节点不返回空 children
- 按 `sort ASC` 排序

#### 8.5.2 POST `/api/system/menus`

**权限**：`system:menu:list`

**请求体**

| 字段 | 类型 | 必填 | 规则 |
| --- | --- | --- | --- |
| parentId | number | 是 | 0 表示根菜单；否则必须是已存在目录节点 |
| title | string | 是 | 菜单显示名 |
| name | string | 是 | 路由名称，唯一性建议校验 |
| path | string | 条件必填 | 页面/目录必填；按钮类型可为空 |
| icon | string | 否 | 默认 `menu` |
| type | string | 是 | `directory` / `menu` / `button` |
| permission | string | 否 | 菜单对应权限 code，可为空 |
| sort | number | 否 | 默认 1 |
| status | string | 否 | `active` / `disabled` |

```json
{
  "parentId": 1,
  "title": "数据字典",
  "name": "SystemDictionaries",
  "path": "/system/dictionaries",
  "icon": "menu",
  "type": "menu",
  "permission": "",
  "sort": 4,
  "status": "active"
}
```

**成功响应 `data`**：新建后的 `MenuRecord`（根节点 `parentId: 0`）

**业务规则**

- `parentId` 不存在或父节点类型为 `menu/button` 时返回 400。
- `title`、`name` 不能为空；`type != button` 时 `path` 不能为空。
- 建议菜单 `name`、`path` 唯一。
- 数据库 `parent_id` 写入 NULL 当 `parentId=0`。

#### 8.5.3 PUT `/api/system/menus/:id`

**权限**：`system:menu:list`

**Path 参数**：`id`（number）

**请求体**：同新增菜单，允许部分字段更新。

**成功响应 `data`**：更新后的 `MenuRecord`

**业务规则**

- 菜单不存在返回 404。
- 前端编辑时不会修改父级，父级不可改成自身或后代节点（防止循环）。
- 更新后返回完整菜单节点。

#### 8.5.4 DELETE `/api/system/menus/:id`

**权限**：`system:menu:list`

**Path 参数**：`id`（number）

**成功响应 `data`**：`null`

**业务规则**

- 菜单存在子节点时返回 HTTP 400 “请先删除下级菜单”。
- 菜单不存在返回 404。

---

### 8.6 订单管理模块

#### 8.6.1 GET `/api/business/orders`

**权限**：`business:order:list`

**Query 参数**

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| page | number | 否 | 默认 1 |
| pageSize | number | 否 | 默认 10 |
| keyword | string | 否 | 模糊匹配订单号、客户、手机号、产品、渠道 |
| status | string | 否 | paid / pending / refunding / closed |

**成功响应 `data`**

```json
{
  "list": [
    {
      "id": 1001,
      "orderNo": "CA2026112201001",
      "customer": "赵可欣",
      "phone": "18610293847",
      "product": "企业版 · 年度套餐",
      "amount": 13099,
      "status": "paid",
      "payMethod": "银行卡",
      "channel": "代理商",
      "createdAt": "2026-11-22 15:18:00"
    }
  ],
  "total": 48,
  "page": 1,
  "pageSize": 10
}
```

**排序**：`created_at DESC, id DESC`。

**金额**：数据库 DECIMAL 查询后转换为 number 返回，前端直接使用 `formatAmount` 格式化。

#### 8.6.2 GET `/api/business/orders/stats`

**权限**：`business:order:list`

**说明**：订单页顶部统计卡片。

**成功响应 `data`**

```json
{
  "total": 48,
  "totalAmount": 410860,
  "paid": 12,
  "pending": 12,
  "refunding": 12,
  "today": 7
}
```

**统计口径（必须与前端展示一致）**

| 字段 | 计算方式 |
| --- | --- |
| total | `COUNT(*)` |
| totalAmount | `SUM(amount)` 全部订单金额（当前 Mock 行为） |
| paid | `COUNT(*) WHERE status='paid'` |
| pending | `COUNT(*) WHERE status='pending'` |
| refunding | `COUNT(*) WHERE status='refunding'` |
| today | `COUNT(*) WHERE DATE(created_at)=CURDATE()`，按服务端本地日期 |

> 前端“已关闭”标签页数量由 `total - paid - pending - refunding` 本地计算，不需要返回。

#### 8.6.3 POST `/api/business/orders`

**权限**：`business:order:add`

**请求体**

| 字段 | 类型 | 必填 | 规则 |
| --- | --- | --- | --- |
| customer | string | 是 | 客户姓名，最长 50 |
| phone | string | 是 | `/^1[3-9]\d{9}$/` |
| product | string | 是 | 产品名称，最长 100 |
| amount | number | 是 | 大于 0，最多两位小数 |
| status | string | 是 | paid / pending / refunding / closed |
| payMethod | string | 是 | 微信支付 / 支付宝 / 银行卡 / 余额支付 |
| channel | string | 是 | 官网自助 / 销售直签 / 代理商 / 小程序 |

```json
{
  "customer": "李女士",
  "phone": "13800138000",
  "product": "企业版 · 年度套餐",
  "amount": 3288,
  "status": "pending",
  "payMethod": "微信支付",
  "channel": "官网自助"
}
```

**成功响应 `data`**：新建订单 `OrderRecord`

**业务规则**

- 服务端生成全局唯一 `orderNo`，建议格式：`CA + YYYYMMDD + 4 位以上序号`，例如 `CA2026112201049`。
- 服务端生成 `createdAt`。
- 不允许前端传入 id / orderNo 覆盖。
- 金额入库保留两位小数。
- 产品、渠道当前来自前端固定选项，后端可按非空字符串处理；可选值：

```text
产品：
企业版 · 年度套餐
专业版 · 月度套餐
智能坐席扩容包
AI 质检增值服务
私有化部署服务
智能客服机器人包

渠道：
官网自助
销售直签
代理商
小程序
```

- 可选：创建订单后写入一条通知给管理员。

#### 8.6.4 PUT `/api/business/orders/:id`

**权限**：`business:order:edit`

**Path 参数**：`id`（number）

**请求体**：与创建订单相同。

**成功响应 `data`**：更新后的 `OrderRecord`

**业务规则**

- 订单不存在返回 404。
- 保留原 `id`、`orderNo`、`createdAt`，只更新客户、手机号、产品、金额、状态、支付方式、渠道。
- 金额、手机号、状态、支付方式需要重新校验。

#### 8.6.5 DELETE `/api/business/orders/:id`

**权限**：`business:order:delete`

**Path 参数**：`id`（number）

**成功响应 `data`**：`null`

**业务规则**

- 订单不存在返回 404。
- 删除后订单列表、统计接口自动反映新数据。

---

### 8.7 日志模块

#### 8.7.1 GET `/api/monitor/login-logs`

**权限**：`monitor:log:list`

**Query 参数**

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| page | number | 否 | 默认 1 |
| pageSize | number | 否 | 默认 10 |
| keyword | string | 否 | 模糊匹配用户名、IP、地点、浏览器、操作系统 |
| status | string | 否 | success / failed |

**成功响应 `data`**

```json
{
  "list": [
    {
      "id": 3001,
      "username": "admin",
      "ip": "10.24.7.19",
      "location": "上海 · 浦东",
      "browser": "Chrome 131",
      "os": "macOS 15",
      "status": "success",
      "message": "登录成功",
      "createdAt": "2026-11-22 15:20:00"
    }
  ],
  "total": 32,
  "page": 1,
  "pageSize": 10
}
```

**排序**：`created_at DESC`。

**写入规则**：登录接口自动写入，成功后 `user_id` 有值，失败时可为 NULL；`message` 写失败原因。

#### 8.7.2 GET `/api/monitor/operation-logs`

**权限**：`monitor:log:list`

**Query 参数**

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| page | number | 否 | 默认 1 |
| pageSize | number | 否 | 默认 10 |
| keyword | string | 否 | 模糊匹配操作人、模块、操作类型、路径、IP |
| status | string | 否 | success / failed |

**成功响应 `data`**

```json
{
  "list": [
    {
      "id": 4001,
      "operator": "林晓梦",
      "module": "订单管理",
      "action": "新增订单",
      "method": "POST",
      "path": "/api/business/orders",
      "ip": "10.24.11.23",
      "duration": 86,
      "status": "success",
      "createdAt": "2026-11-22 15:18:00"
    }
  ],
  "total": 36,
  "page": 1,
  "pageSize": 10
}
```

**排序**：`created_at DESC`。

**写入规则**：建议后端通过中间件自动记录所有非 GET 请求，包括失败请求。推荐模块/动作映射：

| 接口 | module | action |
| --- | --- | --- |
| POST/PUT/DELETE 用户 | 用户管理 | 新增用户 / 编辑用户 / 删除用户 / 批量删除 |
| POST 重置密码 | 用户管理 | 重置密码 |
| POST/PUT/DELETE 角色 | 角色管理 | 新增角色 / 编辑角色 / 删除角色 |
| PUT 角色权限 | 角色管理 | 分配权限 |
| POST/PUT/DELETE 菜单 | 菜单管理 | 新增菜单 / 编辑菜单 / 删除菜单 |
| POST/PUT/DELETE 订单 | 订单管理 | 新增订单 / 编辑订单 / 删除订单 |

> 当前前端没有“新增操作日志”的接口，日志由后端自动写入。

#### 8.7.3 GET `/api/monitor/error-logs`

**权限**：`monitor:log:list`

用于智能助手只读诊断 API 异常，不提供新增/删除接口。

**Query 参数**

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| page | number | 否 | 默认 1 |
| pageSize | number | 否 | 默认 10 |
| keyword | string | 否 | 模糊匹配 trace_id、路径、消息、账号 |
| traceId | string | 否 | 精确匹配请求链路 ID |
| userId | number | 否 | 操作人 ID |
| statusCode | number | 否 | HTTP 状态码，如 400 / 500 |

**成功响应 `data`**

```json
{
  "list": [
    {
      "id": 1,
      "traceId": "22d82d41-80c2-4c17-a8da-c42b77343e5a",
      "userId": 1,
      "username": "admin",
      "method": "POST",
      "path": "/api/business/orders",
      "statusCode": 400,
      "businessCode": 400,
      "message": "Invalid input: expected string, received undefined",
      "errorStack": "HttpError: ...",
      "requestBody": "{\"customer\":\"测试\"}",
      "ip": "127.0.0.1",
      "createdAt": "2026-11-27 14:20:18"
    }
  ],
  "total": 1,
  "page": 1,
  "pageSize": 10
}
```

**写入规则**：`errorHandler` 统一写入；`password/token/secret/authorization/cookie` 等敏感字段在请求体中被替换为 `[REDACTED]`。写入失败只打印日志，不影响原始响应。

---

## 9. Node 后端关键实现参考

### 9.1 数据库连接池与登录核心逻辑

`src/db.js`：

```js
import mysql from 'mysql2/promise'

export const pool = mysql.createPool({
  host: process.env.DB_HOST,
  port: Number(process.env.DB_PORT || 3306),
  user: process.env.DB_USER,
  password: process.env.DB_PASSWORD,
  database: process.env.DB_NAME,
  waitForConnections: true,
  connectionLimit: 10,
  queueLimit: 0,
  charset: 'utf8mb4',
  timezone: '+08:00',
  dateStrings: true,       // DATETIME 直接返回字符串
  decimalNumbers: true,    // DECIMAL 返回 number
  multipleStatements: false,
})
```

登录核心逻辑示例：

```js
import bcrypt from 'bcryptjs'
import jwt from 'jsonwebtoken'
import { pool } from '../db.js'

export async function login(req, res) {
  const { username, password } = req.body

  if (!username || !password) {
    return res.status(400).json({ code: 400, message: '请输入账号和密码', data: null })
  }

  const [rows] = await pool.query(
    `SELECT u.*, r.code AS roleCode, r.name AS roleName
       FROM users u
       JOIN roles r ON r.id = u.role_id
      WHERE u.username = ?
      LIMIT 1`,
    [username.trim()],
  )

  const user = rows[0]
  if (!user || !(await bcrypt.compare(password, user.password_hash))) {
    // 此处应同时写入 login_logs（status=failed）
    return res.status(400).json({
      code: 400,
      message: '账号或密码错误，请检查后重试',
      data: null,
    })
  }

  if (user.status !== 'active') {
    return res.status(403).json({ code: 403, message: '账号已停用，请联系管理员', data: null })
  }

  const permissions = await getRolePermissions(user.role_id, user.roleCode)
  await pool.query('UPDATE users SET last_login_at = NOW() WHERE id = ?', [user.id])
  // 此处应写入 login_logs（status=success）
  user.last_login_at = new Date()

  const profile = toUserProfile(user, permissions)
  const tokenPayload = { sub: user.id, username: user.username, roleCode: user.roleCode }
  const token = jwt.sign(tokenPayload, process.env.JWT_SECRET, { expiresIn: '2h' })
  const refreshToken = jwt.sign(tokenPayload, process.env.JWT_SECRET, { expiresIn: '7d' })

  res.json({
    code: 200,
    message: '登录成功',
    data: { token, refreshToken, expiresIn: 7200, user: profile },
  })
}
```

> 完整实现登录时请把登录成功/失败日志写入 `login_logs`。`getRolePermissions` 和 `toUserProfile` 示例见后续章节。

### 9.2 Express 挂载示例

```js
import express from 'express'
import cors from 'cors'
import authRoutes from './routes/auth.js'
import notificationRoutes from './routes/notifications.js'
import userRoutes from './routes/users.js'
import roleRoutes from './routes/roles.js'
import menuRoutes from './routes/menus.js'
import orderRoutes from './routes/orders.js'
import logRoutes from './routes/logs.js'
import { errorHandler } from './middleware/errorHandler.js'

const app = express()

app.use(cors({
  origin: process.env.CORS_ORIGIN?.split(',') || true,
  credentials: false,
  allowedHeaders: ['Content-Type', 'Authorization', 'X-Request-Id'],
}))
app.use(express.json({ limit: '1mb' }))

app.use('/api/auth', authRoutes)
app.use('/api/notifications', notificationRoutes)
app.use('/api/system/users', userRoutes)
app.use('/api/system/roles', roleRoutes)
app.use('/api/system/menus', menuRoutes)
app.use('/api/business/orders', orderRoutes)
app.use('/api/monitor', logRoutes)

app.use(errorHandler)

app.listen(process.env.PORT || 3000, () => {
  console.log(`ChatAdmin API listening on ${process.env.PORT || 3000}`)
})
```

### 9.3 JWT 鉴权中间件

```js
import jwt from 'jsonwebtoken'
import { pool } from '../db.js'

export async function auth(req, res, next) {
  const header = req.headers.authorization || ''
  const token = header.startsWith('Bearer ') ? header.slice(7) : ''

  if (!token) {
    return res.status(401).json({ code: 401, message: '请先登录', data: null })
  }

  try {
    const payload = jwt.verify(token, process.env.JWT_SECRET)
    const [rows] = await pool.query(
      `SELECT u.id, u.name, u.username, u.status,
              u.role_id AS roleId, r.code AS roleCode, r.name AS roleName
         FROM users u
         JOIN roles r ON r.id = u.role_id
        WHERE u.id = ?
        LIMIT 1`,
      [payload.sub],
    )

    if (!rows.length || rows[0].status !== 'active') {
      return res.status(401).json({ code: 401, message: '登录状态已失效', data: null })
    }

    req.user = rows[0]
    next()
  } catch {
    return res.status(401).json({ code: 401, message: '登录状态已过期，请重新登录', data: null })
  }
}
```

> 前端识别 HTTP 401 后会清理本地 Token 并跳转登录页；权限不足建议返回 HTTP 403。

### 9.4 用户资料序列化

```js
function toUserProfile(row, permissions) {
  return {
    id: row.id,
    name: row.name,
    username: row.username,
    email: row.email,
    phone: row.phone,
    department: row.department,
    role: row.roleName,
    roleCode: row.roleCode,
    roles: [row.roleName],
    roleCodes: [row.roleCode],
    permissions,
    status: row.status,
    avatarColor: row.avatar_color,
    bio: row.bio || '',
    location: row.location || '',
    createdAt: formatDate(row.created_at),
    lastLogin: row.last_login_at ? formatDate(row.last_login_at) : '-',
  }
}
```

`permissions` 查询：

```js
async function getRolePermissions(roleId, roleCode) {
  if (roleCode === 'admin') return ['*:*:*']
  const [rows] = await pool.query(
    `SELECT p.code
       FROM permissions p
       JOIN role_permissions rp ON rp.permission_id = p.id
      WHERE rp.role_id = ?
      ORDER BY p.sort ASC, p.id ASC`,
    [roleId],
  )
  return rows.map((row) => row.code)
}
```

### 9.5 角色列表查询

```sql
SELECT
  r.id,
  r.name,
  r.code,
  r.description,
  r.color,
  r.status,
  r.created_at,
  COUNT(u.id) AS member_count
FROM roles r
LEFT JOIN users u ON u.role_id = r.id
GROUP BY r.id
ORDER BY r.id ASC;
```

角色权限：

```sql
SELECT rp.role_id, p.code
FROM role_permissions rp
JOIN permissions p ON p.id = rp.permission_id
ORDER BY p.sort ASC, p.id ASC;
```

### 9.6 操作日志中间件

```js
export function operationLog(module, action) {
  return (req, res, next) => {
    const start = Date.now()

    res.on('finish', async () => {
      if (!req.user) return
      const success = res.statusCode >= 200 && res.statusCode < 400
      try {
        await pool.query(
          `INSERT INTO operation_logs
             (operator_user_id, operator, module, action, method, path, ip, duration, status, message)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`,
          [
            req.user.id,
            req.user.name,
            module,
            action,
            req.method,
            req.originalUrl.split('?')[0],
            req.ip,
            Date.now() - start,
            success ? 'success' : 'failed',
            success ? '' : '操作失败',
          ],
        )
      } catch (error) {
        console.error('write operation log failed:', error)
      }
    })

    next()
  }
}
```

使用示例：

```js
router.post(
  '/',
  auth,
  requirePermission('business:order:add'),
  operationLog('订单管理', '新增订单'),
  createOrder,
)
```

### 9.7 分页查询模板

```js
const page = Math.max(1, Number(req.query.page) || 1)
const pageSize = Math.min(100, Math.max(1, Number(req.query.pageSize) || 10))
const offset = (page - 1) * pageSize

const [listRows] = await pool.query(
  `${baseSql} LIMIT ? OFFSET ?`,
  [...params, pageSize, offset],
)
const [[{ total }]] = await pool.query(`SELECT COUNT(*) AS total FROM (${countSql}) t`, params)

res.json({
  code: 200,
  message: 'success',
  data: { list: listRows, total, page, pageSize },
})
```

---

## 10. 前后端联调配置

### 10.0 初始化数据库并启动后端

当前实现已附带 Docker Compose、建表脚本、种子数据和初始化脚本，推荐在项目根目录执行：

```bash
# 启动 MySQL 8.4
npm run db:up

# 安装后端依赖
npm --prefix server install

# 首次初始化数据库
npm run server:db:init

# 启动 Express
npm run server:dev
```

如需重置数据：

```bash
npm run server:db:reset
```

当前后端实现位于 `server/`，健康检查地址为 `GET /api/health`。

默认账号：

```text
admin / admin123          超级管理员
operator / operator123    运营管理员
```

### 10.1 关闭前端 Mock

修改 `.env.development`（生产环境同步修改 `.env.production`）：

```dotenv
VITE_USE_MOCK=false
VITE_API_BASE_URL=/api
```

### 10.2 Vite 开发代理

如果 Node 服务运行在 3000 端口，在 `vite.config.ts` 增加：

```ts
server: {
  port: 5173,
  host: '0.0.0.0',
  proxy: {
    '/api/agent': {
      target: 'http://127.0.0.1:8000',
      changeOrigin: true,
    },
    '/api': {
      target: 'http://127.0.0.1:3000',
      changeOrigin: true,
    },
  },
}
```

也可以直接把 `VITE_API_BASE_URL` 设置为完整地址，但此时必须在 Node 服务中开启 CORS。

### 10.3 联调验收清单

- [ ] `admin / admin123` 可登录，返回 `permissions: ["*:*:*"]`
- [ ] `operator / operator123` 可登录，仅可访问智能助手、订单和日志菜单
- [ ] 登录成功后更新 `last_login_at` 并写入登录日志
- [ ] Token 过期/无效返回 HTTP 401，前端自动跳转登录页
- [ ] 用户列表分页、关键词、状态、角色、部门筛选正确
- [ ] 用户新增、编辑、删除、批量删除、重置密码正确
- [ ] 角色列表 `memberCount` 正确
- [ ] 角色权限保存后，重新登录/请求 profile 能拿到新权限
- [ ] 菜单树和权限树层级、排序正确
- [ ] 订单新增、编辑、删除、筛选、分页正确
- [ ] 订单统计与列表数据一致
- [ ] 登录日志、操作日志、错误日志可分页查询
- [ ] 错误日志的 trace_id 与响应头 X-Request-Id 一致
- [ ] `GET /api/system/users/:id`、`GET /api/business/orders/:id` 可被智能助手调用
- [ ] 通知列表时间可读，全部已读后 `read=true`
- [ ] 所有接口返回统一 JSON 信封
- [ ] 所有 SQL 使用参数化查询，不返回密码哈希
- [ ] 管理端 `401 / 403 / 404 / 500` 都有统一错误 message

---

## 11. 当前前端不存在的接口

以下功能不要额外实现，当前前端不会调用：

- 订单导出接口（前端 CSV 导出）
- 日志导出接口（前端 CSV 导出）
- 用户导出接口（前端 CSV 导出）
- 会话管理接口
- 工作台 / 数据分析接口
- 部门管理接口
- Token 刷新接口（前端未调用 refresh）
- 文件上传接口
- WebSocket 接口

如果后续增加“服务端导出”或“实时通知”，需要先扩展前端 API 层和权限定义，再同步更新本文档。

---

## 12. 智能助手 Agent 服务（FastAPI 扩展）

智能助手是独立部署的 FastAPI 服务，目录为 `agent-service/`，默认端口 `8000`，业务真相仍由 Express 提供。详细启动与工具说明见 [agent-service/README.md](agent-service/README.md)。

### 12.1 调用关系

```text
浏览器 /api/agent/* -> FastAPI 8000
  ├── 用 Bearer JWT 调 Express GET /api/auth/profile 校验身份
  ├── 只读工具 -> Express 业务/日志接口
  ├── 写操作 -> 先写 agent_pending_actions
  └── 用户确认 -> FastAPI 调 Express 写接口
```

FastAPI 不直接写 `orders/roles/role_permissions` 等业务表，避免绕过 Express 校验和权限。

### 12.2 鉴权与权限

- 必须携带登录后的 JWT；FastAPI 调用 `/api/auth/profile` 校验并读取 `permissions`。
- 账号必须拥有 `agent:use`，否则返回 403。
- 工具按权限过滤：日志 `monitor:log:list`、订单查询 `business:order:list`、用户 `system:user:list`、角色/权限 `system:role:list`、创建订单 `business:order:add`、代码检索 `agent:use`。
- 写操作确认时，Express 仍按原接口权限再次校验。

### 12.3 Agent 数据表

由 `agent-service/sql/schema.sql` 在 FastAPI 启动时创建：

| 表 | 用途 |
| --- | --- |
| agent_conversations | 会话，按 user_id 隔离 |
| agent_messages | 用户/助手消息，metadata 保存 traceId/mode |
| agent_tool_calls | 工具调用参数、结果、耗时、状态 |
| agent_pending_actions | 创建订单/角色/权限的待确认动作 |

清空 Agent 测试数据：`npm run agent:db:clear`（不删业务表）。

### 12.4 HTTP / SSE 接口

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/agent/health` | 健康检查，返回 mode |
| GET | `/api/agent/meta` | 用户、模式、工具、仓库 |
| GET | `/api/agent/conversations` | 最近会话 |
| POST | `/api/agent/conversations` | 新建会话 |
| GET | `/api/agent/conversations/:id` | 会话详情 |
| DELETE | `/api/agent/conversations/:id` | 删除会话 |
| POST | `/api/agent/chat` | SSE 对话，body `{conversationId?, message}` |
| POST | `/api/agent/actions/:id/confirm` | 确认并执行待确认动作 |
| POST | `/api/agent/actions/:id/cancel` | 取消待确认动作 |

SSE 事件：`session`、`notice`、`thinking`、`tool_start`、`tool_result`、`action_preview`、`delta`、`done`、`error`。

### 12.5 工具清单（15 个）

- 日志：`search_error_logs`、`search_operation_logs`、`search_login_logs`、`diagnose_trace`
- 业务：`search_orders`、`get_order`、`search_users`、`get_user`、`list_roles`、`get_permissions`
- 代码：`search_repo_code`、`read_repo_file`
- 写预览：`preview_create_order`、`preview_create_role`、`preview_set_role_permissions`

### 12.6 代码检索约束

- 只允许 `GITHUB_REPO_URL=https://github.com/QDmqf/chat-admin.git` 的远程快照。
- 优先从 `codeload.github.com` 下载 tar.gz 缓存到 `agent-service/.cache/chat-admin-repo`；`git clone` 仅兜底。
- 禁止读取本地工作区源码；返回文件路径、行号、代码片段，代码文件优先于 Markdown。

### 12.7 写操作安全规则

1. 模型只能调用 `preview_*`，不得声称已经创建/修改。
2. 预览写入 `agent_pending_actions`，状态 `pending`。
3. 前端展示字段、当前权限/调整后权限、风险说明。
4. 用户点击确认后 FastAPI 调 Express；成功写 `confirmed` + result，失败写 `failed` + error_message。
5. 用户取消写 `cancelled`，不产生业务变更。
