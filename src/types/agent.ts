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
