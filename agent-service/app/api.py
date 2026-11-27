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


router = APIRouter(prefix="/api/agent", tags=["agent"])


class ChatRequest(BaseModel):
    conversationId: Optional[int] = Field(default=None, ge=1)
    message: str = Field(min_length=1, max_length=8000)


class ConversationCreate(BaseModel):
    title: str = Field(default="新的对话", max_length=160)


@router.get("/health")
async def health() -> Dict[str, Any]:
    return {
        "status": "ok",
        "mode": settings.effective_llm_mode,
        "engine": "langchain" if settings.effective_llm_mode == "deepseek" else "mock",
    }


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


@router.post("/chat")
async def chat(
    body: ChatRequest,
    request: Request,
    principal: AgentPrincipal = Depends(get_principal),
):
    message = body.message.strip()
    if not message:
        raise HTTPException(status_code=400, detail="消息不能为空")
    generator = agent_service.stream_chat(
        principal,
        body.conversationId or 0,
        message,
        request,
    )
    return EventSourceResponse(
        generator,
        ping=15,
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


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
