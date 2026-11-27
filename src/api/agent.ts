import { http } from './request'
import { getToken } from '@/utils/storage'
import type {
  AgentAction,
  AgentConversation,
  AgentConversationDetail,
  AgentMeta,
} from '@/types/agent'

export function getAgentMetaApi() {
  return http.get<AgentMeta>('/agent/meta')
}

export function getAgentConversationsApi() {
  return http.get<AgentConversation[]>('/agent/conversations')
}

export function createAgentConversationApi(title = '新的对话') {
  return http.post<AgentConversation>('/agent/conversations', { title })
}

export function getAgentConversationApi(id: number) {
  return http.get<AgentConversationDetail>(`/agent/conversations/${id}`)
}

export function deleteAgentConversationApi(id: number) {
  return http.delete<{ deleted: boolean }>(`/agent/conversations/${id}`)
}

export function confirmAgentActionApi(id: number) {
  return http.post<AgentAction>(`/agent/actions/${id}/confirm`)
}

export function cancelAgentActionApi(id: number) {
  return http.post<AgentAction>(`/agent/actions/${id}/cancel`)
}

export class AgentStreamError extends Error {
  status: number

  constructor(message: string, status = 0) {
    super(message)
    this.name = 'AgentStreamError'
    this.status = status
  }
}

export interface AgentStreamHandlers {
  onEvent: (event: string, data: Record<string, unknown>) => void
}

function parseEventBlock(block: string): { event: string; data: Record<string, unknown> } | null {
  let event = 'message'
  const dataLines: string[] = []
  for (const line of block.split('\n')) {
    if (!line || line.startsWith(':')) continue
    const separator = line.indexOf(':')
    const field = separator === -1 ? line : line.slice(0, separator)
    let value = separator === -1 ? '' : line.slice(separator + 1)
    if (value.startsWith(' ')) value = value.slice(1)
    if (field === 'event') event = value
    if (field === 'data') dataLines.push(value)
  }
  if (!dataLines.length) return null
  try {
    const data = JSON.parse(dataLines.join('\n')) as Record<string, unknown>
    return { event, data }
  } catch {
    return null
  }
}

/**
 * EventSource cannot carry an Authorization header, so the chat endpoint is
 * consumed with fetch + ReadableStream and parsed as SSE manually.
 */
export async function streamAgentChat(
  payload: { conversationId?: number; message: string },
  handlers: AgentStreamHandlers,
  signal?: AbortSignal,
): Promise<void> {
  const base = (import.meta.env.VITE_API_BASE_URL || '/api').replace(/\/$/, '')
  const token = getToken()
  const response = await fetch(`${base}/agent/chat`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      'X-Request-Id': `chat-admin-agent-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
    },
    body: JSON.stringify(payload),
    signal,
  })

  if (!response.ok) {
    let detail = '智能助手请求失败，请稍后重试'
    try {
      const body = (await response.json()) as { detail?: string; message?: string }
      detail = body.detail || body.message || detail
    } catch {
      // Ignore non-JSON error bodies and use the generic message.
    }
    throw new AgentStreamError(detail, response.status)
  }
  if (!response.body) {
    throw new AgentStreamError('当前浏览器不支持流式响应')
  }

  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''

  const consume = (block: string) => {
    const parsed = parseEventBlock(block)
    if (parsed) handlers.onEvent(parsed.event, parsed.data)
  }

  while (true) {
    const { value, done } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })
    buffer = buffer.replace(/\r\n/g, '\n')
    let cut = buffer.indexOf('\n\n')
    while (cut !== -1) {
      const block = buffer.slice(0, cut)
      buffer = buffer.slice(cut + 2)
      if (block.trim()) consume(block)
      cut = buffer.indexOf('\n\n')
    }
  }
  buffer += decoder.decode()
  buffer = buffer.replace(/\r\n/g, '\n').trim()
  if (buffer) consume(buffer)
}
