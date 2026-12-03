-- 学习模块的四张助手表，保存在独立 chat_admin_agent_learn 数据库。
-- 不创建用户、订单或角色表；user_id 来自现有 Express 身份接口。
-- Docker MySQL 在独立数据卷首次初始化时执行本文件。

-- 会话归属根记录；删除会话会级联删除下方三张子表，但不会删除业务订单/角色。
CREATE TABLE IF NOT EXISTS agent_conversations (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  user_id BIGINT UNSIGNED NOT NULL,
  title VARCHAR(160) NOT NULL DEFAULT '新的对话',
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_agent_conversations_user_updated (user_id, updated_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 持久化用户/助手文本及 trace 等元信息，不保存模型内部 scratchpad。
CREATE TABLE IF NOT EXISTS agent_messages (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  conversation_id BIGINT UNSIGNED NOT NULL,
  role ENUM('user', 'assistant', 'system') NOT NULL,
  content MEDIUMTEXT NOT NULL,
  metadata JSON NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_agent_messages_conversation (conversation_id, id),
  CONSTRAINT fk_agent_messages_conversation
    FOREIGN KEY (conversation_id) REFERENCES agent_conversations (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 工具参数、结果、耗时与 trace_id；用于诊断，当前详情接口未返回此表。
CREATE TABLE IF NOT EXISTS agent_tool_calls (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  conversation_id BIGINT UNSIGNED NOT NULL,
  trace_id VARCHAR(64) NOT NULL DEFAULT '',
  tool_call_id VARCHAR(64) NOT NULL DEFAULT '',
  name VARCHAR(64) NOT NULL,
  arguments JSON NULL,
  result LONGTEXT NULL,
  status VARCHAR(16) NOT NULL DEFAULT 'success',
  duration_ms INT UNSIGNED NOT NULL DEFAULT 0,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_agent_tool_calls_conversation (conversation_id, id),
  KEY idx_agent_tool_calls_trace (trace_id),
  CONSTRAINT fk_agent_tool_calls_conversation
    FOREIGN KEY (conversation_id) REFERENCES agent_conversations (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- payload 用于确认执行，preview 用于展示；confirmed 表示 Express 已返回成功。
CREATE TABLE IF NOT EXISTS agent_pending_actions (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  conversation_id BIGINT UNSIGNED NOT NULL,
  user_id BIGINT UNSIGNED NOT NULL,
  action_type VARCHAR(32) NOT NULL,
  title VARCHAR(160) NOT NULL DEFAULT '',
  payload JSON NOT NULL,
  preview JSON NOT NULL,
  status ENUM('pending', 'confirmed', 'cancelled', 'failed') NOT NULL DEFAULT 'pending',
  result JSON NULL,
  error_message VARCHAR(500) NOT NULL DEFAULT '',
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  confirmed_at DATETIME NULL,
  executed_at DATETIME NULL,
  PRIMARY KEY (id),
  KEY idx_agent_actions_user_status (user_id, status, id),
  KEY idx_agent_actions_conversation (conversation_id, id),
  CONSTRAINT fk_agent_actions_conversation
    FOREIGN KEY (conversation_id) REFERENCES agent_conversations (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
