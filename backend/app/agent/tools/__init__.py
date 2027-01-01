"""工具：每个工具只负责描述、参数校验，并调用 services 里的业务函数。一个文件一类工具。"""

from typing import Any

from app.agent.tools.query_waybills import query_waybills
from app.agent.tools.web_search import web_search
from app.services.web_search import uses_grok_builtin_search

GROK_WEB_SEARCH_TOOL = {"type": "web_search"}


def get_tools() -> list[Any]:
    """Grok 绑定内置 web_search；其他模型挂上 Tavily 搜索工具。"""
    tools: list[Any] = [query_waybills]
    if uses_grok_builtin_search():
        tools.append(GROK_WEB_SEARCH_TOOL)
    else:
        tools.append(web_search)
    return tools


__all__ = ["GROK_WEB_SEARCH_TOOL", "get_tools", "query_waybills", "web_search"]
