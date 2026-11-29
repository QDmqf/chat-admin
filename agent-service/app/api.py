# 对外 HTTP 接口层，类似 Express 的 router 文件。
# 普通接口 return 字典/列表，由 FastAPI 转成 JSON；chat 返回持续发送事件的 SSE 响应。
# 本文件只负责收参数、取得身份、调用业务函数，不直接决定模型如何选工具。
# 新手阅读配套：docs/agent/python-reading.md 与 backend-walkthrough.md。

from typing import Any, Dict, List, Optional
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sse_starlette.sse import EventSourceResponse

from .actions import cancel_action, confirm_action
from .auth import AgentPrincipal, get_principal
from .config import settings
from .orchestrator import agent_service
from .store import (
    conversation_detail,
    create_conversation,
    delete_conversation,
    list_conversations,
)
from .tools import TOOLS, ToolError, tool_definitions


# HTTP 接口层：校验请求、注入身份、映射异常；具体编排交给 orchestrator。
router = APIRouter(prefix="/api/agent", tags=["agent"])


# 请求体的数据模型，类似 TypeScript interface 加运行时校验。
# conversationId 可以缺省；Field(ge=1) 限制已传入 ID 必须大于等于 1。
# message 必须是 1 到 8000 字符；空白消息还会在 chat 中进一步检查。
class ChatRequest(BaseModel):
    conversationId: Optional[int] = Field(default=None, ge=1)
    message: str = Field(min_length=1, max_length=8000)


# 显式创建会话的请求结构。缺省标题为“新的对话”；当前页面通常首次发消息时自动建会话。
class ConversationCreate(BaseModel):
    title: str = Field(default="新的对话", max_length=160)


# 健康接口不鉴权，返回运行模式；此处理函数本身不探测 Express 或数据库连通性。
@router.get("/health")
async def health() -> Dict[str, Any]:
    return {
        "status": "ok",
        "mode": settings.effective_llm_mode,
        "engine": "langchain" if settings.effective_llm_mode == "deepseek" else "mock",
    }


# 输入：Depends 提供的当前用户。输出：模式、模型、用户、可用工具及仓库信息。
# 先过滤工具权限，再只返回名称和描述，供页面状态区展示；这里不执行工具。
@router.get("/meta")
async def meta(principal: AgentPrincipal = Depends(get_principal)) -> Dict[str, Any]:
    tools = tool_definitions(principal)
    return {
        "mode": settings.effective_llm_mode,
        "engine": "langchain" if settings.effective_llm_mode == "deepseek" else "mock",
        "model": settings.deepseek_model if settings.effective_llm_mode == "deepseek" else "mock",
        "user": {"id": principal.id, "name": principal.display_name, "username": principal.username},
        "tools": [
            {
                "name": item["function"]["name"],
                "description": item["function"]["description"],
            }
            for item in tools
        ],
        "repo": settings.github_repo_url,
        "maxToolRounds": settings.agent_max_tool_rounds,
    }


# 只查询 principal.id 对应账号的最近会话，不接收任意用户 ID 供客户端选择。
@router.get("/conversations")
async def conversations(
    principal: AgentPrincipal = Depends(get_principal),
) -> List[Dict[str, Any]]:
    return await list_conversations(principal.id)


@router.post("/conversations")
async def new_conversation(
    body: ConversationCreate,
    principal: AgentPrincipal = Depends(get_principal),
) -> Dict[str, Any]:
    return await create_conversation(principal.id, body.title)


# 路径中的数字会传入 conversation_id；读取详情前在 store 中同时校验用户归属。
# 找不到和无权访问都返回 404，成功返回会话字段、messages 和 actions。
@router.get("/conversations/{conversation_id}")
async def conversation(
    conversation_id: int,
    principal: AgentPrincipal = Depends(get_principal),
) -> Dict[str, Any]:
    detail = await conversation_detail(conversation_id, principal.id)
    if not detail:
        raise HTTPException(status_code=404, detail="会话不存在或无权访问")
    return detail


@router.delete("/conversations/{conversation_id}")
async def remove_conversation(
    conversation_id: int,
    principal: AgentPrincipal = Depends(get_principal),
) -> Dict[str, Any]:
    deleted = await delete_conversation(conversation_id, principal.id)
    if not deleted:
        raise HTTPException(status_code=404, detail="会话不存在或无权访问")
    return {"deleted": True}


# 普通接口返回 JSON，只有聊天接口返回 SSE；流开始后的失败通过 error 事件传递。
# 输入：JSON 请求体、HTTP 请求对象和当前用户。
# 调用 stream_chat 得到异步生成器，交给 EventSourceResponse 边迭代边向前端发送事件。
# 此处拿到 generator 不等于已经生成完答案；生成器中的代码在响应消费它时继续运行。
@router.post("/chat")
async def chat(
    body: ChatRequest,
    request: Request,
    principal: AgentPrincipal = Depends(get_principal),
):
    message = body.message.strip()
    if not message:
        raise HTTPException(status_code=400, detail="消息不能为空")
    # 未传会话 ID 时 body.conversationId 为 None，or 0 将它转为编排器约定的新建标记。
    generator = agent_service.stream_chat(
        principal,
        body.conversationId or 0,
        message,
        request,
    )
    # 15 秒心跳保活；关闭代理缓冲，让工具进度及时到达浏览器。
    return EventSourceResponse(
        generator,
        ping=15,
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


# 每次确认单独经过 get_principal，避免沿用生成预览时已经过期的权限快照。
# 路径参数 action_id 标识已保存的动作，不是订单 ID。
# 成功返回动作对象；ToolError 被翻译成 HTTP 400，detail 是给页面展示的错误文字。
@router.post("/actions/{action_id}/confirm")
async def confirm(
    action_id: int,
    request: Request,
    principal: AgentPrincipal = Depends(get_principal),
) -> Dict[str, Any]:
    trace_id = request.headers.get("X-Request-Id", "") or str(uuid4())
    try:
        return await confirm_action(action_id, principal, trace_id)
    except ToolError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


# 取消只需要动作 ID 和当前身份。内部会与确认使用同一把锁，不读取新的业务参数。
@router.post("/actions/{action_id}/cancel")
async def cancel(
    action_id: int,
    principal: AgentPrincipal = Depends(get_principal),
) -> Dict[str, Any]:
    try:
        return await cancel_action(action_id, principal)
    except ToolError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


# Keep the permission map importable for diagnostics and future route-level checks.
TOOL_COUNT = len(TOOLS)
