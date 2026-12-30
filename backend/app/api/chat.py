"""聊天流式接口：SSE 推送 token / reasoning / tool / error / done 事件。"""

import json
import logging
from collections.abc import AsyncIterator
from typing import Any

from fastapi import APIRouter, HTTPException
from langgraph.graph.state import CompiledStateGraph
from sse_starlette.sse import EventSourceResponse

from app.agent.graph import MissingApiKeyError, get_agent
from app.agent.streaming import ChatTurn, stream_chat, stream_waybill_keyword_query
from app.api.schemas import ChatRequest
from app.services.waybill import contains_waybill_keyword

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/chat", tags=["chat"])


def _event(name: str, payload: dict[str, Any]) -> dict[str, str]:
    return {"event": name, "data": json.dumps(payload, ensure_ascii=False)}


def _sse_payload(event_type: str, content: str, payload: dict[str, Any]) -> dict[str, Any]:
    if event_type == "tool":
        return payload
    return {"content": content}


async def _chat_events(
    agent: CompiledStateGraph, request: ChatRequest
) -> AsyncIterator[dict[str, str]]:
    turns = [ChatTurn(role=m.role, content=m.content) for m in request.messages]
    try:
        async for event in stream_chat(agent, turns, request.thread_id):
            yield _event(event.type, _sse_payload(event.type, event.content, event.payload))
    except Exception:
        logger.exception("chat stream failed")
        yield _event("error", {"message": "模型调用失败，请检查网络和模型配置后重试"})
        return
    yield _event("done", {})


async def _waybill_keyword_events(user_question: str) -> AsyncIterator[dict[str, str]]:
    try:
        async for event in stream_waybill_keyword_query(user_question):
            yield _event(event.type, _sse_payload(event.type, event.content, event.payload))
    except Exception:
        logger.exception("waybill keyword query failed")
        yield _event("error", {"message": "运单查询失败，请稍后重试"})
        return
    yield _event("done", {})


@router.post(
    "/stream",
    response_class=EventSourceResponse,
    responses={200: {"content": {"text/event-stream": {}}}},
)
async def chat_stream(request: ChatRequest) -> EventSourceResponse:
    if contains_waybill_keyword(request.messages[-1].content):
        return EventSourceResponse(_waybill_keyword_events(request.messages[-1].content))
    try:
        agent = get_agent()
    except MissingApiKeyError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return EventSourceResponse(_chat_events(agent, request))
