import asyncio
import json
from typing import Any, AsyncGenerator, Dict, List, Set
from uuid import uuid4

from fastapi import Request

from .auth import AgentPrincipal
from .config import settings
from .express_client import UpstreamError
from .langchain_agent import LangChainAgent
from .llm import LLMClient, LLMError, build_system_prompt
from .store import add_message, add_tool_call, create_conversation, ensure_title_from_message, get_conversation, list_messages
from .tools import ToolContext, ToolError, execute_tool, get_tool, tool_definitions


class ConversationBusy(Exception):
    pass


class AgentService:
    def __init__(self) -> None:
        self.llm = LLMClient()
        self.langchain = LangChainAgent() if self.llm.mode == "deepseek" else None
        self.active: Set[int] = set()

    async def stream_chat(
        self,
        principal: AgentPrincipal,
        conversation_id: int,
        message: str,
        request: Request,
    ) -> AsyncGenerator[Dict[str, Any], None]:
        created_here = False
        if conversation_id:
            conversation = await get_conversation(conversation_id, principal.id)
            if not conversation:
                yield _event("error", {"message": "会话不存在或无权访问"})
                return
        else:
            conversation = await create_conversation(principal.id)
            conversation_id = int(conversation["id"])
            created_here = True

        if conversation_id in self.active:
            yield _event("error", {"message": "当前会话正在生成回复，请稍后再试"})
            return

        self.active.add(conversation_id)
        trace_id = request.headers.get("X-Request-Id", "") or str(uuid4())
        try:
            conversation = await get_conversation(conversation_id, principal.id)
            if not conversation:
                yield _event("error", {"message": "会话不存在或无权访问"})
                return
            await add_message(conversation_id, "user", message, metadata={"traceId": trace_id})
            conversation = await ensure_title_from_message(conversation, message)
            yield _event(
                "session",
                {
                    "conversationId": conversation_id,
                    "title": conversation["title"],
                    "traceId": trace_id,
                    "mode": self.llm.mode,
                    "created": created_here,
                },
            )
            if self.llm.mode == "mock":
                yield _event(
                    "notice",
                    {
                        "message": "未配置 DEEPSEEK_API_KEY，当前为本地演示模式；查询与写操作预览仍会真实调用 Express。",
                    },
                )

            history = await list_messages(conversation_id, limit=settings.max_history_messages)
            if self.langchain is not None:
                async for event in self.langchain.stream(
                    principal,
                    conversation_id,
                    str(conversation["title"]),
                    trace_id,
                    message,
                    history,
                    request,
                ):
                    yield event
                return

            messages: List[Dict[str, Any]] = [
                {"role": "system", "content": build_system_prompt(principal)}
            ]
            for item in history:
                if item["role"] in ("user", "assistant") and item["content"]:
                    messages.append({"role": item["role"], "content": item["content"]})

            tools = tool_definitions(principal)
            final_content = ""
            tool_rounds = 0
            for _ in range(max(1, settings.agent_max_tool_rounds)):
                try:
                    completion = await self.llm.complete(messages, tools)
                except LLMError as exc:
                    final_content = f"智能模型暂时不可用：{exc}"
                    yield _event("error", {"message": final_content})
                    break

                if not completion.tool_calls:
                    final_content = completion.content.strip() or "已完成处理。"
                    break

                tool_rounds += 1
                if completion.content.strip():
                    yield _event("thinking", {"message": completion.content.strip()[:800]})
                call_payloads = []
                for call in completion.tool_calls:
                    call_payloads.append(
                        {
                            "id": call.id,
                            "type": "function",
                            "function": {"name": call.name, "arguments": call.arguments or "{}"},
                        }
                    )
                messages.append(
                    {
                        "role": "assistant",
                        "content": completion.content or None,
                        "tool_calls": call_payloads,
                    }
                )

                for call in completion.tool_calls:
                    yield _event("tool_start", {"id": call.id, "name": call.name, "label": _tool_label(call.name)})
                    started = asyncio.get_event_loop().time()
                    status = "success"
                    arguments: Dict[str, Any] = {}
                    try:
                        parsed = json.loads(call.arguments or "{}")
                        if not isinstance(parsed, dict):
                            raise ToolError("工具参数必须是 JSON 对象")
                        arguments = parsed
                        result = await execute_tool(
                            call.name,
                            arguments,
                            ToolContext(principal=principal, conversation_id=conversation_id, trace_id=trace_id),
                        )
                    except (ToolError, UpstreamError) as exc:
                        status = "failed"
                        result = {"error": str(exc)}
                    except Exception as exc:  # noqa: BLE001
                        status = "failed"
                        result = {"error": f"工具执行异常：{exc}"}
                    duration_ms = int((asyncio.get_event_loop().time() - started) * 1000)
                    await add_tool_call(
                        conversation_id,
                        trace_id,
                        call.id,
                        call.name,
                        arguments,
                        result,
                        status,
                        duration_ms,
                    )
                    tool = get_tool(call.name)
                    is_action = (
                        status == "success"
                        and tool is not None
                        and tool.kind == "write"
                        and isinstance(result, dict)
                        and result.get("status") == "pending_confirmation"
                    )
                    yield _event(
                        "tool_result",
                        {
                            "id": call.id,
                            "name": call.name,
                            "status": "pending_confirmation" if is_action else status,
                            "durationMs": duration_ms,
                            "summary": _result_summary(result, status),
                        },
                    )
                    messages.append(
                        {
                            "role": "tool",
                            "tool_call_id": call.id,
                            "content": _json_limit(result),
                        }
                    )
                    if is_action:
                        yield _event("action_preview", {"action": result["action"], "toolCallId": call.id})

                if tool_rounds >= settings.agent_max_tool_rounds:
                    final_content = "已达到单轮工具调用上限。请补充更具体的信息，或继续追问以完成分析。"
                    break

            if not final_content:
                final_content = "我暂时没有生成有效结论，请补充更具体的现象或 trace_id。"
            message_row = await add_message(
                conversation_id,
                "assistant",
                final_content,
                metadata={"traceId": trace_id, "mode": self.llm.mode, "toolRounds": tool_rounds},
            )
            for chunk in _chunks(final_content):
                if await request.is_disconnected():
                    break
                yield _event("delta", {"content": chunk})
                await asyncio.sleep(0.012)
            yield _event(
                "done",
                {
                    "conversationId": conversation_id,
                    "messageId": message_row.get("id"),
                    "title": conversation["title"],
                    "content": final_content,
                    "mode": self.llm.mode,
                },
            )
        except asyncio.CancelledError:
            raise
        except Exception as exc:  # noqa: BLE001
            yield _event("error", {"message": f"生成回复失败：{exc}"})
        finally:
            self.active.discard(conversation_id)


def _event(event: str, data: Dict[str, Any]) -> Dict[str, str]:
    return {"event": event, "data": json.dumps(data, ensure_ascii=False, default=str)}


def _json_limit(value: Any, limit: int = 18000) -> str:
    text = json.dumps(value, ensure_ascii=False, default=str)
    return text if len(text) <= limit else text[:limit] + "...[truncated]"


def _tool_label(name: str) -> str:
    labels = {
        "search_error_logs": "查询错误日志",
        "search_operation_logs": "查询操作日志",
        "search_login_logs": "查询登录日志",
        "diagnose_trace": "关联 trace_id",
        "search_orders": "查询订单",
        "get_order": "读取订单详情",
        "search_users": "查询用户",
        "get_user": "读取用户详情",
        "list_roles": "查询角色权限",
        "get_permissions": "读取权限树",
        "search_repo_code": "检索远程仓库",
        "read_repo_file": "阅读远程代码",
        "preview_create_order": "生成订单预览",
        "preview_create_role": "生成角色预览",
        "preview_set_role_permissions": "生成权限调整预览",
    }
    return labels.get(name, name)


def _result_summary(result: Any, status: str) -> str:
    if status == "failed":
        return str((result or {}).get("error") or "执行失败")[:300]
    if not isinstance(result, dict):
        return "已完成"
    if result.get("status") == "pending_confirmation":
        return "已生成待确认操作，尚未写入业务数据"
    if "total" in result:
        return f"共 {result.get('total')} 条记录"
    if "traceId" in result:
        return f"trace_id {result.get('traceId')} 已关联查询"
    if "matches" in result:
        return f"命中 {len(result.get('matches') or [])} 处代码"
    if "path" in result and "content" in result:
        return f"已读取 {result.get('path')} 第 {result.get('startLine')}-{result.get('endLine')} 行"
    return "已完成"


def _chunks(text: str, size: int = 14) -> List[str]:
    if not text:
        return [""]
    chunks = []
    index = 0
    while index < len(text):
        cut = min(len(text), index + size)
        newline = text.find("\n", index, cut + 1)
        if newline != -1:
            cut = newline + 1
        chunks.append(text[index:cut])
        index = cut
    return chunks


agent_service = AgentService()
