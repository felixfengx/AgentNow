"""Tavily 搜索客户端：给没有内置搜索的模型提供网页检索。"""

from typing import Any

import httpx

from app.config import get_settings

SEARCH_PATH = "/search"
REQUEST_TIMEOUT = 30.0


class TavilyError(RuntimeError):
    """Tavily 接口调用失败。"""


def _url(path: str) -> str:
    return get_settings().tavily_base_url.rstrip("/") + path


def search(
    query: str,
    *,
    max_results: int = 5,
    topic: str = "general",
    search_depth: str = "basic",
) -> dict[str, Any]:
    """调用 Tavily Search API，返回原始 JSON。"""
    api_key = get_settings().tavily_api_key
    if not api_key:
        raise TavilyError("未配置 TAVILY_API_KEY，请在环境变量或 backend/.env 中设置后重试")
    body = {
        "query": query,
        "max_results": max_results,
        "topic": topic,
        "search_depth": search_depth,
        "include_answer": True,
    }
    headers = {"Authorization": f"Bearer {api_key}"}
    try:
        response = httpx.post(
            _url(SEARCH_PATH), json=body, headers=headers, timeout=REQUEST_TIMEOUT
        )
        response.raise_for_status()
    except httpx.HTTPError as exc:
        raise TavilyError("无法连接 Tavily 搜索接口，请检查网络和密钥后重试") from exc
    try:
        payload = response.json()
    except ValueError as exc:
        raise TavilyError("Tavily 返回了无法解析的内容") from exc
    if not isinstance(payload, dict):
        raise TavilyError("Tavily 返回格式不正确")
    return payload
