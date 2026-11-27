-- ChatAdmin Agent sidecar tables.
-- These tables live in the same MySQL database as the Express business API.

CREATE TABLE IF NOT EXISTS agent_conversations (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  user_id BIGINT UNSIGNED NOT NULL,
  title VARCHAR(160) NOT NULL DEFAULT '新的对话',
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_agent_conversations_user_updated (user_id, updated_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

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
