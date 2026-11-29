// 前后端字段契约：Python store 将 SQL snake_case 转换为这里的 camelCase。
export type AgentMode = 'mock' | 'deepseek'

export interface AgentToolInfo {
  name: string
  description: string
}

export interface AgentMeta {
  mode: AgentMode
  engine?: 'langchain' | 'mock'
  model: string
  user: {
    id: number
    name: string
    username: string
  }
  tools: AgentToolInfo[]
  repo: string
  maxToolRounds: number
}

export interface AgentConversation {
  id: number
  title: string
  messageCount: number
  lastMessage: string
  createdAt: string
  updatedAt: string
}

export type AgentMessageRole = 'user' | 'assistant' | 'system'

export interface AgentMessage {
  id: number
  role: AgentMessageRole
  content: string
  metadata: Record<string, unknown>
  createdAt: string
}

export type AgentActionType = 'create_order' | 'create_role' | 'set_role_permissions'
// 持久化动作状态：confirmed 表示业务接口已成功返回，不是仅点击了确认。
export type AgentActionStatus = 'pending' | 'confirmed' | 'cancelled' | 'failed'

export interface AgentActionField {
  label: string
  value: string
}

export interface AgentActionPreview {
  type?: AgentActionType
  title?: string
  fields?: AgentActionField[]
  notice?: string
}

// payload 是确认时使用的业务参数；preview 是给人阅读的摘要；result 是执行结果。
export interface AgentAction {
  id: number
  conversationId: number
  type: AgentActionType
  title: string
  status: AgentActionStatus
  payload: Record<string, unknown>
  preview: AgentActionPreview
  result?: Record<string, unknown> | null
  errorMessage?: string
  createdAt: string
  confirmedAt?: string
  executedAt?: string
}

export interface AgentConversationDetail extends AgentConversation {
  messages: AgentMessage[]
  actions: AgentAction[]
}

// 工具进度是本轮界面状态；pending_confirmation 与数据库动作状态 pending 对应。
export type AgentToolStatus = 'running' | 'success' | 'failed' | 'pending_confirmation'

export interface AgentToolEvent {
  id: string
  name: string
  label: string
  status: AgentToolStatus
  durationMs?: number
  summary?: string
  actionId?: number
}
