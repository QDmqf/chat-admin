<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, type Component } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { message, Modal } from 'ant-design-vue'
import {
  BugOutlined,
  CheckCircleOutlined,
  ClockCircleOutlined,
  CloseCircleOutlined,
  CodeOutlined,
  DatabaseOutlined,
  DeleteOutlined,
  GithubOutlined,
  LoadingOutlined,
  PlusOutlined,
  ReloadOutlined,
  RobotOutlined,
  SafetyCertificateOutlined,
  SendOutlined,
  ShoppingCartOutlined,
  StopOutlined,
  ThunderboltOutlined,
} from '@ant-design/icons-vue'
import dayjs from 'dayjs'
import PageHeader from '@/components/PageHeader.vue'
import UserAvatar from '@/components/UserAvatar.vue'
import {
  AgentStreamError,
  cancelAgentActionApi,
  confirmAgentActionApi,
  deleteAgentConversationApi,
  getAgentConversationApi,
  getAgentConversationsApi,
  getAgentMetaApi,
  streamAgentChat,
} from '@/api/agent'
import type {
  AgentAction,
  AgentActionStatus,
  AgentConversation,
  AgentConversationDetail,
  AgentMessage,
  AgentMeta,
  AgentToolEvent,
  AgentToolStatus,
} from '@/types/agent'
import { formatDateTime } from '@/utils/format'
import { useUserStore } from '@/stores/user'

// 阅读入口：send → streamAgentChat → handleEvent；写操作走 askConfirm → executeAction。
// 本页负责界面状态，模型编排在 agent-service，业务写入由 Express 完成。
defineOptions({ name: 'AgentAssistant' })

const router = useRouter()
const route = useRoute()
const userStore = useUserStore()

// 服务信息、历史列表与当前会话分别存放；切换会话时重新读取消息和动作。
const meta = ref<AgentMeta | null>(null)
const conversations = ref<AgentConversation[]>([])
const activeId = ref<number | null>(null)
const messages = ref<AgentMessage[]>([])
const actions = ref<AgentAction[]>([])
// tools 仅保存本轮 SSE 工具进度；历史详情接口不返回工具时间线。
const tools = ref<AgentToolEvent[]>([])
const question = ref('')
const metaLoading = ref(false)
const conversationsLoading = ref(false)
const detailLoading = ref(false)
// sending 防止重复发送/切换；processingActionId 表示正在确认或取消的动作。
const sending = ref(false)
const streamStatus = ref('')
const streamNotice = ref('')
const streamError = ref('')
const processingActionId = ref<number | null>(null)
const messageListRef = ref<HTMLElement>()
const inputRef = ref<{ focus?: () => void }>()
let streamController: AbortController | null = null

const quickPrompts: Array<{ icon: Component; title: string; description: string; prompt: string }> = [
  {
    icon: BugOutlined,
    title: '排查最近的错误',
    description: '聚合错误日志，按 trace_id 还原链路',
    prompt: '帮我排查最近的接口错误日志，并给出可能原因。',
  },
  {
    icon: ShoppingCartOutlined,
    title: '查询待支付订单',
    description: '从 Express 业务库读取真实订单',
    prompt: '查询当前的待支付订单，并汇总金额和客户。',
  },
  {
    icon: GithubOutlined,
    title: '检索 GitHub 代码',
    description: '只读检索远程仓库，不读取本地源码',
    prompt: '在 GitHub 仓库中搜索权限校验的实现，并引用文件路径和行号。',
  },
  {
    icon: PlusOutlined,
    title: '预览创建订单',
    description: '先看变更预览，人工确认后才写入',
    prompt: '创建订单：客户 李女士，手机 13800138000，产品 企业版年度套餐，金额 3288。',
  },
]

const activeConversation = computed(() => conversations.value.find((item) => item.id === activeId.value))
const activeTitle = computed(() => activeConversation.value?.title || '新的对话')
const pendingActions = computed(() => actions.value.filter((item) => item.status === 'pending'))
const modeLabel = computed(() => (meta.value?.mode === 'deepseek' ? 'DeepSeek 在线' : '本地演示'))
const modeColor = computed(() => (meta.value?.mode === 'deepseek' ? 'green' : 'gold'))
const engineLabel = computed(() => (meta.value?.engine === 'langchain' ? 'LangChain Agent' : '本地规则'))

function relativeTime(value?: string): string {
  if (!value) return ''
  const target = dayjs(value)
  if (!target.isValid()) return ''
  const minutes = dayjs().diff(target, 'minute')
  if (minutes < 1) return '刚刚'
  if (minutes < 60) return `${minutes} 分钟前`
  const hours = Math.floor(minutes / 60)
  if (hours < 24) return `${hours} 小时前`
  const days = Math.floor(hours / 24)
  if (days < 7) return `${days} 天前`
  return target.format('MM-DD HH:mm')
}

function messageTime(value?: string): string {
  return value ? formatDateTime(value, 'MM-DD HH:mm') : ''
}


// 模型回复是不可信文本。先转义 HTML，再生成本页支持的 Markdown 标签供 v-html 展示。
function escapeHtml(value: string): string {
  return value
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
}

function renderInline(value: string): string {
  return escapeHtml(value)
    .replace(/`([^`]+)`/g, (_match, code: string) => `<code>${code}</code>`)
    .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
}

function isTableSeparator(line: string): boolean {
  const cells = line.trim().replace(/^\||\|$/g, '').split('|')
  return cells.length > 0 && cells.every((cell) => /^:?-{3,}:?$/.test(cell.trim()))
}

function tableCells(line: string): string[] {
  return line.trim().replace(/^\||\|$/g, '').split('|').map((cell) => cell.trim())
}

// 轻量渲染器支持代码块、表格、标题、列表和段落，并非完整 Markdown 语法实现。
function renderMarkdown(value: string): string {
  const lines = value.replace(/\r\n/g, '\n').split('\n')
  const output: string[] = []
  let index = 0
  while (index < lines.length) {
    const line = lines[index]
    if (/^\s*```/.test(line)) {
      index += 1
      const code: string[] = []
      while (index < lines.length && !/^\s*```/.test(lines[index])) {
        code.push(lines[index])
        index += 1
      }
      if (index < lines.length) index += 1
      output.push(`<pre><code>${escapeHtml(code.join('\n'))}</code></pre>`)
      continue
    }

    if (/^\s*\|.*\|\s*$/.test(line) && index + 1 < lines.length && isTableSeparator(lines[index + 1])) {
      const header = tableCells(line)
      index += 2
      const rows: string[][] = []
      while (index < lines.length && /^\s*\|.*\|\s*$/.test(lines[index])) {
        rows.push(tableCells(lines[index]))
        index += 1
      }
      const head = header.map((cell) => `<th>${renderInline(cell)}</th>`).join('')
      const body = rows
        .map((row) => `<tr>${row.map((cell) => `<td>${renderInline(cell)}</td>`).join('')}</tr>`)
        .join('')
      output.push(`<div class="markdown-table"><table><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table></div>`)
      continue
    }

    const heading = line.match(/^(#{1,4})\s+(.+)$/)
    if (heading) {
      const level = heading[1].length
      output.push(`<h${level}>${renderInline(heading[2])}</h${level}>`)
      index += 1
      continue
    }

    if (/^\s*[-*]\s+/.test(line)) {
      const items: string[] = []
      while (index < lines.length && /^\s*[-*]\s+/.test(lines[index])) {
        items.push(lines[index].replace(/^\s*[-*]\s+/, ''))
        index += 1
      }
      output.push(`<ul>${items.map((item) => `<li>${renderInline(item)}</li>`).join('')}</ul>`)
      continue
    }

    if (/^\s*\d+\.\s+/.test(line)) {
      const items: string[] = []
      while (index < lines.length && /^\s*\d+\.\s+/.test(lines[index])) {
        items.push(lines[index].replace(/^\s*\d+\.\s+/, ''))
        index += 1
      }
      output.push(`<ol>${items.map((item) => `<li>${renderInline(item)}</li>`).join('')}</ol>`)
      continue
    }

    if (!line.trim()) {
      index += 1
      continue
    }

    const paragraph: string[] = [line]
    index += 1
    while (
      index < lines.length &&
      lines[index].trim() &&
      !/^\s*```/.test(lines[index]) &&
      !/^#{1,4}\s+/.test(lines[index]) &&
      !/^\s*[-*]\s+/.test(lines[index]) &&
      !/^\s*\d+\.\s+/.test(lines[index]) &&
      !/^\s*\|.*\|\s*$/.test(lines[index])
    ) {
      paragraph.push(lines[index])
      index += 1
    }
    output.push(`<p>${renderInline(paragraph.join(' '))}</p>`)
  }
  return output.join('')
}

function previewText(value?: string): string {
  return (value || '')
    .replace(/```[\s\S]*?```/g, ' [代码] ')
    .replace(/[-|#>*`]/g, ' ')
    .replace(/\s+/g, ' ')
    .trim()
}

function statusColor(status: AgentActionStatus): string {
  const map: Record<AgentActionStatus, string> = {
    pending: 'gold',
    confirmed: 'green',
    cancelled: 'default',
    failed: 'red',
  }
  return map[status]
}

function statusLabel(status: AgentActionStatus): string {
  const map: Record<AgentActionStatus, string> = {
    pending: '等待确认',
    confirmed: '已执行',
    cancelled: '已取消',
    failed: '执行失败',
  }
  return map[status]
}

function toolStatusLabel(status: AgentToolStatus): string {
  const map: Record<AgentToolStatus, string> = {
    running: '进行中',
    success: '已完成',
    failed: '失败',
    pending_confirmation: '等待确认',
  }
  return map[status]
}

function toolIcon(status: AgentToolStatus): Component {
  if (status === 'running') return LoadingOutlined
  if (status === 'failed') return CloseCircleOutlined
  if (status === 'pending_confirmation') return ClockCircleOutlined
  return CheckCircleOutlined
}

function actionResultText(action: AgentAction): string {
  if (action.status === 'failed') return action.errorMessage || '执行失败，请稍后重试。'
  if (action.status === 'confirmed') {
    const result = action.result || {}
    const orderNo = result.orderNo || result.order_no
    if (action.type === 'create_order' && orderNo) return `订单 ${orderNo} 已写入业务库。`
    if (action.type === 'create_role' && result.name) return `角色「${result.name}」已创建。`
    if (action.type === 'set_role_permissions') return '角色权限已更新。'
    return '操作已执行。'
  }
  if (action.status === 'cancelled') return '操作已取消，未写入业务数据。'
  return action.preview?.notice || '确认后才会调用 Express 执行。'
}

async function scrollToBottom(): Promise<void> {
  await nextTick()
  const element = messageListRef.value
  if (element) element.scrollTop = element.scrollHeight
}

async function loadMeta(): Promise<void> {
  metaLoading.value = true
  try {
    meta.value = await getAgentMetaApi()
  } catch {
    // The axios interceptor already exposed the error.
  } finally {
    metaLoading.value = false
  }
}

async function loadConversations(): Promise<void> {
  conversationsLoading.value = true
  try {
    conversations.value = await getAgentConversationsApi()
    if (activeId.value && !conversations.value.some((item) => item.id === activeId.value)) {
      activeId.value = null
      messages.value = []
      actions.value = []
    }
  } catch {
    // The axios interceptor already exposed the error.
  } finally {
    conversationsLoading.value = false
  }
}

// 从数据库重新同步消息 ID 和动作状态，替换流式阶段的临时显示。
async function refreshActiveConversation(): Promise<void> {
  if (!activeId.value) return
  const detail = await getAgentConversationApi(activeId.value)
  messages.value = detail.messages
  actions.value = detail.actions
  await scrollToBottom()
}

// 生成中禁止切换，避免当前 SSE 事件追加到另一段会话。
async function selectConversation(id: number): Promise<void> {
  if (sending.value) return
  activeId.value = id
  detailLoading.value = true
  streamError.value = ''
  streamNotice.value = ''
  streamStatus.value = ''
  tools.value = []
  try {
    const detail = await getAgentConversationApi(id)
    messages.value = detail.messages
    actions.value = detail.actions
    await scrollToBottom()
  } catch {
    // Keep the current state; the interceptor already showed the message.
  } finally {
    detailLoading.value = false
  }
}

// 这里只清空本地选择；首次发送时后端才真正创建会话，不调用新建会话 API。
function startNew(): void {
  if (sending.value) return
  activeId.value = null
  messages.value = []
  actions.value = []
  tools.value = []
  streamError.value = ''
  streamNotice.value = ''
  streamStatus.value = ''
  question.value = ''
  nextTick(() => inputRef.value?.focus?.())
}

function usePrompt(prompt: string): void {
  if (sending.value) return
  question.value = prompt
  nextTick(() => inputRef.value?.focus?.())
}

// 乐观展示：使用负数临时 ID；收到 done 后再从服务端详情读取正式记录。
function appendLocalMessage(role: 'user' | 'assistant', content: string): AgentMessage {
  const item: AgentMessage = {
    id: -Date.now() - (role === 'assistant' ? 1 : 0),
    role,
    content,
    metadata: {},
    createdAt: dayjs().format('YYYY-MM-DD HH:mm:ss'),
  }
  messages.value.push(item)
  return item
}

// SSE 协议到响应式状态的唯一分发入口；事件字段与后端 _event(...) 对应。
function handleEvent(event: string, data: Record<string, unknown>): void {
  // session 最先提供服务端分配的会话 ID，后续追问复用该 ID。
  if (event === 'session') {
    const id = Number(data.conversationId || 0)
    if (id) {
      activeId.value = id
      const title = String(data.title || '新的对话')
      const current = conversations.value.find((item) => item.id === id)
      if (current) {
        current.title = title
        current.updatedAt = dayjs().format('YYYY-MM-DD HH:mm:ss')
      }
    }
    return
  }
  if (event === 'notice') {
    streamNotice.value = String(data.message || '')
    return
  }
  if (event === 'thinking') {
    streamStatus.value = String(data.message || '正在分析…')
    return
  }
  if (event === 'tool_start') {
    const id = String(data.id || '')
    const eventItem: AgentToolEvent = {
      id,
      name: String(data.name || ''),
      label: String(data.label || data.name || '工具'),
      status: 'running',
    }
    const existing = tools.value.find((item) => item.id === id)
    if (existing) Object.assign(existing, eventItem)
    else tools.value.push(eventItem)
    streamStatus.value = `正在${eventItem.label}…`
    return
  }
  if (event === 'tool_result') {
    const id = String(data.id || '')
    const existing = tools.value.find((item) => item.id === id)
    const status = String(data.status || 'success') as AgentToolStatus
    if (existing) {
      existing.status = status
      existing.durationMs = Number(data.durationMs || 0)
      existing.summary = String(data.summary || '')
    }
    streamStatus.value = status === 'failed' ? '工具有一步没有成功' : '正在整理证据…'
    return
  }
  // 预览已经保存在 Agent 表中，但此时订单/角色尚未写入；用 toolCallId 关联进度卡。
  if (event === 'action_preview') {
    const action = data.action as AgentAction | undefined
    if (action?.id) {
      const existing = actions.value.find((item) => item.id === action.id)
      if (existing) Object.assign(existing, action)
      else actions.value.unshift(action)
      const toolCallId = String(data.toolCallId || '')
      const tool = tools.value.find((item) => item.id === toolCallId)
      if (tool) {
        tool.actionId = action.id
        tool.summary = '等待确认执行'
      }
    }
    return
  }
  // 追加文本分片；done 再用完整内容覆盖，避免最终展示残缺。
  if (event === 'delta') {
    const assistant = messages.value[messages.value.length - 1]
    if (assistant?.role === 'assistant') {
      assistant.content += String(data.content || '')
      streamStatus.value = ''
      void scrollToBottom()
    }
    return
  }
  if (event === 'error') {
    streamError.value = String(data.message || '智能助手生成失败')
    streamStatus.value = ''
    return
  }
  if (event === 'done') {
    const content = String(data.content || '')
    const assistant = messages.value[messages.value.length - 1]
    if (assistant?.role === 'assistant') {
      assistant.content = content || assistant.content
      assistant.metadata = { ...assistant.metadata, streamed: true }
    }
    streamStatus.value = ''
  }
}

// 一轮对话：防重入 → 本地消息占位 → POST SSE → 清理 → 完成后读取持久化详情。
async function send(): Promise<void> {
  const text = question.value.trim()
  if (!text || sending.value) return

  sending.value = true
  streamError.value = ''
  streamNotice.value = ''
  streamStatus.value = '正在连接 Agent…'
  tools.value = []
  question.value = ''
  appendLocalMessage('user', text)
  const assistantPlaceholder = appendLocalMessage('assistant', '')
  await scrollToBottom()

  streamController = new AbortController()
  // 只有 done 才代表完整结束；连接关闭、error 事件或主动停止不等于完成。
  let finished = false

  try {
    await streamAgentChat(
      { conversationId: activeId.value || undefined, message: text },
      {
        onEvent: (event, data) => {
          if (event === 'done') finished = true
          handleEvent(event, data)
        },
      },
      streamController.signal,
    )
  } catch (error) {
    if (error instanceof DOMException && error.name === 'AbortError') {
      streamStatus.value = ''
    } else if (error instanceof AgentStreamError) {
      streamError.value = error.message
      streamStatus.value = ''
      if (error.status === 401) {
        userStore.resetState()
        message.error('登录状态已过期，请重新登录')
        router.replace({ path: '/login', query: { redirect: route.fullPath } })
      } else {
        message.error(error.message)
      }
    } else {
      streamError.value = '网络连接中断，智能助手暂时不可用'
      streamStatus.value = ''
      message.error(streamError.value)
    }
  } finally {
    sending.value = false
    streamController = null
    if (!assistantPlaceholder.content) {
      const index = messages.value.indexOf(assistantPlaceholder)
      if (index >= 0) messages.value.splice(index, 1)
    }
    await loadConversations()
    if (finished && activeId.value) {
      try {
        await refreshActiveConversation()
      } catch {
        // Keep the already streamed content if refreshing fails.
      }
    }
  }
}

// 仅中断浏览器连接；不能回滚已执行工具或删除已保存消息，也不保证服务端工作立即终止。
function stop(): void {
  streamController?.abort()
}

// 中文输入法选词时不发送；Shift+Enter 保留换行，Enter 才发送。
function handleEnter(event: KeyboardEvent): void {
  if (event.isComposing || event.shiftKey) return
  event.preventDefault()
  void send()
}

function removeConversation(conversation: AgentConversation): void {
  Modal.confirm({
    title: '删除这段对话？',
    content: `「${conversation.title}」及其消息记录会被永久删除，已执行的操作不会回滚。`,
    okText: '删除',
    okType: 'danger',
    cancelText: '取消',
    async onOk() {
      await deleteAgentConversationApi(conversation.id)
      message.success('对话已删除')
      if (activeId.value === conversation.id) startNew()
      await loadConversations()
    },
  })
}

// 人工确认是正式业务写入的入口，模型生成预览不能绕过此步骤。
function askConfirm(action: AgentAction): void {
  Modal.confirm({
    title: '确认执行这个操作？',
    content: `${action.preview?.title || action.title}。确认后 Agent 会调用 Express 写入业务数据，并记录操作审计日志。`,
    okText: '确认执行',
    cancelText: '再检查一下',
    async onOk() {
      await executeAction(action, 'confirm')
    },
  })
}

// 确认/取消走普通 HTTP，成功后刷新详情；失败时拦截器提示，页面状态需重新读取。
async function executeAction(action: AgentAction, mode: 'confirm' | 'cancel'): Promise<void> {
  processingActionId.value = action.id
  try {
    const updated =
      mode === 'confirm'
        ? await confirmAgentActionApi(action.id)
        : await cancelAgentActionApi(action.id)
    const index = actions.value.findIndex((item) => item.id === action.id)
    if (index >= 0) actions.value[index] = updated
    const tool = tools.value.find((item) => item.actionId === action.id)
    if (tool) {
      if (updated.status === 'confirmed') {
        tool.status = 'success'
        tool.summary = '已确认执行'
      } else if (updated.status === 'cancelled') {
        tool.status = 'success'
        tool.summary = '已取消，未写入业务数据'
      } else if (updated.status === 'failed') {
        tool.status = 'failed'
        tool.summary = updated.errorMessage || '执行失败'
      }
    }
    message.success(mode === 'confirm' ? '操作已执行' : '已取消该操作')
    await refreshActiveConversation()
    await loadConversations()
  } catch {
    // The interceptor already rendered the server's detail message.
  } finally {
    processingActionId.value = null
  }
}

function toolDescription(name: string): string {
  return meta.value?.tools.find((item) => item.name === name)?.description || '工具调用'
}

// 元信息与会话列表互不依赖，可以并行加载；页面退出时关闭当前流。
onMounted(async () => {
  await Promise.all([loadMeta(), loadConversations()])
})

onBeforeUnmount(() => {
  streamController?.abort()
})
</script>

<template>
  <div class="agent-page">
    <PageHeader
      title="智能助手"
      description="让 Agent 先查证据，再给结论；涉及写入时停下等你确认。"
      badge="BETA"
    >
      <template #actions>
        <a-tag :color="modeColor" class="agent-mode-tag">
          <span class="agent-mode-tag__dot" />
          {{ modeLabel }}
        </a-tag>
        <a-button :loading="metaLoading" @click="loadMeta">
          <template #icon><ReloadOutlined /></template>
          刷新状态
        </a-button>
        <a-button type="primary" :disabled="sending" @click="startNew">
          <template #icon><PlusOutlined /></template>
          新建对话
        </a-button>
      </template>
    </PageHeader>

    <section class="agent-hero">
      <div class="agent-hero__copy">
        <div class="agent-hero__eyebrow">
          <span class="agent-hero__pulse" />
          AGENT WORKSPACE
        </div>
        <h2>把日志、订单与代码，变成可执行的答案。</h2>
        <p>
          通过对话查询 Express 业务数据、定位异常链路，或检索远程 GitHub 代码。
          写操作先预览，只有你点击确认后才会真正执行。
        </p>
        <div class="agent-hero__chips">
          <span><DatabaseOutlined />业务数据只读查询</span>
          <span><GithubOutlined />GitHub 只读检索</span>
          <span><SafetyCertificateOutlined />写操作人工确认</span>
        </div>
      </div>
      <div class="agent-hero__scope">
        <div class="agent-hero__scope-head">
          <GithubOutlined />
          <span>唯一代码来源</span>
        </div>
        <strong>QDmqf / chat-admin</strong>
        <small>GitHub main · 远程快照缓存 · 不读取本地源码</small>
        <div class="agent-hero__divider" />
        <div class="agent-hero__scope-row">
          <span>模型</span>
          <b>{{ meta?.model || '待连接' }}</b>
        </div>
        <div class="agent-hero__scope-row">
          <span>可用工具</span>
          <b>{{ meta?.tools.length || 0 }} 个受控工具</b>
        </div>
      </div>
    </section>

    <div class="agent-shell">
      <!-- 左栏：当前账号的历史会话；中栏：消息与输入；右栏：工具与待确认操作。 -->
      <aside class="agent-panel conversation-panel">
        <div class="panel-heading">
          <div>
            <span class="panel-kicker">HISTORY</span>
            <h3>最近对话</h3>
          </div>
          <a-tooltip title="新建对话">
            <a-button type="text" size="small" :disabled="sending" @click="startNew">
              <template #icon><PlusOutlined /></template>
            </a-button>
          </a-tooltip>
        </div>

        <div v-if="conversationsLoading" class="conversation-loading">
          <a-spin size="small" />
        </div>
        <div v-else-if="conversations.length" class="conversation-list">
          <div
            v-for="conversation in conversations"
            :key="conversation.id"
            class="conversation-item"
            :class="{ 'is-active': conversation.id === activeId }"
            role="button"
            tabindex="0"
            @click="selectConversation(conversation.id)"
            @keydown.enter="selectConversation(conversation.id)"
          >
            <div class="conversation-item__body">
              <div class="conversation-item__title">
                <span class="conversation-item__dot" />
                {{ conversation.title }}
              </div>
              <p>{{ previewText(conversation.lastMessage) || '还没有消息' }}</p>
              <small>{{ relativeTime(conversation.updatedAt) }} · {{ conversation.messageCount }} 条</small>
            </div>
            <a-tooltip title="删除对话">
              <a-button
                class="conversation-item__delete"
                type="text"
                size="small"
                @click.stop="removeConversation(conversation)"
              >
                <template #icon><DeleteOutlined /></template>
              </a-button>
            </a-tooltip>
          </div>
        </div>
        <div v-else class="conversation-empty">
          <RobotOutlined />
          <p>还没有对话记录</p>
          <span>从右侧的示例开始，或直接提问。</span>
        </div>

        <div class="conversation-footer">
          <SafetyCertificateOutlined />
          <span>对话按账号隔离，历史记录保存在本地 MySQL。</span>
        </div>
      </aside>

      <section class="agent-panel chat-panel">
        <header class="chat-heading">
          <div class="chat-agent">
            <span class="chat-agent__avatar"><RobotOutlined /></span>
            <div>
              <h3>{{ activeTitle }}</h3>
              <p>
                <span class="online-dot" />
                ChatAdmin Agent
                <span class="chat-heading__separator">·</span>
                {{ meta?.mode === 'deepseek' ? 'DeepSeek 推理' : '本地演示规划器' }}
              </p>
            </div>
          </div>
          <div class="chat-heading__right">
            <a-tag v-if="sending" color="processing">思考中</a-tag>
            <a-tooltip title="重新读取当前会话">
              <a-button
                type="text"
                size="small"
                :disabled="!activeId || sending"
                @click="refreshActiveConversation"
              >
                <template #icon><ReloadOutlined /></template>
              </a-button>
            </a-tooltip>
          </div>
        </header>

        <div ref="messageListRef" class="message-list">
          <div v-if="streamNotice" class="stream-notice">
            <ThunderboltOutlined />
            <span>{{ streamNotice }}</span>
          </div>

          <div v-if="!messages.length" class="welcome-state">
            <div class="welcome-orb">
              <span class="welcome-orb__ring" />
              <RobotOutlined />
            </div>
            <h3>今天想从哪件事开始？</h3>
            <p>描述现象、贴上 trace_id，或直接说出你要查询的业务数据。</p>
            <div class="prompt-grid">
              <button
                v-for="prompt in quickPrompts"
                :key="prompt.title"
                class="prompt-card"
                type="button"
                :disabled="sending"
                @click="usePrompt(prompt.prompt)"
              >
                <component :is="prompt.icon" class="prompt-card__icon" />
                <span>
                  <strong>{{ prompt.title }}</strong>
                  <small>{{ prompt.description }}</small>
                </span>
              </button>
            </div>
          </div>

          <template v-else>
            <div
              v-for="item in messages"
              :key="item.id"
              class="message"
              :class="`message--${item.role}`"
            >
              <div class="message__avatar">
                <UserAvatar
                  v-if="item.role === 'user'"
                  :name="userStore.displayName"
                  :color="userStore.avatarColor"
                  :size="30"
                />
                <span v-else class="agent-avatar"><RobotOutlined /></span>
              </div>
              <div class="message__body">
                <div class="message__meta">
                  <span>{{ item.role === 'user' ? userStore.displayName : 'ChatAdmin Agent' }}</span>
                  <span>{{ messageTime(item.createdAt) }}</span>
                </div>
                <div class="message__bubble">
                  <div v-if="item.content" class="message__content" v-html="renderMarkdown(item.content)" />
                  <div v-else-if="sending && item === messages[messages.length - 1]" class="typing">
                    <i /><i /><i />
                    <span>{{ streamStatus || '正在思考' }}</span>
                  </div>
                </div>
              </div>
            </div>
          </template>

          <div v-if="tools.length" class="tool-trace">
            <div class="tool-trace__title">
              <CodeOutlined />
              <span>本轮工具轨迹</span>
              <small>{{ tools.length }} steps</small>
            </div>
            <div v-for="tool in tools" :key="tool.id" class="tool-trace__item">
              <span class="tool-trace__icon" :class="`is-${tool.status}`">
                <component :is="toolIcon(tool.status)" :spin="tool.status === 'running'" />
              </span>
              <div class="tool-trace__body">
                <div>
                  <strong>{{ tool.label }}</strong>
                  <span class="tool-trace__status">{{ toolStatusLabel(tool.status) }}</span>
                </div>
                <p>{{ tool.summary || toolDescription(tool.name) }}</p>
              </div>
              <small v-if="tool.durationMs !== undefined">{{ tool.durationMs }}ms</small>
            </div>
          </div>

          <div v-if="streamStatus && sending && messages.some((item) => !item.content)" class="streaming-hint">
            <LoadingOutlined spin />
            {{ streamStatus }}
          </div>

          <div v-if="streamError" class="stream-error">
            <CloseCircleOutlined />
            <span>{{ streamError }}</span>
          </div>
        </div>

        <div class="chat-composer">
          <a-textarea
            ref="inputRef"
            v-model:value="question"
            class="chat-input"
            :auto-size="{ minRows: 2, maxRows: 5 }"
            :disabled="sending"
            placeholder="描述你要排查的问题、要查询的数据，或直接说出写操作…"
            @press-enter="handleEnter"
          />
          <div class="composer-bar">
            <span class="composer-hint">
              <kbd>Enter</kbd> 发送 · <kbd>Shift</kbd> + <kbd>Enter</kbd> 换行
            </span>
            <div class="composer-actions">
              <a-button v-if="sending" danger aria-label="停止生成" @click="stop">
                <template #icon><StopOutlined /></template>
                停止生成
              </a-button>
              <a-button type="primary" aria-label="发送" :disabled="!question.trim() || sending" @click="send">
                <template #icon><SendOutlined /></template>
                发送
              </a-button>
            </div>
          </div>
          <div class="composer-footnote">
            <SafetyCertificateOutlined />
            Agent 只读取授权范围内的数据；写操作会停在预览，确认后才执行。
          </div>
        </div>
      </section>

      <aside class="agent-panel context-panel">
        <div class="context-block">
          <div class="context-heading">
            <span class="panel-kicker">CONTEXT</span>
            <h3>会话上下文</h3>
          </div>
          <div class="context-profile">
            <UserAvatar
              :name="userStore.displayName"
              :color="userStore.avatarColor"
              :size="38"
              show-status
            />
            <div>
              <strong>{{ userStore.displayName }}</strong>
              <span>{{ meta?.user.username || userStore.profile?.username || '当前账号' }}</span>
            </div>
            <a-tag color="blue">agent:use</a-tag>
          </div>
          <dl class="context-list">
            <div><dt>运行模式</dt><dd>{{ modeLabel }}</dd></div>
            <div><dt>编排引擎</dt><dd>{{ engineLabel }}</dd></div>
            <div><dt>模型</dt><dd>{{ meta?.model || 'mock' }}</dd></div>
            <div><dt>工具上限</dt><dd>{{ meta?.maxToolRounds || 4 }} 轮 / 次</dd></div>
            <div><dt>代码仓库</dt><dd class="is-mono">QDmqf/chat-admin</dd></div>
          </dl>
        </div>

        <div class="context-block">
          <div class="context-heading">
            <span class="panel-kicker">TOOLS</span>
            <h3>工具轨迹</h3>
          </div>
          <div v-if="tools.length" class="context-tool-list">
            <div v-for="tool in tools" :key="tool.id" class="context-tool">
              <span :class="`is-${tool.status}`"><component :is="toolIcon(tool.status)" /></span>
              <div>
                <strong>{{ tool.label }}</strong>
                <small>{{ toolStatusLabel(tool.status) }}</small>
              </div>
            </div>
          </div>
          <div v-else class="context-empty">
            <CodeOutlined />
            <span>工具调用会显示在这里，方便回溯每一步依据。</span>
          </div>
        </div>

        <div class="context-block context-actions-block">
          <div class="context-heading">
            <span class="panel-kicker">ACTIONS</span>
            <h3>
              待确认操作
              <a-badge :count="pendingActions.length" :show-zero="false" />
            </h3>
          </div>
          <div v-if="actions.length" class="action-list">
            <div
              v-for="action in actions"
              :key="action.id"
              class="action-card"
              :class="`is-${action.status}`"
            >
              <div class="action-card__head">
                <div>
                  <span class="action-card__type">{{ action.type }}</span>
                  <strong>{{ action.preview?.title || action.title }}</strong>
                </div>
                <a-tag :color="statusColor(action.status)">{{ statusLabel(action.status) }}</a-tag>
              </div>
              <div class="action-card__fields">
                <div v-for="field in action.preview?.fields || []" :key="field.label">
                  <span>{{ field.label }}</span>
                  <strong>{{ field.value }}</strong>
                </div>
              </div>
              <p class="action-card__note">{{ actionResultText(action) }}</p>
              <div v-if="action.status === 'pending'" class="action-card__footer">
                <a-button
                  size="small"
                  :disabled="processingActionId === action.id"
                  @click="executeAction(action, 'cancel')"
                >
                  取消
                </a-button>
                <a-button
                  size="small"
                  type="primary"
                  :loading="processingActionId === action.id"
                  @click="askConfirm(action)"
                >
                  <template #icon><CheckCircleOutlined /></template>
                  确认执行
                </a-button>
              </div>
            </div>
          </div>
          <div v-else class="context-empty">
            <SafetyCertificateOutlined />
            <span>当 Agent 准备创建订单、角色或调整权限时，预览会出现在这里。</span>
          </div>
        </div>

        <div class="context-boundary">
          <SafetyCertificateOutlined />
          <div>
            <strong>安全边界</strong>
            <span>代码只读 GitHub 仓库；写入统一走 Express，需确认并留痕。</span>
          </div>
        </div>
      </aside>
    </div>
  </div>
</template>

<style scoped lang="less">
.agent-page {
  display: flex;
  flex-direction: column;
  gap: 16px;
  padding-bottom: 8px;
}

.agent-mode-tag {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  margin: 0;
  padding: 2px 10px;
  border-radius: 999px;

  &__dot {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: #10b981;
    box-shadow: 0 0 0 3px rgba(16, 185, 129, 0.12);
  }
}

.agent-hero {
  position: relative;
  display: grid;
  grid-template-columns: minmax(0, 1fr) 260px;
  gap: 28px;
  padding: 22px 26px;
  overflow: hidden;
  color: #e7edf7;
  background:
    radial-gradient(circle at 86% 18%, rgba(99, 102, 241, 0.4), transparent 34%),
    radial-gradient(circle at 62% 120%, rgba(6, 182, 212, 0.16), transparent 40%),
    #0d1526;
  border: 1px solid rgba(129, 140, 248, 0.16);
  border-radius: @radius-xl;
  box-shadow: 0 20px 45px -32px rgba(13, 21, 38, 0.85);

  &::after {
    position: absolute;
    inset: 0;
    content: '';
    pointer-events: none;
    background-image: linear-gradient(rgba(148, 163, 184, 0.035) 1px, transparent 1px),
      linear-gradient(90deg, rgba(148, 163, 184, 0.035) 1px, transparent 1px);
    background-size: 32px 32px;
    mask-image: linear-gradient(90deg, transparent, #000 35%, #000);
  }

  &__copy,
  &__scope {
    position: relative;
    z-index: 1;
  }

  &__eyebrow {
    display: flex;
    align-items: center;
    gap: 8px;
    margin-bottom: 8px;
    color: #a5b4fc;
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 0.16em;
  }

  &__pulse {
    width: 7px;
    height: 7px;
    background: #34d399;
    border-radius: 50%;
    box-shadow: 0 0 0 4px rgba(52, 211, 153, 0.12);
  }

  h2 {
    color: #f8fafc;
    font-size: 24px;
    font-weight: 700;
    letter-spacing: -0.03em;
    line-height: 1.25;
  }

  p {
    max-width: 660px;
    margin-top: 8px;
    color: #94a3b8;
    font-size: 12.5px;
    line-height: 1.7;
  }

  &__chips {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin-top: 14px;

    span {
      display: inline-flex;
      gap: 6px;
      align-items: center;
      padding: 4px 9px;
      color: #cbd5e1;
      font-size: 11px;
      background: rgba(148, 163, 184, 0.1);
      border: 1px solid rgba(148, 163, 184, 0.12);
      border-radius: 999px;

      :deep(.anticon) {
        color: #818cf8;
      }
    }
  }

  &__scope {
    align-self: stretch;
    padding: 14px 16px;
    background: rgba(15, 23, 42, 0.55);
    border: 1px solid rgba(148, 163, 184, 0.15);
    border-radius: 14px;
    backdrop-filter: blur(12px);

    strong {
      display: block;
      margin-top: 10px;
      color: #f1f5f9;
      font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
      font-size: 14px;
    }

    small {
      display: block;
      margin-top: 4px;
      color: #64748b;
      font-size: 10.5px;
      line-height: 1.55;
    }
  }

  &__scope-head {
    display: flex;
    align-items: center;
    gap: 7px;
    color: #a5b4fc;
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 0.12em;
    text-transform: uppercase;
  }

  &__divider {
    margin: 12px 0 8px;
    border-top: 1px dashed rgba(148, 163, 184, 0.18);
  }

  &__scope-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-top: 5px;
    color: #64748b;
    font-size: 10.5px;

    b {
      color: #cbd5e1;
      font-weight: 600;
    }
  }
}

.agent-shell {
  display: grid;
  grid-template-columns: 244px minmax(0, 1fr) 304px;
  gap: 14px;
  height: clamp(540px, calc(100vh - 340px), 690px);
  min-height: 540px;
}

.agent-panel {
  display: flex;
  flex-direction: column;
  min-width: 0;
  overflow: hidden;
  .card-surface();
}

.panel-kicker {
  display: block;
  margin-bottom: 2px;
  color: var(--text-tertiary);
  font-size: 9px;
  font-weight: 700;
  letter-spacing: 0.15em;
}

.panel-heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 16px 12px;
  border-bottom: 1px solid var(--border-color);

  h3 {
    color: var(--text-primary);
    font-size: 14px;
    font-weight: 650;
  }
}

.conversation-panel {
  min-height: 0;
}

.conversation-loading {
  display: flex;
  flex: 1;
  align-items: center;
  justify-content: center;
}

.conversation-list {
  flex: 1;
  min-height: 0;
  padding: 8px;
  overflow-y: auto;
  .custom-scrollbar();
}

.conversation-item {
  position: relative;
  display: flex;
  gap: 6px;
  align-items: flex-start;
  padding: 10px 10px 9px;
  margin-bottom: 4px;
  cursor: pointer;
  border: 1px solid transparent;
  border-radius: 10px;
  outline: none;
  transition: background-color 0.16s ease, border-color 0.16s ease;

  &:hover,
  &:focus-visible {
    background: var(--bg-hover);
  }

  &.is-active {
    background: linear-gradient(135deg, rgba(99, 102, 241, 0.12), rgba(99, 102, 241, 0.04));
    border-color: rgba(99, 102, 241, 0.22);
  }

  &__body {
    flex: 1;
    min-width: 0;
  }

  &__title {
    display: flex;
    gap: 6px;
    align-items: center;
    overflow: hidden;
    color: var(--text-primary);
    font-size: 12.5px;
    font-weight: 600;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  &__dot {
    flex: none;
    width: 5px;
    height: 5px;
    background: var(--text-tertiary);
    border-radius: 50%;
  }

  &.is-active &__dot {
    background: var(--brand-color);
    box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.12);
  }

  p {
    display: -webkit-box;
    margin-top: 4px;
    overflow: hidden;
    color: var(--text-secondary);
    font-size: 11px;
    line-height: 1.45;
    -webkit-box-orient: vertical;
    -webkit-line-clamp: 2;
  }

  small {
    display: block;
    margin-top: 5px;
    color: var(--text-tertiary);
    font-size: 9.5px;
  }

  &__delete {
    flex: none;
    margin-top: -2px;
    color: var(--text-tertiary);
    opacity: 0;
    transition: opacity 0.16s ease;

    &:hover {
      color: var(--danger-color) !important;
    }
  }

  &:hover &__delete,
  &:focus-within &__delete {
    opacity: 1;
  }
}

.conversation-empty {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 6px;
  align-items: center;
  justify-content: center;
  padding: 24px;
  text-align: center;

  :deep(.anticon) {
    margin-bottom: 4px;
    color: var(--text-tertiary);
    font-size: 24px;
  }

  p {
    color: var(--text-secondary);
    font-size: 12px;
    font-weight: 600;
  }

  span {
    color: var(--text-tertiary);
    font-size: 10.5px;
    line-height: 1.6;
  }
}

.conversation-footer {
  display: flex;
  gap: 7px;
  align-items: flex-start;
  padding: 12px 14px;
  color: var(--text-tertiary);
  font-size: 9.5px;
  line-height: 1.55;
  border-top: 1px solid var(--border-color);

  :deep(.anticon) {
    margin-top: 1px;
    color: var(--success-color);
  }
}

.chat-panel {
  min-height: 0;
  background: var(--bg-card);
}

.chat-heading {
  display: flex;
  flex: none;
  align-items: center;
  justify-content: space-between;
  padding: 13px 18px;
  border-bottom: 1px solid var(--border-color);
}

.chat-agent {
  display: flex;
  gap: 10px;
  align-items: center;
  min-width: 0;

  &__avatar {
    display: flex;
    flex: none;
    align-items: center;
    justify-content: center;
    width: 36px;
    height: 36px;
    color: #fff;
    font-size: 17px;
    background: linear-gradient(135deg, #6366f1, #8b5cf6);
    border-radius: 11px;
    box-shadow: 0 8px 18px -10px rgba(99, 102, 241, 0.8);
  }

  h3 {
    overflow: hidden;
    color: var(--text-primary);
    font-size: 13px;
    font-weight: 650;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  p {
    display: flex;
    gap: 6px;
    align-items: center;
    margin-top: 2px;
    color: var(--text-secondary);
    font-size: 10px;
  }
}

.online-dot {
  width: 5px;
  height: 5px;
  background: @success-color;
  border-radius: 50%;
}

.chat-heading__separator {
  color: var(--text-tertiary);
}

.chat-heading__right {
  display: flex;
  gap: 8px;
  align-items: center;
}

.message-list {
  position: relative;
  flex: 1;
  min-height: 0;
  padding: 18px 20px 10px;
  overflow-y: auto;
  background:
    radial-gradient(circle at 50% 0, rgba(99, 102, 241, 0.035), transparent 38%),
    var(--bg-card);
  .custom-scrollbar();
}

.stream-notice {
  display: flex;
  gap: 8px;
  align-items: flex-start;
  padding: 9px 11px;
  margin-bottom: 14px;
  color: #92400e;
  font-size: 10.5px;
  line-height: 1.55;
  background: rgba(245, 158, 11, 0.08);
  border: 1px solid rgba(245, 158, 11, 0.18);
  border-radius: 9px;

  :deep(.anticon) {
    margin-top: 2px;
    color: @warning-color;
  }
}

.welcome-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-height: 100%;
  padding: 24px 8px;
  text-align: center;

  h3 {
    margin-top: 14px;
    color: var(--text-primary);
    font-size: 18px;
    font-weight: 680;
    letter-spacing: -0.02em;
  }

  > p {
    max-width: 400px;
    margin-top: 5px;
    color: var(--text-secondary);
    font-size: 11.5px;
    line-height: 1.6;
  }
}

.welcome-orb {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  width: 52px;
  height: 52px;
  color: #fff;
  font-size: 24px;
  background: linear-gradient(135deg, #6366f1, #06b6d4);
  border-radius: 16px;
  box-shadow: 0 16px 32px -18px rgba(99, 102, 241, 0.85);

  &__ring {
    position: absolute;
    inset: -7px;
    border: 1px solid rgba(99, 102, 241, 0.2);
    border-radius: 21px;
  }
}

.prompt-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px;
  width: 100%;
  max-width: 510px;
  margin-top: 20px;
}

.prompt-card {
  display: flex;
  gap: 9px;
  align-items: flex-start;
  padding: 11px 12px;
  text-align: left;
  cursor: pointer;
  background: var(--bg-soft);
  border: 1px solid var(--border-color);
  border-radius: 11px;
  transition: border-color 0.16s ease, background-color 0.16s ease, transform 0.16s ease;

  &:hover:not(:disabled) {
    background: var(--bg-hover);
    border-color: rgba(99, 102, 241, 0.35);
    transform: translateY(-1px);
  }

  &:disabled {
    cursor: not-allowed;
    opacity: 0.65;
  }

  &__icon {
    flex: none;
    margin-top: 2px;
    color: var(--brand-color);
    font-size: 15px;
  }

  span {
    display: flex;
    flex-direction: column;
    gap: 2px;
    min-width: 0;
  }

  strong {
    color: var(--text-primary);
    font-size: 11.5px;
    font-weight: 600;
  }

  small {
    color: var(--text-tertiary);
    font-size: 10px;
    line-height: 1.45;
  }
}

.message {
  display: flex;
  gap: 9px;
  align-items: flex-start;
  margin-bottom: 16px;

  &__avatar {
    flex: none;
    padding-top: 1px;
  }

  &__body {
    min-width: 0;
    max-width: 84%;
  }

  &__meta {
    display: flex;
    gap: 8px;
    align-items: center;
    margin-bottom: 4px;
    color: var(--text-tertiary);
    font-size: 9.5px;

    span:first-child {
      color: var(--text-secondary);
      font-weight: 600;
    }
  }

  &__bubble {
    padding: 10px 13px;
    background: var(--bg-soft);
    border: 1px solid var(--border-color);
    border-radius: 4px 13px 13px;
  }

  &__content {
    color: var(--text-primary);
    font-size: 12.5px;
    line-height: 1.72;
    word-break: break-word;

    :deep(p) {
      margin: 0 0 7px;
    }

    :deep(p:last-child) {
      margin-bottom: 0;
    }

    :deep(strong) {
      color: var(--text-primary);
      font-weight: 650;
    }

    :deep(code) {
      padding: 1px 4px;
      color: #6d4aff;
      font-size: 11px;
      background: rgba(109, 74, 255, 0.08);
      border-radius: 4px;
    }

    :deep(pre) {
      max-width: 100%;
      margin: 8px 0;
      padding: 9px 10px;
      overflow: auto;
      background: #111827;
      border-radius: 7px;
    }

    :deep(pre code) {
      padding: 0;
      color: #e5e7eb;
      font-size: 10.5px;
      background: transparent;
    }

    :deep(ul), :deep(ol) {
      margin: 4px 0 8px;
      padding-left: 18px;
    }

    :deep(li) {
      margin: 2px 0;
    }

    :deep(.markdown-table) {
      max-width: 100%;
      margin: 8px 0;
      overflow-x: auto;
    }

    :deep(table) {
      width: 100%;
      border-collapse: collapse;
      font-size: 11px;
    }

    :deep(th), :deep(td) {
      padding: 5px 7px;
      text-align: left;
      border: 1px solid var(--border-color);
    }

    :deep(th) {
      color: var(--text-secondary);
      font-weight: 600;
      background: var(--bg-soft);
    }
  }

  &--user {
    flex-direction: row-reverse;

    .message__body {
      display: flex;
      flex-direction: column;
      align-items: flex-end;
    }

    .message__meta {
      flex-direction: row-reverse;
    }

    .message__bubble {
      color: #fff;
      background: linear-gradient(135deg, #6366f1, #7c3aed);
      border: none;
      border-radius: 13px 4px 13px 13px;
      box-shadow: 0 8px 20px -16px rgba(99, 102, 241, 0.9);
    }

    .message__content {
      color: #fff;
    }
  }
}

.agent-avatar {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 30px;
  height: 30px;
  color: #fff;
  font-size: 14px;
  background: linear-gradient(135deg, #6366f1, #06b6d4);
  border-radius: 9px;
}

.typing {
  display: flex;
  gap: 3px;
  align-items: center;
  min-height: 18px;
  color: var(--text-secondary);
  font-size: 11px;

  i {
    width: 4px;
    height: 4px;
    background: var(--brand-color);
    border-radius: 50%;
    animation: blink 1.2s infinite ease-in-out;

    &:nth-child(2) {
      animation-delay: 0.15s;
    }

    &:nth-child(3) {
      animation-delay: 0.3s;
    }
  }

  span {
    margin-left: 5px;
  }
}

@keyframes blink {
  0%,
  80%,
  100% {
    opacity: 0.25;
    transform: translateY(0);
  }

  40% {
    opacity: 1;
    transform: translateY(-2px);
  }
}

.tool-trace {
  padding: 11px 12px;
  margin: 4px 0 14px;
  background: rgba(99, 102, 241, 0.035);
  border: 1px dashed rgba(99, 102, 241, 0.25);
  border-radius: 10px;

  &__title {
    display: flex;
    gap: 6px;
    align-items: center;
    margin-bottom: 8px;
    color: var(--text-secondary);
    font-size: 10px;
    font-weight: 650;
    letter-spacing: 0.02em;

    :deep(.anticon) {
      color: var(--brand-color);
    }

    small {
      margin-left: auto;
      color: var(--text-tertiary);
      font-weight: 400;
    }
  }

  &__item {
    display: flex;
    gap: 8px;
    align-items: flex-start;
    padding: 5px 0;

    > small {
      margin-left: auto;
      color: var(--text-tertiary);
      font-size: 9px;
      white-space: nowrap;
    }
  }

  &__icon {
    display: flex;
    flex: none;
    align-items: center;
    justify-content: center;
    width: 18px;
    height: 18px;
    margin-top: 1px;
    font-size: 11px;
    background: var(--bg-card);
    border-radius: 6px;

    &.is-running {
      color: var(--brand-color);
    }

    &.is-success {
      color: var(--success-color);
    }

    &.is-failed {
      color: var(--danger-color);
    }

    &.is-pending_confirmation {
      color: var(--warning-color);
    }
  }

  &__body {
    flex: 1;
    min-width: 0;

    strong {
      color: var(--text-primary);
      font-size: 10.5px;
      font-weight: 600;
    }

    p {
      margin-top: 1px;
      overflow: hidden;
      color: var(--text-tertiary);
      font-size: 9.5px;
      line-height: 1.45;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
  }

  &__status {
    margin-left: 6px;
    color: var(--text-tertiary);
    font-size: 9px;
  }
}

.streaming-hint {
  display: flex;
  gap: 6px;
  align-items: center;
  padding: 5px 8px;
  margin: 0 0 10px;
  color: var(--text-tertiary);
  font-size: 9.5px;
}

.stream-error {
  display: flex;
  gap: 7px;
  align-items: flex-start;
  padding: 9px 11px;
  margin: 8px 0;
  color: #be123c;
  font-size: 10.5px;
  line-height: 1.55;
  background: rgba(244, 63, 94, 0.07);
  border: 1px solid rgba(244, 63, 94, 0.18);
  border-radius: 8px;
}

.chat-composer {
  flex: none;
  padding: 10px 14px 9px;
  background: var(--bg-card);
  border-top: 1px solid var(--border-color);
}

.chat-input {
  padding: 8px 11px !important;
  color: var(--text-primary);
  font-size: 12.5px;
  line-height: 1.65;
  background: var(--bg-soft) !important;
  border: 1px solid var(--border-color) !important;
  border-radius: 10px !important;
  box-shadow: none !important;
  resize: none;

  &:focus,
  &:hover {
    border-color: rgba(99, 102, 241, 0.45) !important;
  }

  &::placeholder {
    color: var(--text-tertiary);
  }
}

.composer-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 7px;
}

.composer-hint {
  color: var(--text-tertiary);
  font-size: 9px;

  kbd {
    padding: 1px 4px;
    font-family: inherit;
    font-size: 9px;
    background: var(--bg-soft);
    border: 1px solid var(--border-color);
    border-radius: 3px;
  }
}

.composer-actions {
  display: flex;
  gap: 7px;
  align-items: center;
}

.composer-footnote {
  display: flex;
  gap: 5px;
  align-items: center;
  margin-top: 6px;
  color: var(--text-tertiary);
  font-size: 9px;

  :deep(.anticon) {
    color: var(--success-color);
  }
}

.context-panel {
  gap: 0;
  padding: 14px;
  overflow-y: auto;
  .custom-scrollbar();
}

.context-block {
  padding-bottom: 14px;
  margin-bottom: 14px;
  border-bottom: 1px solid var(--border-color);

  &:last-of-type {
    margin-bottom: 10px;
  }
}

.context-heading {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  margin-bottom: 9px;

  h3 {
    display: flex;
    gap: 6px;
    align-items: center;
    color: var(--text-primary);
    font-size: 12px;
    font-weight: 650;

    :deep(.ant-badge) {
      line-height: 1;
    }

    :deep(.ant-badge-count) {
      min-width: 16px;
      height: 16px;
      padding: 0 5px;
      font-size: 9px;
      line-height: 16px;
      background: var(--brand-color);
      box-shadow: none;
    }
  }
}

.context-profile {
  display: flex;
  gap: 8px;
  align-items: center;
  padding: 8px;
  background: var(--bg-soft);
  border: 1px solid var(--border-color);
  border-radius: 10px;

  > div {
    display: flex;
    flex: 1;
    flex-direction: column;
    min-width: 0;
  }

  strong {
    overflow: hidden;
    color: var(--text-primary);
    font-size: 11px;
    font-weight: 650;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  span {
    color: var(--text-tertiary);
    font-size: 9.5px;
  }

  :deep(.ant-tag) {
    margin: 0;
    font-size: 8.5px;
    line-height: 16px;
  }
}

.context-list {
  margin: 8px 0 0;

  > div {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 4px 1px;
    font-size: 10px;
  }

  dt {
    color: var(--text-tertiary);
  }

  dd {
    max-width: 62%;
    overflow: hidden;
    color: var(--text-secondary);
    font-weight: 500;
    text-align: right;
    text-overflow: ellipsis;
    white-space: nowrap;

    &.is-mono {
      font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
      font-size: 9px;
    }
  }
}

.context-empty {
  display: flex;
  gap: 7px;
  align-items: flex-start;
  padding: 9px;
  color: var(--text-tertiary);
  font-size: 10px;
  line-height: 1.55;
  background: var(--bg-soft);
  border: 1px dashed var(--border-color);
  border-radius: 8px;

  :deep(.anticon) {
    margin-top: 1px;
    color: var(--brand-color);
  }
}

.context-tool-list {
  display: flex;
  flex-direction: column;
  gap: 5px;
}

.context-tool {
  display: flex;
  gap: 7px;
  align-items: center;
  font-size: 10px;

  > span {
    display: flex;
    align-items: center;
    justify-content: center;
    width: 18px;
    height: 18px;
    font-size: 10px;
    background: var(--bg-soft);
    border-radius: 5px;

    &.is-running {
      color: var(--brand-color);
    }

    &.is-success {
      color: var(--success-color);
    }

    &.is-failed {
      color: var(--danger-color);
    }

    &.is-pending_confirmation {
      color: var(--warning-color);
    }
  }

  > div {
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex: 1;
    min-width: 0;
  }

  strong {
    overflow: hidden;
    color: var(--text-secondary);
    font-size: 10px;
    font-weight: 500;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  small {
    color: var(--text-tertiary);
    font-size: 9px;
  }
}

.action-list {
  display: flex;
  flex-direction: column;
  gap: 7px;
}

.action-card {
  padding: 9px 10px;
  background: var(--bg-soft);
  border: 1px solid var(--border-color);
  border-radius: 9px;

  &.is-pending {
    border-color: rgba(245, 158, 11, 0.35);
    box-shadow: inset 3px 0 0 rgba(245, 158, 11, 0.65);
  }

  &.is-confirmed {
    border-color: rgba(16, 185, 129, 0.25);
  }

  &__head {
    display: flex;
    gap: 6px;
    align-items: flex-start;
    justify-content: space-between;

    > div {
      display: flex;
      flex-direction: column;
      min-width: 0;
    }

    strong {
      color: var(--text-primary);
      font-size: 10.5px;
      font-weight: 650;
      line-height: 1.45;
    }

    :deep(.ant-tag) {
      flex: none;
      margin: 0;
      font-size: 8.5px;
      line-height: 16px;
    }
  }

  &__type {
    color: var(--text-tertiary);
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
    font-size: 8px;
    letter-spacing: 0.01em;
    text-transform: uppercase;
  }

  &__fields {
    margin-top: 6px;

    > div {
      display: flex;
      gap: 6px;
      justify-content: space-between;
      padding: 2px 0;
      font-size: 9.5px;
      line-height: 1.45;
    }

    span {
      flex: none;
      color: var(--text-tertiary);
    }

    strong {
      overflow-wrap: anywhere;
      color: var(--text-secondary);
      font-weight: 500;
      text-align: right;
    }
  }

  &__note {
    margin-top: 6px;
    color: var(--text-tertiary);
    font-size: 9px;
    line-height: 1.55;
  }

  &__footer {
    display: flex;
    gap: 6px;
    justify-content: flex-end;
    margin-top: 8px;
  }
}

.context-boundary {
  display: flex;
  gap: 7px;
  align-items: flex-start;
  padding: 9px;
  margin-top: auto;
  color: var(--text-tertiary);
  font-size: 9px;
  line-height: 1.5;
  background: rgba(16, 185, 129, 0.045);
  border: 1px solid rgba(16, 185, 129, 0.14);
  border-radius: 8px;

  :deep(.anticon) {
    margin-top: 1px;
    color: var(--success-color);
  }

  div {
    display: flex;
    flex-direction: column;
    gap: 1px;
  }

  strong {
    color: var(--text-secondary);
    font-size: 9.5px;
    font-weight: 650;
  }
}

.context-actions-block {
  flex: 1;
}

@media (max-width: 1280px) {
  .agent-shell {
    grid-template-columns: 238px minmax(0, 1fr);
    height: auto;
    min-height: 0;
  }

  .conversation-panel,
  .chat-panel {
    height: 600px;
  }

  .context-panel {
    display: grid;
    grid-column: 1 / -1;
    grid-template-columns: 1fr 1fr 1.2fr;
    gap: 16px;
    max-height: none;

    .context-block {
      padding: 0;
      margin: 0;
      border: none;
    }

    .context-actions-block {
      grid-row: span 2;
    }

    .context-boundary {
      grid-column: 1 / -1;
      margin-top: 0;
    }
  }
}

@media (max-width: 960px) {
  .agent-hero {
    grid-template-columns: 1fr;

    &__scope {
      display: none;
    }
  }

  .agent-shell {
    grid-template-columns: 1fr;
  }

  .conversation-panel {
    height: 174px;
  }

  .conversation-list {
    display: flex;
    gap: 6px;
    overflow-x: auto;
    overflow-y: hidden;
  }

  .conversation-item {
    flex: 0 0 200px;
    margin-bottom: 0;
  }

  .conversation-footer {
    display: none;
  }

  .chat-panel {
    height: 620px;
  }

  .context-panel {
    display: flex;
    grid-column: auto;
    gap: 0;
    padding: 14px;

    .context-actions-block {
      grid-row: auto;
    }
  }
}

@media (max-width: 560px) {
  .agent-page {
    gap: 12px;
  }

  .agent-hero {
    padding: 18px;

    h2 {
      font-size: 20px;
    }

    &__chips span {
      font-size: 10px;
    }
  }

  .chat-heading {
    padding: 11px 13px;
  }

  .message-list {
    padding: 14px;
  }

  .message__body {
    max-width: 88%;
  }

  .prompt-grid {
    grid-template-columns: 1fr;
    margin-top: 14px;
  }

  .welcome-state {
    justify-content: flex-start;
    min-height: auto;
    padding-top: 18px;
  }

  .composer-hint {
    display: none;
  }
}
</style>
