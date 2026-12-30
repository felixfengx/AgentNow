"""把 Agent 的流式输出转换成前端可消费的事件。"""

import json
from collections.abc import AsyncIterator, Sequence
from dataclasses import dataclass, field
from typing import Any, Literal

from langchain_core.messages import (
    AIMessage,
    AIMessageChunk,
    BaseMessage,
    HumanMessage,
    ToolMessage,
)
from langgraph.graph.state import CompiledStateGraph

from app.services.waybill import WaybillQueryResult, query_waybills

ChatRole = Literal["user", "assistant"]
StreamEventType = Literal["token", "reasoning", "tool"]


@dataclass(frozen=True)
class ChatTurn:
    role: ChatRole
    content: str


@dataclass(frozen=True)
class StreamEvent:
    type: StreamEventType
    content: str = ""
    payload: dict[str, Any] = field(default_factory=dict)


def to_langchain_messages(turns: Sequence[ChatTurn]) -> list[BaseMessage]:
    messages: list[BaseMessage] = []
    for turn in turns:
        if not turn.content:
            continue
        if turn.role == "user":
            messages.append(HumanMessage(content=turn.content))
        else:
            messages.append(AIMessage(content=turn.content))
    return messages


def _reasoning_delta(chunk: AIMessageChunk) -> str:
    reasoning = chunk.additional_kwargs.get("reasoning_content")
    if isinstance(reasoning, str) and reasoning:
        return reasoning
    if isinstance(chunk.content, list):
        return "".join(
            str(block.get("reasoning") or "")
            for block in chunk.content
            if isinstance(block, dict) and block.get("type") == "reasoning"
        )
    return ""


def _tool_payload(message: ToolMessage) -> dict[str, Any]:
    raw = message.content
    parsed: Any
    if isinstance(raw, str):
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            parsed = {"status": "error", "message": raw}
    else:
        parsed = raw
    return {
        "name": message.name or "",
        "tool_call_id": message.tool_call_id,
        "result": parsed,
    }


def waybill_summary(result: WaybillQueryResult) -> str:
    if result.status == "need_login":
        return result.message or "查询运单需要先登录，请输入手机号和验证码。"
    if result.status == "error":
        return result.message or "运单查询失败，请稍后重试。"
    if not result.items:
        return result.message or "没有查询到符合条件的运单。"
    return f"{result.message}。可在弹窗中左右切换查看运单卡片。"


async def stream_waybill_keyword_query(user_question: str = "") -> AsyncIterator[StreamEvent]:
    """用户触发“查询运单”关键词时，直接查业务接口，不依赖模型是否发起工具调用。"""
    result = query_waybills(user_question=user_question)
    yield StreamEvent(
        "tool",
        payload={
            "name": "query_waybills",
            "tool_call_id": "keyword-query-waybills",
            "result": result.model_dump(),
        },
    )
    yield StreamEvent("token", content=waybill_summary(result))


async def stream_chat(
    agent: CompiledStateGraph, turns: Sequence[ChatTurn], thread_id: str | None = None
) -> AsyncIterator[StreamEvent]:
    """按前端传来的完整对话历史生成回复，这样编辑消息和重新生成都能得到正确的上下文。"""
    config = {"configurable": {"thread_id": thread_id}} if thread_id else {}
    async for chunk, _metadata in agent.astream(
        {"messages": to_langchain_messages(turns)}, config=config, stream_mode="messages"
    ):
        if isinstance(chunk, ToolMessage):
            yield StreamEvent("tool", payload=_tool_payload(chunk))
            continue
        if not isinstance(chunk, AIMessageChunk):
            continue
        if reasoning := _reasoning_delta(chunk):
            yield StreamEvent("reasoning", content=reasoning)
        if text := str(chunk.text):
            yield StreamEvent("token", content=text)
