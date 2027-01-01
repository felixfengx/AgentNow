import json

import pytest

from app.agent.tools import get_tools
from app.agent.tools.web_search import web_search
from app.clients.tavily import TavilyError
from app.config import Settings, get_settings
from app.services.web_search import search_web, uses_grok_builtin_search


def test_uses_grok_builtin_search_for_grok_models() -> None:
    assert uses_grok_builtin_search("grok-4.7")
    assert uses_grok_builtin_search("Grok-4")
    assert not uses_grok_builtin_search("gpt-6.1-sol")


def test_get_tools_binds_builtin_search_for_grok(monkeypatch: pytest.MonkeyPatch) -> None:
    get_settings.cache_clear()
    monkeypatch.setattr(
        "app.services.web_search.get_settings",
        lambda: Settings(model_name="grok-4.7"),
    )
    tools = get_tools()
    assert tools[0].name == "query_waybills"
    assert {"type": "web_search"} in tools
    assert all(getattr(tool, "name", "") != "web_search" for tool in tools)


def test_get_tools_uses_tavily_for_other_models(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "app.services.web_search.get_settings",
        lambda: Settings(model_name="gpt-6.1-sol"),
    )
    tools = get_tools()
    assert tools[0].name == "query_waybills"
    assert tools[1].name == "web_search"
    assert {"type": "web_search"} not in tools


def test_search_web_requires_query() -> None:
    result = search_web("   ")
    assert result.status == "error"
    assert "搜索词" in result.message


def test_search_web_requires_api_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "app.clients.tavily.get_settings",
        lambda: Settings(tavily_api_key=""),
    )
    result = search_web("AgentNow")
    assert result.status == "error"
    assert "TAVILY_API_KEY" in result.message


def test_search_web_formats_tavily_results(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "app.services.web_search.tavily_search",
        lambda query, max_results=5: {
            "query": query,
            "answer": "示例摘要",
            "results": [
                {
                    "title": "示例标题",
                    "url": "https://example.com",
                    "content": "示例内容",
                    "score": 0.9,
                }
            ],
        },
    )
    result = search_web("示例查询")
    assert result.status == "ok"
    assert result.answer == "示例摘要"
    assert result.results[0].url == "https://example.com"


def test_search_web_returns_error_when_tavily_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    def _fail(*args: object, **kwargs: object) -> dict[str, object]:
        raise TavilyError("无法连接 Tavily 搜索接口，请检查网络和密钥后重试")

    monkeypatch.setattr("app.services.web_search.tavily_search", _fail)
    result = search_web("示例查询")
    assert result.status == "error"
    assert "Tavily" in result.message


def test_web_search_tool_returns_json(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "app.services.web_search.tavily_search",
        lambda query, max_results=5: {"query": query, "answer": "", "results": []},
    )
    payload = json.loads(web_search.invoke({"query": "hello"}))
    assert payload["status"] == "ok"
    assert payload["query"] == "hello"
