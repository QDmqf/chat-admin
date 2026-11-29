# 人工确认与取消的流程层，入口来自 api.py 的两个动作接口。
# 共享锁覆盖状态读取、业务调用、状态保存和提示消息；同一动作同一时刻只允许一个请求处理。
# 新手阅读配套：docs/agent/python-reading.md 与 backend-walkthrough.md。

from contextlib import asynccontextmanager
from typing import Any, AsyncIterator, Dict

from .auth import AgentPrincipal
from .db import db
from .store import add_message, get_action, update_action_status
from .tools import ToolError, execute_pending_action


# 这是异步上下文管理器，用在 async with 中。
# yield 前获取共享锁，yield 处允许 with 内的业务代码运行，离开 with 后由底层释放。
# 锁失败就抛 ToolError，调用方不会继续执行确认或取消。
@asynccontextmanager
async def _action_lock(action_id: int, user_id: int) -> AsyncIterator[None]:
    # 确认和取消必须使用同一锁键，并在锁内重读动作状态，防止读到旧的 pending。
    async with db.named_lock(f"agent:action:{user_id}:{action_id}") as acquired:
        if not acquired:
            raise ToolError("该操作正在处理中，请稍后刷新状态")
        yield


# 确认流程在共享锁内完成：检查归属和 pending → 调业务接口 → 标记 confirmed → 保存结果消息。
# 输入：动作 ID、当前用户、这次请求的追踪 ID。返回：执行后的动作字典。
# 动作参数从数据库读取；锁内若已 confirmed 就直接返回，不再次发业务请求。
# 只有 pending 会继续执行，成功后记录一条助手结果消息，供刷新会话后查看。
async def confirm_action(action_id: int, principal: AgentPrincipal, trace_id: str) -> Dict[str, Any]:
    async with _action_lock(action_id, principal.id):
        action = await get_action(action_id, principal.id)
        if not action:
            raise ToolError("待确认动作不存在")
        # 锁内发现已成功时直接返回，避免重复写业务或重复添加成功消息。
        if action["status"] == "confirmed":
            return action
        if action["status"] != "pending":
            raise ToolError(f"动作当前状态为 {action['status']}，不能执行")
        # await 期间可能等待 Express 网络请求；锁必须一直覆盖到结果和状态保存完成。
        updated = await execute_pending_action(action_id, principal, trace_id)
        message = _success_message(updated)
        await add_message(
            updated["conversationId"],
            "assistant",
            message,
            metadata={"actionId": action_id, "actionStatus": "confirmed", "traceId": trace_id},
        )
        return updated


# 取消只更新 Agent 动作并记录会话消息；不会调用 Express，也不撤销已执行的业务。
# 输入：动作 ID、当前用户。返回：状态为 cancelled 的动作。
# 先核验归属与 pending，再更新 Agent 表和追加取消提示，不会向 Express 发业务写请求。
async def cancel_action(action_id: int, principal: AgentPrincipal) -> Dict[str, Any]:
    async with _action_lock(action_id, principal.id):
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


# 把机器可读的动作结果转换成用户可读文字；不会在这里执行任何业务操作。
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
