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

-- =========================================================
-- 10. API 异常日志
-- =========================================================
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
