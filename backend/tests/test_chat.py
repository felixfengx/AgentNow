import json
from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage, AIMessageChunk, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatGenerationChunk, ChatResult

from app.agent import graph
from app.api import chat
from app.config import Settings
from app.main import app

client = TestClient(app)


class ToolFriendlyFakeChatModel(GenericFakeChatModel):
    def bind_tools(self, tools: object, **kwargs: object) -> "ToolFriendlyFakeChatModel":
        return self


class ToolCallingFakeChatModel(BaseChatModel):
    """按文档工具调用循环返回：先 tool_calls，再最终分析文本。"""

    replies: list[AIMessage]

    def bind_tools(self, tools: object, **kwargs: object) -> "ToolCallingFakeChatModel":
        return self

    def _next_reply(self) -> AIMessage:
        if not self.replies:
            raise RuntimeError("fake model has no more replies")
        return self.replies.pop(0)

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: object | None = None,
        **kwargs: Any,
    ) -> ChatResult:
        return ChatResult(generations=[ChatGeneration(message=self._next_reply())])

    def _stream(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: object | None = None,
        **kwargs: Any,
    ) -> Iterator[ChatGenerationChunk]:
        message = self._next_reply()
        if message.tool_calls:
            chunks = [
                {
                    "name": tool_call["name"],
                    "args": json.dumps(tool_call.get("args") or {}, ensure_ascii=False),
                    "id": tool_call["id"],
                    "index": index,
                    "type": "tool_call_chunk",
                }
                for index, tool_call in enumerate(message.tool_calls)
            ]
            yield ChatGenerationChunk(
                message=AIMessageChunk(content="", tool_call_chunks=chunks, id=message.id)
            )
            return
        text = message.content if isinstance(message.content, str) else str(message.content)
        yield ChatGenerationChunk(message=AIMessageChunk(content=text, id=message.id))

    @property
    def _llm_type(self) -> str:
        return "tool-calling-fake-chat-model"


def _parse_sse(body: str) -> list[tuple[str, dict[str, Any]]]:
    events = []
    for block in body.replace("\r\n", "\n").split("\n\n"):
        fields = dict(line.split(": ", 1) for line in block.splitlines() if ": " in line)
        if "event" in fields:
            events.append((fields["event"], json.loads(fields["data"])))
    return events


def _use_fake_model(monkeypatch: pytest.MonkeyPatch, reply: AIMessage) -> None:
    agent = graph.build_agent(ToolFriendlyFakeChatModel(messages=iter([reply])))
    monkeypatch.setattr(chat, "get_agent", lambda: agent)


def _tool_call_reply(question: str) -> AIMessage:
    return AIMessage(
        content="",
        tool_calls=[
            {
                "name": "query_waybills",
                "args": {"user_question": question},
                "id": "call_waybill_1",
                "type": "tool_call",
            }
        ],
    )


def _use_tool_calling_model(monkeypatch: pytest.MonkeyPatch, question: str, analysis: str) -> None:
    agent = graph.build_agent(
        ToolCallingFakeChatModel(replies=[_tool_call_reply(question), AIMessage(content=analysis)])
    )
    monkeypatch.setattr(chat, "get_agent", lambda: agent)


def test_chat_stream_emits_tokens(monkeypatch: pytest.MonkeyPatch) -> None:
    _use_fake_model(monkeypatch, AIMessage(content="hello world"))
    response = client.post(
        "/api/chat/stream",
        json={"thread_id": "t1", "messages": [{"role": "user", "content": "hi"}]},
    )
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    events = _parse_sse(response.text)
    text = "".join(data["content"] for name, data in events if name == "token")
    assert text == "hello world"
    assert events[-1][0] == "done"


def test_chat_stream_reports_model_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    agent = graph.build_agent(ToolFriendlyFakeChatModel(messages=iter([])))
    monkeypatch.setattr(chat, "get_agent", lambda: agent)
    response = client.post(
        "/api/chat/stream", json={"messages": [{"role": "user", "content": "hi"}]}
    )
    assert response.status_code == 200
    assert _parse_sse(response.text)[-1][0] == "error"


def test_chat_stream_requires_api_key(monkeypatch: pytest.MonkeyPatch) -> None:
    graph.get_agent.cache_clear()
    monkeypatch.setattr(graph, "get_settings", lambda: Settings(xai_api_key=""))
    response = client.post(
        "/api/chat/stream", json={"messages": [{"role": "user", "content": "hi"}]}
    )
    assert response.status_code == 503
    assert "XAI_API_KEY" in response.json()["detail"]


@pytest.mark.parametrize(
    "messages",
    [
        [],
        [{"role": "user", "content": "  "}],
        [{"role": "assistant", "content": "hi"}],
        [{"role": "system", "content": "hi"}],
    ],
)
def test_chat_stream_rejects_invalid_messages(messages: list[dict[str, str]]) -> None:
    response = client.post("/api/chat/stream", json={"messages": messages})
    assert response.status_code == 422


def test_chat_stream_waybill_keyword_asks_login(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.services import waybill as waybill_service

    called = {"count": 0}

    def _should_not_query(*args: object, **kwargs: object) -> dict[str, object]:
        called["count"] += 1
        raise AssertionError("未登录时不能查询运单接口")

    monkeypatch.setattr(waybill_service, "list_delivery_notes", _should_not_query)
    _use_tool_calling_model(monkeypatch, "请帮我查询运单", "请先登录后再查询运单")
    response = client.post(
        "/api/chat/stream",
        json={"messages": [{"role": "user", "content": "请帮我查询运单"}]},
    )
    assert response.status_code == 200
    events = _parse_sse(response.text)
    tool_events = [data for name, data in events if name == "tool"]
    assert tool_events
    assert tool_events[0]["name"] == "query_waybills"
    assert tool_events[0]["result"]["status"] == "need_login"
    assert called["count"] == 0
    text = "".join(data["content"] for name, data in events if name == "token")
    assert "登录" in text
    assert events[-1][0] == "done"


def test_chat_stream_waybill_keyword_returns_cards(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.services import waybill as waybill_service
    from app.services.session_store import BizSession, save_session

    _use_tool_calling_model(monkeypatch, "查询运单", "查到 1 条待提货运单")
    save_session(BizSession(access_token="token", user_id="u1", phone="15522687531"))
    monkeypatch.setattr(
        waybill_service,
        "list_delivery_notes",
        lambda *args, **kwargs: {
            "totalCount": 1,
            "currentPage": 1,
            "totalPage": 1,
            "objList": [
                {
                    "waybillId": "wb-1",
                    "loadingOrderNo": "Z1",
                    "logisticsName": "测试物流",
                    "payStatusName": "结算",
                    "auditStatusName": "待审核",
                    "deliveryNoteList": [],
                }
            ],
        },
    )
    response = client.post(
        "/api/chat/stream",
        json={"messages": [{"role": "user", "content": "查询运单"}]},
    )
    events = _parse_sse(response.text)
    tool_events = [data for name, data in events if name == "tool"]
    assert tool_events[0]["result"]["status"] == "ok"
    assert tool_events[0]["result"]["items"][0]["loading_order_no"] == "Z1"
    text = "".join(data["content"] for name, data in events if name == "token")
    assert "待提货运单" in text


def test_chat_stream_waybill_keyword_maps_question_filters(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.services import waybill as waybill_service
    from app.services.session_store import BizSession, save_session

    _use_tool_calling_model(
        monkeypatch, "查询运单 从郑州到磁县的已签收运单", "郑州发往磁县的已签收运单有 1 条"
    )
    save_session(BizSession(access_token="token", user_id="u1", phone="15522687531"))
    captured: dict[str, object] = {}

    def _capture(_token: str, body: dict[str, object]) -> dict[str, object]:
        captured.update(body)
        return {
            "totalCount": 1,
            "currentPage": 1,
            "totalPage": 1,
            "objList": [
                {
                    "waybillId": "wb-1",
                    "loadingOrderNo": "Z1",
                    "logisticsName": "测试物流",
                    "payStatusName": "结算",
                    "auditStatusName": "待审核",
                    "deliveryNoteList": [],
                }
            ],
        }

    monkeypatch.setattr(waybill_service, "list_delivery_notes", _capture)
    response = client.post(
        "/api/chat/stream",
        json={"messages": [{"role": "user", "content": "查询运单 从郑州到磁县的已签收运单"}]},
    )
    events = _parse_sse(response.text)
    tool_events = [data for name, data in events if name == "tool"]
    assert tool_events[0]["result"]["status"] == "ok"
    assert captured["transportStatus"] == 4
    assert captured["sendAddress"] == "410100"
    assert captured["receiveAddress"] == "130427"
    assert tool_events[0]["result"]["query"]["send_address"] == "410100"


def test_chat_stream_signed_waybill_sentence_triggers_popup_query(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.services import waybill as waybill_service
    from app.services.session_store import BizSession, save_session

    _use_tool_calling_model(monkeypatch, "查询已签收运单", "已签收运单共 2 条")
    save_session(BizSession(access_token="token", user_id="u1", phone="15522687531"))
    captured: dict[str, object] = {}

    def _capture(_token: str, body: dict[str, object]) -> dict[str, object]:
        captured.update(body)
        return {
            "totalCount": 2,
            "currentPage": 1,
            "totalPage": 1,
            "objList": [
                {
                    "waybillId": "wb-1",
                    "loadingOrderNo": "Z1",
                    "logisticsName": "测试物流",
                    "payStatusName": "结算",
                    "auditStatusName": "待审核",
                    "deliveryNoteList": [],
                }
            ],
        }

    monkeypatch.setattr(waybill_service, "list_delivery_notes", _capture)
    response = client.post(
        "/api/chat/stream",
        json={"messages": [{"role": "user", "content": "查询已签收运单"}]},
    )
    events = _parse_sse(response.text)
    tool_events = [data for name, data in events if name == "tool"]
    assert tool_events
    assert tool_events[0]["name"] == "query_waybills"
    assert tool_events[0]["result"]["status"] == "ok"
    assert captured["transportStatus"] == 4
    text = "".join(data["content"] for name, data in events if name == "token")
    assert "已签收运单共 2 条" in text
