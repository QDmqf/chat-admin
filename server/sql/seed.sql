INSERT INTO roles (id, name, code, description, color, status) VALUES
  (1, '超级管理员', 'admin', '拥有平台全部功能与数据权限，可管理账号、角色与系统配置。', '#6366f1', 'active'),
  (2, '运营管理员', 'operator', '负责日常运营、订单跟进与业务数据处理。', '#0ea5e9', 'active'),
  (3, '客服主管', 'service', '查看用户资料与基础数据，协助日常业务协同。', '#14b8a6', 'active'),
  (4, '财务专员', 'finance', '查看订单流水、处理退款与导出财务对账单。', '#f59e0b', 'active'),
  (5, '只读访客', 'guest', '仅可浏览业务数据，不具备任何写操作权限。', '#94a3b8', 'disabled');

-- 只预置 admin/admin123 和 operator/operator123 两个可登录账号。
-- 其他角色没有预置登录账号，可在用户管理页面新增用户后用初始密码 Chat@123456 登录。
-- 前端登录后固定进入订单管理页，并校验 business:order:list。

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

-- 超级管理员：全部动作权限（权限接口仍返回全部权限 code，鉴权时可按 admin 通配）
INSERT INTO role_permissions (role_id, permission_id) VALUES
  (1, 2), (1, 3), (1, 4), (1, 5), (1, 6), (1, 7),
  (1, 9), (1, 10), (1, 11), (1, 12), (1, 13),
  (1, 15), (1, 16), (1, 17), (1, 19);

-- 运营管理员：订单全部权限 + 日志查看 + 个人中心 + 智能助手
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

INSERT INTO orders
  (order_no, customer, phone, product, amount, status, pay_method, channel, created_at)
VALUES
  ('CA202611220001', '赵可欣', '18610293847', '企业版 · 年度套餐', 13099.00, 'refunding', '银行卡', '代理商', DATE_SUB(NOW(), INTERVAL 30 MINUTE)),
  ('CA202611220002', '杨欣然', '13955781230', '智能客服机器人包', 4599.00, 'pending', '支付宝', '销售直签', DATE_SUB(NOW(), INTERVAL 2 HOUR)),
  ('CA202611220003', '陈奕辰', '18810293847', '私有化部署服务', 27200.00, 'paid', '微信支付', '官网自助', DATE_SUB(NOW(), INTERVAL 4 HOUR)),
  ('CA202611220004', '刘雨桐', '13677520987', 'AI 质检增值服务', 3599.00, 'closed', '余额支付', '小程序', DATE_SUB(NOW(), INTERVAL 6 HOUR)),
  ('CA202611220005', '王皓然', '15822067419', '智能坐席扩容包', 1799.00, 'refunding', '银行卡', '代理商', DATE_SUB(NOW(), INTERVAL 8 HOUR)),
  ('CA202611220006', '李思嘉', '13788102645', '专业版 · 月度套餐', 999.00, 'pending', '支付宝', '销售直签', DATE_SUB(NOW(), INTERVAL 1 DAY));
