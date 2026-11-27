from typing import Any, Dict

from .auth import AgentPrincipal
from .store import add_message, get_action, update_action_status
from .tools import ToolError, execute_pending_action


async def confirm_action(action_id: int, principal: AgentPrincipal, trace_id: str) -> Dict[str, Any]:
    action = await get_action(action_id, principal.id)
    if not action:
        raise ToolError("待确认动作不存在")
    if action["status"] == "confirmed":
        return action
    if action["status"] != "pending":
        raise ToolError(f"动作当前状态为 {action['status']}，不能执行")
    updated = await execute_pending_action(action_id, principal, trace_id)
    message = _success_message(updated)
    await add_message(
        updated["conversationId"],
        "assistant",
        message,
        metadata={"actionId": action_id, "actionStatus": "confirmed", "traceId": trace_id},
    )
    return updated


async def cancel_action(action_id: int, principal: AgentPrincipal) -> Dict[str, Any]:
    action = await get_action(action_id, principal.id)
    if not action:
        raise ToolError("待确认动作不存在")
    if action["status"] != "pending":
        raise ToolError(f"动作当前状态为 {action['status']}，不能取消")
    updated = await update_action_status(action_id, principal.id, "cancelled")
    await add_message(
        action["conversationId"],
        "assistant",
        f"已取消「{action['title']}」，没有写入业务数据。",
        metadata={"actionId": action_id, "actionStatus": "cancelled"},
    )
    return updated or action


def _success_message(action: Dict[str, Any]) -> str:
    result = action.get("result") or {}
    if action["type"] == "create_order":
        order_no = result.get("orderNo") or result.get("order_no") or "新订单"
        return f"已执行「{action['title']}」：订单 `{order_no}` 创建成功，操作已写入审计日志。"
    if action["type"] == "create_role":
        name = result.get("name") or action.get("title") or "新角色"
        return f"已执行「{action['title']}」：角色「{name}」创建成功，权限已同步绑定。"
    if action["type"] == "set_role_permissions":
        return f"已执行「{action['title']}」：角色权限已更新，现有成员下一次请求即生效。"
    return f"已执行「{action['title']}」。"
