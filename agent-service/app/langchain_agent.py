# 真实模型模式的编排实现，只有 effective_llm_mode=deepseek 才会实例化。
# LangChain 负责模型/工具循环；本文件把框架事件转成项目自己的 SSE，并保存工具记录和答案。
# 新手阅读配套：docs/agent/python-reading.md 与 backend-walkthrough.md。

"""LangChain execution path for the ChatAdmin agent.

The FastAPI sidecar keeps ownership of SSE, conversation persistence, permission
filtering and pending actions.  LangChain owns the model/tool loop itself:
``ChatOpenAI`` (DeepSeek-compatible) + ``create_tool_calling_agent`` +
``AgentExecutor``.  This replaces the hand-written model/tool loop for real LLM
mode while leaving the deterministic mock planner in ``llm.py`` untouched.
"""

from __future__ import annotations

import asyncio
import json
from typing import Any, AsyncGenerator, Dict, List, Optional, Tuple

from fastapi import Request
from langchain.agents import AgentExecutor, create_tool_calling_agent
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.tools import StructuredTool
from langchain_openai import ChatOpenAI

from .auth import AgentPrincipal
from .config import settings
from .express_client import UpstreamError
from .llm import build_system_prompt
from .store import add_message, add_tool_call
from .tools import ToolContext, ToolError, execute_tool, get_tool, tool_definitions


class LangChainError(Exception):
    pass


class LangChainAgent:
    """Run one chat turn through a LangChain tool-calling agent."""

    def __init__(self, model: Optional[Any] = None, tools_factory: Optional[Any] = None) -> None:
        self.model = model or ChatOpenAI(
            model=settings.deepseek_model,
            api_key=settings.deepseek_api_key,
            base_url=settings.deepseek_base_url,
            temperature=settings.llm_temperature,
            max_tokens=settings.llm_max_tokens,
            timeout=60.0,
            max_retries=2,
        )
        self.tools_factory = tools_factory

    # 真实模型对话入口。先构造提示模板和工具，再消费 AgentExecutor 的异步事件。
    # on_tool_start/end 对应页面工具进度；on_chain_end 取最终答案，保存后发送 delta/done。
    # LangChain 原生事件不会原样暴露给前端，必须在这里翻译成项目协议。
    async def stream(
        self,
        principal: AgentPrincipal,
        conversation_id: int,
        conversation_title: str,
        trace_id: str,
        message: str,
        history: List[Dict[str, Any]],
        request: Request,
    ) -> AsyncGenerator[Dict[str, str], None]:
        # 身份和会话来自服务端，而工具业务参数来自模型；两者不能混在一起让模型自行指定。
        context = ToolContext(principal=principal, conversation_id=conversation_id, trace_id=trace_id)
        tools = (
            self.tools_factory(principal, context)
            if self.tools_factory is not None
            else self._build_tools(principal, context)
        )

        # chat_history 是已保存的往轮对话；agent_scratchpad 是本轮工具调用的中间过程。
        prompt = ChatPromptTemplate.from_messages(
            [
                SystemMessage(content=build_system_prompt(principal)),
                MessagesPlaceholder("chat_history"),
                ("human", "{input}"),
                MessagesPlaceholder("agent_scratchpad"),
            ]
        )
        agent = create_tool_calling_agent(self.model, tools, prompt)
        # max_iterations 限制推理/工具迭代次数，不等同于严格限制工具调用总数。
        executor = AgentExecutor(
            agent=agent,
            tools=tools,
            max_iterations=max(1, settings.agent_max_tool_rounds),
            return_intermediate_steps=True,
            handle_parsing_errors=True,
            early_stopping_method="force",
            verbose=False,
        )

        history_messages = _history_messages(history, message)
        started_at: Dict[str, Tuple[str, Dict[str, Any], float]] = {}
        tool_rounds = 0
        final_content = ""
        last_model_content = ""

        try:
            # 将 LangChain 内部事件映射成与 mock 相同的 SSE 协议，前端无需感知框架差异。
            async for event in executor.astream_events(
                {"input": message, "chat_history": history_messages},
                version="v2",
            ):
                kind = event.get("event")
                name = event.get("name") or ""
                data = event.get("data") or {}
                run_id = str(event.get("run_id") or "")

                if kind == "on_chat_model_end":
                    output = data.get("output")
                    if isinstance(output, AIMessage):
                        content = _content_text(output.content)
                        if content and output.tool_calls:
                            yield _event("thinking", {"message": content[:800]})
                        elif content:
                            last_model_content = content
                    continue

                if kind == "on_tool_start":
                    arguments = _normalise_arguments(data.get("input"))
                    # 用同一个 run_id 将开始/结束配对，元组依次保存工具名、参数、开始时刻。
                    started_at[run_id] = (name, arguments, asyncio.get_event_loop().time())
                    yield _event(
                        "tool_start",
                        {"id": run_id, "name": name, "label": _tool_label(name)},
                    )
                    continue

                if kind == "on_tool_end":
                    started = started_at.pop(run_id, None)
                    arguments = started[1] if started else {}
                    duration_ms = int((asyncio.get_event_loop().time() - started[2]) * 1000) if started else 0
                    tool_rounds += 1
                    # _invoke 返回 JSON 包装；这里解包为页面/审计使用的结果和 success/failed。
                    result, status = _normalise_tool_output(data.get("output"))
                    try:
                        await add_tool_call(
                            conversation_id,
                            trace_id,
                            run_id,
                            name,
                            arguments,
                            result,
                            status,
                            duration_ms,
                        )
                    except Exception:  # noqa: BLE001 - a trace write must not break the answer
                        pass

                    tool = get_tool(name)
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
                            "id": run_id,
                            "name": name,
                            "status": "pending_confirmation" if is_action else status,
                            "durationMs": duration_ms,
                            "summary": _result_summary(result, status),
                        },
                    )
                    if is_action:
                        yield _event(
                            "action_preview",
                            {"action": result["action"], "toolCallId": run_id},
                        )
                    continue

                if kind == "on_chain_end" and name == "AgentExecutor":
                    output = data.get("output")
                    if isinstance(output, dict) and output.get("output") is not None:
                        final_content = _content_text(output.get("output"))
        except asyncio.CancelledError:
            raise
        except Exception as exc:  # noqa: BLE001
            yield _event("error", {"message": f"LangChain Agent 执行失败：{exc}"})
            return

        if not final_content:
            final_content = last_model_content.strip() or "我暂时没有生成有效结论，请补充更具体的现象或 trace_id。"

        message_row = await add_message(
            conversation_id,
            "assistant",
            final_content,
            metadata={"traceId": trace_id, "mode": "deepseek", "engine": "langchain", "toolRounds": tool_rounds},
        )
        # 当前未转发 on_chat_model_stream；完整回复落库后才切片输出。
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
                "title": conversation_title,
                "content": final_content,
                "mode": "deepseek",
                "engine": "langchain",
            },
        )

    # 把 TOOLS 提供的工具定义包装成 StructuredTool；每个工具的 coroutine 指向内部 _invoke。
    # _invoke 统一执行权限校验后的 handler，并将成功或失败序列化给模型阅读。
    def _build_tools(self, principal: AgentPrincipal, context: ToolContext) -> List[StructuredTool]:
        result: List[StructuredTool] = []
        # 先按权限过滤，再把自定义 Tool 包装成 LangChain 可调用的 StructuredTool。
        for definition in tool_definitions(principal):
            function = definition["function"]
            name = function["name"]
            schema = function.get("parameters") or {"type": "object", "properties": {}}

            # 默认参数绑定当前 name，避免循环闭包导致所有工具都指向最后一个名称。
            async def _invoke(_name: str = name, **kwargs: Any) -> str:
                try:
                    value = await execute_tool(_name, kwargs, context)
                    return json.dumps({"ok": True, "result": value}, ensure_ascii=False, default=str)
                except (ToolError, UpstreamError) as exc:
                    return json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False)
                except Exception as exc:  # noqa: BLE001
                    return json.dumps({"ok": False, "error": f"工具执行异常：{exc}"}, ensure_ascii=False)

            result.append(
                StructuredTool(
                    name=name,
                    description=function.get("description") or name,
                    args_schema=schema,
                    coroutine=_invoke,
                )
            )
        return result


# store 已含本轮用户输入，而模板还会单独加入 input，所以只去掉末尾重复用户消息。
# 其余历史按角色转换为 LangChain 的 HumanMessage/AIMessage，保留先前的相同提问。
def _history_messages(history: List[Dict[str, Any]], current: str) -> List[Any]:
    items = list(history)
    # orchestrator 已插入当前用户消息；input 还会再传一次，需从历史中去掉末尾重复项。
    if items and items[-1].get("role") == "user" and str(items[-1].get("content") or "") == current:
        items = items[:-1]
    result: List[Any] = []
    for item in items:
        role = item.get("role")
        content = str(item.get("content") or "")
        if not content:
            continue
        if role == "user":
            result.append(HumanMessage(content=content))
        elif role == "assistant":
            result.append(AIMessage(content=content))
    return result


# 框架输入可能已经是字典，也可能是 JSON 文本；统一转成参数字典。
def _normalise_arguments(value: Any) -> Dict[str, Any]:
    if isinstance(value, dict):
        return value
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
            return parsed if isinstance(parsed, dict) else {}
        except json.JSONDecodeError:
            return {}
    return {}


# 解开 _invoke 返回的 {ok,result/error}，形成供页面与审计使用的结果和状态。
def _normalise_tool_output(value: Any) -> Tuple[Any, str]:
    text = value.content if hasattr(value, "content") else value
    if isinstance(text, str):
        try:
            text = json.loads(text)
        except json.JSONDecodeError:
            return {"content": text[:12000]}, "success"
    if isinstance(text, dict) and text.get("ok") is False:
        return {"error": str(text.get("error") or "工具执行失败")[:1200]}, "failed"
    if isinstance(text, dict) and text.get("ok") is True:
        result = text.get("result")
        return (result if result is not None else {}), "success"
    return text, "success"


# 兼容模型输出为字符串或内容块列表，把其中可见文本合并为普通字符串。
def _content_text(value: Any) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        parts = []
        for item in value:
            if isinstance(item, dict):
                parts.append(str(item.get("text") or ""))
            else:
                parts.append(str(item))
        return "".join(parts)
    return str(value or "")


def _event(event: str, data: Dict[str, Any]) -> Dict[str, str]:
    return {"event": event, "data": json.dumps(data, ensure_ascii=False, default=str)}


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
