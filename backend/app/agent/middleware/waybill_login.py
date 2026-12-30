"""未登录时禁止查询运单：不向模型暴露工具，也不执行查询。"""

from __future__ import annotations

import json
from collections.abc import Awaitable, Callable

from langchain.agents.middleware import AgentMiddleware, ModelRequest, ModelResponse
from langchain.agents.middleware.types import ToolCallRequest
from langchain_core.messages import ToolMessage
from langgraph.types import Command

from app.agent.context import AgentContext

WAYBILL_TOOL_NAME = "query_waybills"
NEED_LOGIN_RESULT = {
    "status": "need_login",
    "message": "请先登录后再查询运单",
    "total_count": 0,
    "current_page": 1,
    "total_page": 0,
    "items": [],
}


def _logged_in(runtime_context: object) -> bool:
    return isinstance(runtime_context, AgentContext) and runtime_context.logged_in


def _tool_name(tool: object) -> str:
    name = getattr(tool, "name", None)
    return name if isinstance(name, str) else ""


def _filter_waybill_tool(request: ModelRequest) -> ModelRequest:
    if _logged_in(request.runtime.context):
        return request
    tools = [tool for tool in request.tools if _tool_name(tool) != WAYBILL_TOOL_NAME]
    return request.override(tools=tools)


def _need_login_message(request: ToolCallRequest) -> ToolMessage:
    tool_call = request.tool_call
    return ToolMessage(
        content=json.dumps(NEED_LOGIN_RESULT, ensure_ascii=False),
        name=str(tool_call.get("name") or WAYBILL_TOOL_NAME),
        tool_call_id=str(tool_call.get("id") or ""),
    )


def _should_block_waybill_query(request: ToolCallRequest) -> bool:
    tool_name = str(request.tool_call.get("name") or "")
    if tool_name != WAYBILL_TOOL_NAME:
        return False
    runtime = request.runtime
    context = getattr(runtime, "context", None) if runtime is not None else None
    return not _logged_in(context)


class WaybillLoginMiddleware(AgentMiddleware):
    """未登录时拦截运单查询，登录校验仍由 services 再做一次。"""

    def wrap_model_call(
        self,
        request: ModelRequest,
        handler: Callable[[ModelRequest], ModelResponse],
    ) -> ModelResponse:
        return handler(_filter_waybill_tool(request))

    async def awrap_model_call(
        self,
        request: ModelRequest,
        handler: Callable[[ModelRequest], Awaitable[ModelResponse]],
    ) -> ModelResponse:
        return await handler(_filter_waybill_tool(request))

    def wrap_tool_call(
        self,
        request: ToolCallRequest,
        handler: Callable[[ToolCallRequest], ToolMessage | Command],
    ) -> ToolMessage | Command:
        if _should_block_waybill_query(request):
            return _need_login_message(request)
        return handler(request)

    async def awrap_tool_call(
        self,
        request: ToolCallRequest,
        handler: Callable[[ToolCallRequest], Awaitable[ToolMessage | Command]],
    ) -> ToolMessage | Command:
        if _should_block_waybill_query(request):
            return _need_login_message(request)
        return await handler(request)


waybill_login_guard = WaybillLoginMiddleware()
