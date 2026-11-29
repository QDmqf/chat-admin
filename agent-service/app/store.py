# Agent 数据存取层，只处理会话、消息、工具调用和待确认动作四类记录。
# 上层传 Python 参数，本文件拼装参数化 SQL；返回前将数据库列名转换成前端字段名。
# 不会在这里写订单/角色表，这些业务操作必须经由 Express API。
# 新手阅读配套：docs/agent/python-reading.md 与 backend-walkthrough.md。

import json
from datetime import datetime
from typing import Any, Dict, List, Optional

from .db import db, json_load


def _time(value: Any) -> str:
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M:%S")
    return str(value or "")


def _json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False)


# 数据存取层统一处理字段命名、日期和 JSON，让 API/前端不依赖 SQL 列名。
# 数据库一行记录转为 API 会话对象：user_id 不直接返回，时间/计数统一格式。
def conversation_record(row: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "id": int(row["id"]),
        "title": row.get("title") or "新的对话",
        "messageCount": int(row.get("message_count") or 0),
        "lastMessage": row.get("last_message") or "",
        "createdAt": _time(row.get("created_at")),
        "updatedAt": _time(row.get("updated_at")),
    }


# 将 SQL 行转换为消息对象；metadata 从 JSON 还原为字典，缺省为空字典。
def message_record(row: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "id": int(row["id"]),
        "role": row["role"],
        "content": row.get("content") or "",
        "metadata": json_load(row.get("metadata")) or {},
        "createdAt": _time(row.get("created_at")),
    }


# 把动作行转换为前端 AgentAction：action_type→type，error_message→errorMessage。
# payload 是执行参数，preview 是展示摘要，result 是执行结果，三者不要混用。
def action_record(row: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "id": int(row["id"]),
        "conversationId": int(row["conversation_id"]),
        "type": row["action_type"],
        "title": row.get("title") or "",
        "status": row["status"],
        "payload": json_load(row.get("payload")) or {},
        "preview": json_load(row.get("preview")) or {},
        "result": json_load(row.get("result")),
        "errorMessage": row.get("error_message") or "",
        "createdAt": _time(row.get("created_at")),
        "confirmedAt": _time(row.get("confirmed_at")) if row.get("confirmed_at") else "",
        "executedAt": _time(row.get("executed_at")) if row.get("executed_at") else "",
    }


# 写入当前用户与标题，然后按新增 ID 读取完整会话；返回值不是只有一个 ID。
async def create_conversation(user_id: int, title: str = "新的对话") -> Dict[str, Any]:
    result = await db.execute(
        "INSERT INTO agent_conversations (user_id, title) VALUES (%s, %s)",
        (user_id, title[:160] or "新的对话"),
    )
    conversation = await get_conversation(int(result["lastrowid"]), user_id)
    assert conversation is not None
    return conversation


# 按用户筛选会话，按最近更新时间排序；子查询补齐消息数和最后一条文本。
async def list_conversations(user_id: int, limit: int = 50) -> List[Dict[str, Any]]:
    rows = await db.fetchall(
        """
        SELECT c.*,
               (SELECT COUNT(*) FROM agent_messages m WHERE m.conversation_id = c.id) AS message_count,
               (SELECT m.content FROM agent_messages m
                 WHERE m.conversation_id = c.id
                 ORDER BY m.id DESC LIMIT 1) AS last_message
          FROM agent_conversations c
         WHERE c.user_id = %s
         ORDER BY c.updated_at DESC, c.id DESC
         LIMIT %s
        """,
        (user_id, limit),
    )
    return [conversation_record(row) for row in rows]


# 所有外部会话 ID 都应先通过 user_id 归属校验，再访问消息等子记录。
async def get_conversation(conversation_id: int, user_id: int) -> Optional[Dict[str, Any]]:
    row = await db.fetchone(
        "SELECT * FROM agent_conversations WHERE id = %s AND user_id = %s LIMIT 1",
        (conversation_id, user_id),
    )
    if not row:
        return None
    count = await db.fetchone(
        "SELECT COUNT(*) AS message_count FROM agent_messages WHERE conversation_id = %s",
        (conversation_id,),
    )
    row["message_count"] = int((count or {}).get("message_count") or 0)
    return conversation_record(row)


async def touch_conversation(conversation_id: int) -> None:
    await db.execute(
        "UPDATE agent_conversations SET updated_at = NOW() WHERE id = %s",
        (conversation_id,),
    )


async def update_conversation_title(conversation_id: int, title: str) -> None:
    await db.execute(
        "UPDATE agent_conversations SET title = %s, updated_at = NOW() WHERE id = %s",
        (title.strip()[:160] or "新的对话", conversation_id),
    )


# 仅当标题还是空或默认值时，用消息前 32 个字符生成标题；不会请求模型命名。
async def ensure_title_from_message(conversation: Dict[str, Any], message: str) -> Dict[str, Any]:
    if conversation["title"] not in ("", "新的对话"):
        return conversation
    title = " ".join(message.split())[:32]
    if title:
        await update_conversation_title(int(conversation["id"]), title)
        conversation["title"] = title
    return conversation


# 先 INSERT 消息，再读回新增记录，并更新时间让会话列表排序及时变化。
# metadata 可以保存 traceId、模式等附加信息，不作为正文显示。
async def add_message(
    conversation_id: int,
    role: str,
    content: str,
    metadata: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    result = await db.execute(
        """
        INSERT INTO agent_messages (conversation_id, role, content, metadata)
        VALUES (%s, %s, %s, %s)
        """,
        (conversation_id, role, content, _json(metadata) if metadata is not None else None),
    )
    row = await db.fetchone("SELECT * FROM agent_messages WHERE id = %s LIMIT 1", (result["lastrowid"],))
    await touch_conversation(conversation_id)
    return message_record(row or {})


# recent=True 用于模型：倒序截最近 N 条后反转成时间顺序，包含当前用户消息。
# recent 默认 False，保留详情接口原有的最早 N 条读取方式；两个用途不要混淆。
async def list_messages(
    conversation_id: int,
    limit: int = 100,
    *,
    recent: bool = False,
) -> List[Dict[str, Any]]:
    # 模型上下文先倒序取最近 N 条，再恢复时间顺序，确保包含刚落库的当前问题。
    # 默认仍按正序取数，保持会话详情接口原有的读取范围不变。
    direction = "DESC" if recent else "ASC"
    rows = await db.fetchall(
        f"""
        SELECT * FROM agent_messages
         WHERE conversation_id = %s
         ORDER BY id {direction}
         LIMIT %s
        """,
        (conversation_id, limit),
    )
    # SQL 的 DESC 解决“取哪 N 条”；reverse 解决“按什么顺序送给模型”，两步缺一不可。
    if recent:
        rows.reverse()
    return [message_record(row) for row in rows]


# 工具审计单独存表；对话详情当前只返回 messages/actions，不返回这些原始记录。
# 保存工具名称、输入、输出、耗时和追踪 ID，便于定位某一步为什么失败。
# 它与用户可见的消息是两张表；刷新详情当前不会返回这份工具时间线。
async def add_tool_call(
    conversation_id: int,
    trace_id: str,
    tool_call_id: str,
    name: str,
    arguments: Any,
    result: Any,
    status: str,
    duration_ms: int,
) -> None:
    arguments_text = _json(arguments)
    result_text = _json(result)
    if len(result_text) > 500_000:
        result_text = result_text[:500_000] + "...[truncated]"
    await db.execute(
        """
        INSERT INTO agent_tool_calls
          (conversation_id, trace_id, tool_call_id, name, arguments, result, status, duration_ms)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """,
        (
            conversation_id,
            trace_id[:64],
            tool_call_id[:64],
            name[:64],
            arguments_text,
            result_text,
            status[:16],
            max(0, int(duration_ms)),
        ),
    )


# 只向待确认动作表写 payload/preview，默认状态由表结构设为 pending。
# 这里的 INSERT 不是创建订单；会话 ID 和 user_id 用于后续找回和校验归属。
async def create_action(
    conversation_id: int,
    user_id: int,
    action_type: str,
    title: str,
    payload: Dict[str, Any],
    preview: Dict[str, Any],
) -> Dict[str, Any]:
    result = await db.execute(
        """
        INSERT INTO agent_pending_actions
          (conversation_id, user_id, action_type, title, payload, preview)
        VALUES (%s, %s, %s, %s, %s, %s)
        """,
        (
            conversation_id,
            user_id,
            action_type[:32],
            title[:160],
            _json(payload),
            _json(preview),
        ),
    )
    action = await get_action(int(result["lastrowid"]), user_id)
    assert action is not None
    return action


# 同时按动作 ID 与用户 ID 查询，防止只改 URL 就操作别人的动作。
async def get_action(action_id: int, user_id: int) -> Optional[Dict[str, Any]]:
    row = await db.fetchone(
        "SELECT * FROM agent_pending_actions WHERE id = %s AND user_id = %s LIMIT 1",
        (action_id, user_id),
    )
    return action_record(row) if row else None


async def list_actions(
    conversation_id: int,
    user_id: int,
    limit: int = 50,
) -> List[Dict[str, Any]]:
    rows = await db.fetchall(
        """
        SELECT * FROM agent_pending_actions
         WHERE conversation_id = %s AND user_id = %s
         ORDER BY id ASC
         LIMIT %s
        """,
        (conversation_id, user_id, limit),
    )
    return [action_record(row) for row in rows]


# 状态更新按 ID/用户过滤；确认与取消调用方必须持有同一动作的共享锁。
# 按 confirmed/failed/其他状态分支写入结果、错误与时间，再读回完整动作。
# 它自己不获取共享锁；确认与取消流程的调用方必须先持锁。
async def update_action_status(
    action_id: int,
    user_id: int,
    status: str,
    result: Any = None,
    error_message: str = "",
) -> Optional[Dict[str, Any]]:
    if status == "confirmed":
        await db.execute(
            """
            UPDATE agent_pending_actions
               SET status = %s, result = %s, error_message = '', confirmed_at = NOW(), executed_at = NOW()
             WHERE id = %s AND user_id = %s
            """,
            (status, _json(result) if result is not None else None, action_id, user_id),
        )
    elif status == "failed":
        await db.execute(
            """
            UPDATE agent_pending_actions
               SET status = %s, error_message = %s, executed_at = NOW()
             WHERE id = %s AND user_id = %s
            """,
            (status, error_message[:500], action_id, user_id),
        )
    else:
        await db.execute(
            "UPDATE agent_pending_actions SET status = %s WHERE id = %s AND user_id = %s",
            (status, action_id, user_id),
        )
    return await get_action(action_id, user_id)


# SQL 外键级联删除消息、工具记录和动作；已在 Express 执行的业务数据不受影响。
async def delete_conversation(conversation_id: int, user_id: int) -> bool:
    result = await db.execute(
        "DELETE FROM agent_conversations WHERE id = %s AND user_id = %s",
        (conversation_id, user_id),
    )
    return bool(result["rowcount"])


# 先验证会话归属，成功后才拼接消息与动作；不存在时返回 None 供路由映射 404。
async def conversation_detail(conversation_id: int, user_id: int) -> Optional[Dict[str, Any]]:
    conversation = await get_conversation(conversation_id, user_id)
    if not conversation:
        return None
    conversation["messages"] = await list_messages(conversation_id)
    conversation["actions"] = await list_actions(conversation_id, user_id)
    return conversation
