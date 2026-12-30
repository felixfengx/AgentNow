import json
from typing import Any

import pytest
from fastapi.testclient import TestClient
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

from app.agent import graph
from app.api import chat
from app.config import Settings
from app.main import app

client = TestClient(app)


class ToolFriendlyFakeChatModel(GenericFakeChatModel):
    def bind_tools(self, tools: object, **kwargs: object) -> "ToolFriendlyFakeChatModel":
        return self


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


def test_chat_stream_waybill_keyword_asks_login() -> None:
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
    text = "".join(data["content"] for name, data in events if name == "token")
    assert "登录" in text
    assert events[-1][0] == "done"


def test_chat_stream_waybill_keyword_returns_cards(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.services import waybill as waybill_service
    from app.services.session_store import BizSession, save_session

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


def test_chat_stream_waybill_keyword_maps_question_filters(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.services import waybill as waybill_service
    from app.services.session_store import BizSession, save_session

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
    assert "弹窗" in text
