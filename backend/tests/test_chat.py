import json

import pytest
from fastapi.testclient import TestClient
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

from app.agent import graph
from app.api import chat
from app.config import Settings
from app.main import app

client = TestClient(app)


def _parse_sse(body: str) -> list[tuple[str, dict[str, str]]]:
    events = []
    for block in body.replace("\r\n", "\n").split("\n\n"):
        fields = dict(line.split(": ", 1) for line in block.splitlines() if ": " in line)
        if "event" in fields:
            events.append((fields["event"], json.loads(fields["data"])))
    return events


def _use_fake_model(monkeypatch: pytest.MonkeyPatch, reply: AIMessage) -> None:
    agent = graph.build_agent(GenericFakeChatModel(messages=iter([reply])))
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
    agent = graph.build_agent(GenericFakeChatModel(messages=iter([])))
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
