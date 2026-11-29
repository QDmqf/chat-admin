# 智能助手接口与工具对照

本文用于对照 Vue 调用、FastAPI 路由和 Express 业务接口。路径均来自当前源码，接口前缀为 `/api/agent`。

## HTTP 接口

除健康接口外，均携带 `Authorization: Bearer <JWT>` 并通过 `agent:use` 检查。FastAPI 返回裸 JSON，Express 常规接口返回 `{code, message, data}`；普通前端请求封装兼容两种返回格式。

| 方法 | 路径 | 请求与结果 | 实现 |
| --- | --- | --- | --- |
| GET | `/health` | `{status, mode, engine}`；不探测所有依赖 | `api.health` |
| GET | `/meta` | mode、engine、model、user、当前可用 tools、repo、maxToolRounds | `api.meta` |
| GET | `/conversations` | 当前用户最近更新的会话，默认最多 50 个 | `store.list_conversations` |
| POST | `/conversations` | `{title?}`，返回新会话；当前页面不使用此接口 | `store.create_conversation` |
| GET | `/conversations/{id}` | 会话字段及 messages、actions；不存在或非本人返回 404 | `store.conversation_detail` |
| DELETE | `/conversations/{id}` | `{deleted:true}`；级联删除助手记录 | `store.delete_conversation` |
| POST | `/chat` | `{conversationId?, message}`；返回 SSE | `AgentService.stream_chat` |
| POST | `/actions/{id}/confirm` | 无业务 body；读取已保存 payload，返回更新动作 | `actions.confirm_action` |
| POST | `/actions/{id}/cancel` | 无业务 body；返回取消后动作 | `actions.cancel_action` |

确认与取消在同一动作的 MySQL 命名锁内执行。另一个请求正在处理该动作时，接口沿用现有 `ToolError` 映射返回 HTTP 400，detail 为“该操作正在处理中，请稍后刷新状态”。竞争请求不会继续写业务；确认已成功动作则返回现有结果。

`message` 长度 1 至 8000，去除首尾空白后不能为空。`conversationId` 若提供必须大于等于 1。标题最多 160 字符；默认标题在首次发消息时取消息规整后的前 32 字符，不调用模型命名。

## SSE 事件对照

网络分片和事件不是一一对应；前端缓冲到空行才解析。冒号开头为心跳，忽略；多行 `data` 合并后解 JSON。`session` 后事件数量随工具调用变化，可能直接回答而没有工具事件。

| 事件 | 主要字段 | 页面处理 |
| --- | --- | --- |
| `session` | conversationId、title、traceId、mode、created | 更新 activeId 和标题 |
| `notice` | message | 显示 mock 模式提示 |
| `thinking` | message | 显示可见分析进度摘要 |
| `tool_start` | id、name、label | 增加 running 进度项 |
| `tool_result` | id、name、status、durationMs、summary | 按 id 更新工具状态与摘要 |
| `action_preview` | action、toolCallId | 加入动作卡，关联工具进度 |
| `delta` | content | 追加到最后一条助手消息 |
| `done` | conversationId、messageId、title、content、mode；真实模式另有 engine | 覆盖最终文本，结束后刷新详情 |
| `error` | message | 显示生成错误；不等价于 HTTP 错误码 |

正常示例：

```text
event: session
data: {"conversationId": 1, "title": "查询待支付订单", "mode": "mock"}

event: tool_start
data: {"id": "mock_orders", "name": "search_orders", "label": "查询订单"}

event: delta
data: {"content": "共查询到"}
```

示例只展示部分字段和事件。SSE 响应开始前的鉴权/参数错误用 HTTP 状态表达；开始后的编排失败通过 `error` 事件表达。部分 mock 异常路径发出 `error` 后仍可能保存提示文本并发送 `done`，不能假设 error 总是流的最后事件。

## 十五个工具

工具定义、schema、权限、handler 统一在 `agent-service/app/tools.py` 的 `TOOLS` 中。以下 Express 路径省略 `/api`。字段详细要求以注册表和 handler 为准，模型可见 schema 不代替服务端实际校验。

| 工具 | 关键输入 | Express 或代码来源 | 所需权限 |
| --- | --- | --- | --- |
| `search_error_logs` | keyword、traceId、statusCode、pageSize | GET `/monitor/error-logs` | `monitor:log:list` |
| `search_operation_logs` | keyword、traceId、userId、status、pageSize | GET `/monitor/operation-logs` | `monitor:log:list` |
| `search_login_logs` | keyword、status、pageSize | GET `/monitor/login-logs` | `monitor:log:list` |
| `diagnose_trace` | traceId 必填 | 错误日志与操作日志关联查询 | `monitor:log:list` |
| `search_orders` | keyword、status、pageSize | GET `/business/orders` | `business:order:list` |
| `get_order` | orderId 必填 | GET `/business/orders/{id}` | `business:order:list` |
| `search_users` | keyword、status、roleCode、department、pageSize | GET `/system/users` | `system:user:list` |
| `get_user` | userId 必填 | GET `/system/users/{id}` | `system:user:list` |
| `list_roles` | 无必填参数 | GET `/system/roles` | `system:role:list` |
| `get_permissions` | 无必填参数 | GET `/system/permissions` | `system:role:list` |
| `search_repo_code` | query 必填、limit | GitHub 缓存关键词搜索 | `agent:use` |
| `read_repo_file` | path 必填、startLine、endLine | GitHub 缓存区间读取 | `agent:use` |
| `preview_create_order` | customer、phone、product、amount 必填；status、payMethod、channel 可选 | 只存预览；确认后 POST `/business/orders` | `business:order:add` |
| `preview_create_role` | name、code、description 必填；color、permissions 可选 | 查询角色及权限树，存预览；确认后 POST `/system/roles` | `system:role:list` |
| `preview_set_role_permissions` | roleId、permissions 必填 | 查询角色及权限树，存预览；确认后 PUT `/system/roles/{id}/permissions` | `system:role:list` |

列表查询的 pageSize 最大 20，多数工具最终仅展示最多 12 条。代码搜索工具 limit 最大 12；文件默认 120 行、最多 400 行；搜索是多关键词 OR 文本匹配，不提供语义检索保证。

订单预览要求中国大陆手机号、正金额，状态为 paid/pending/refunding/closed，支付方式和渠道为现有枚举。角色标识为 3 至 20 位、字母开头的小写字母/数字/下划线；权限码需存在于业务权限树。权限调整是全量替换，并禁止改 admin。

## 关键数据对象

| 对象 | 字段与含义 |
| --- | --- |
| `AgentConversation` | id、title、messageCount、lastMessage、createdAt、updatedAt |
| `AgentMessage` | id、role、content、metadata、createdAt；metadata 可含 traceId、mode、engine、toolRounds |
| `AgentAction` | id、conversationId、type、title、status、payload、preview、result、errorMessage、时间字段 |
| `AgentToolEvent` | 前端临时进度：id、name、label、status、durationMs、summary、actionId |

动作 payload 保存业务参数，preview 保存展示字段，result 保存正式执行结果。业务角色权限更新可能返回空 data，此时 result 可以为空。详情返回的 messages/actions 是数据库记录，工具进度是前端本轮状态，两者不能互相替代。

## 追踪 ID

前端聊天 fetch 生成 `X-Request-Id`，普通 Axios 请求也各自生成。Python 在对话元信息、工具记录和调用 Express 时使用该值，Express 截断到最多 64 字符并记录至日志。确认请求属于另一次 HTTP 请求，通常拥有新的 trace ID。

`diagnose_trace` 的输入 traceId 是被诊断请求，而 `ToolContext.trace_id` 是当前诊断调用请求。一个表示“查谁”，一个表示“谁在查”。
