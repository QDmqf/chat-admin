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


def conversation_record(row: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "id": int(row["id"]),
        "title": row.get("title") or "新的对话",
        "messageCount": int(row.get("message_count") or 0),
        "lastMessage": row.get("last_message") or "",
        "createdAt": _time(row.get("created_at")),
        "updatedAt": _time(row.get("updated_at")),
    }


def message_record(row: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "id": int(row["id"]),
        "role": row["role"],
        "content": row.get("content") or "",
        "metadata": json_load(row.get("metadata")) or {},
        "createdAt": _time(row.get("created_at")),
    }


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


async def create_conversation(user_id: int, title: str = "新的对话") -> Dict[str, Any]:
    result = await db.execute(
        "INSERT INTO agent_conversations (user_id, title) VALUES (%s, %s)",
        (user_id, title[:160] or "新的对话"),
    )
    conversation = await get_conversation(int(result["lastrowid"]), user_id)
    assert conversation is not None
    return conversation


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


async def ensure_title_from_message(conversation: Dict[str, Any], message: str) -> Dict[str, Any]:
    if conversation["title"] not in ("", "新的对话"):
        return conversation
    title = " ".join(message.split())[:32]
    if title:
        await update_conversation_title(int(conversation["id"]), title)
        conversation["title"] = title
    return conversation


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


async def list_messages(conversation_id: int, limit: int = 100) -> List[Dict[str, Any]]:
    rows = await db.fetchall(
        """
        SELECT * FROM agent_messages
         WHERE conversation_id = %s
         ORDER BY id ASC
         LIMIT %s
        """,
        (conversation_id, limit),
    )
    return [message_record(row) for row in rows]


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


async def delete_conversation(conversation_id: int, user_id: int) -> bool:
    result = await db.execute(
        "DELETE FROM agent_conversations WHERE id = %s AND user_id = %s",
        (conversation_id, user_id),
    )
    return bool(result["rowcount"])


async def conversation_detail(conversation_id: int, user_id: int) -> Optional[Dict[str, Any]]:
    conversation = await get_conversation(conversation_id, user_id)
    if not conversation:
        return None
    conversation["messages"] = await list_messages(conversation_id)
    conversation["actions"] = await list_actions(conversation_id, user_id)
    return conversation
