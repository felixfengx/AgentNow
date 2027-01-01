"""网页搜索：整理 Tavily 结果，供没有内置搜索的模型使用。"""

from typing import Any, Literal

from pydantic import BaseModel, Field

from app.clients.tavily import TavilyError
from app.clients.tavily import search as tavily_search
from app.config import get_settings

SearchStatus = Literal["ok", "error"]
DEFAULT_MAX_RESULTS = 5
MAX_RESULTS_LIMIT = 10


class SearchHit(BaseModel):
    title: str = ""
    url: str = ""
    content: str = ""
    score: float | None = None


class WebSearchResult(BaseModel):
    status: SearchStatus
    message: str = ""
    query: str = ""
    answer: str = ""
    results: list[SearchHit] = Field(default_factory=list)


def uses_grok_builtin_search(model_name: str | None = None) -> bool:
    """Grok 走模型内置 web_search；其他模型走 Tavily。"""
    name = (model_name if model_name is not None else get_settings().model_name).strip().lower()
    return name.startswith("grok")


def _hit_from_item(item: object) -> SearchHit | None:
    if not isinstance(item, dict):
        return None
    score = item.get("score")
    return SearchHit(
        title=str(item.get("title") or ""),
        url=str(item.get("url") or ""),
        content=str(item.get("content") or ""),
        score=float(score) if isinstance(score, int | float) else None,
    )


def search_web(query: str, max_results: int = DEFAULT_MAX_RESULTS) -> WebSearchResult:
    """按查询词检索公开网页，失败时返回 error 而不是抛给模型。"""
    cleaned = query.strip()
    if not cleaned:
        return WebSearchResult(status="error", message="搜索词不能为空", query=query)
    limit = min(max(max_results, 1), MAX_RESULTS_LIMIT)
    try:
        payload: dict[str, Any] = tavily_search(cleaned, max_results=limit)
    except TavilyError as exc:
        return WebSearchResult(status="error", message=str(exc), query=cleaned)
    hits = [hit for item in payload.get("results") or [] if (hit := _hit_from_item(item))]
    return WebSearchResult(
        status="ok",
        query=str(payload.get("query") or cleaned),
        answer=str(payload.get("answer") or ""),
        results=hits,
    )
