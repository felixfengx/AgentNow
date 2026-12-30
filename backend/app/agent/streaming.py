"""把 Agent 的流式输出转换成前端可消费的事件。"""

from collections.abc import AsyncIterator, Sequence
from dataclasses import dataclass
from typing import Literal

from langchain_core.messages import AIMessage, AIMessageChunk, BaseMessage, HumanMessage
from langgraph.graph.state import CompiledStateGraph

ChatRole = Literal["user", "assistant"]


@dataclass(frozen=True)
class ChatTurn:
    role: ChatRole
    content: str


@dataclass(frozen=True)
class StreamEvent:
    type: Literal["token", "reasoning"]
    content: str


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


async def stream_chat(
    agent: CompiledStateGraph, turns: Sequence[ChatTurn], thread_id: str | None = None
) -> AsyncIterator[StreamEvent]:
    """按前端传来的完整对话历史生成回复，这样编辑消息和重新生成都能得到正确的上下文。"""
    config = {"configurable": {"thread_id": thread_id}} if thread_id else {}
    async for chunk, _metadata in agent.astream(
        {"messages": to_langchain_messages(turns)}, config=config, stream_mode="messages"
    ):
        if not isinstance(chunk, AIMessageChunk):
            continue
        if reasoning := _reasoning_delta(chunk):
            yield StreamEvent("reasoning", reasoning)
        if text := str(chunk.text):
            yield StreamEvent("token", text)
