"""网页搜索工具：只做参数说明，检索交给 services.web_search。"""

from langchain.tools import tool

from app.services.web_search import DEFAULT_MAX_RESULTS, search_web


@tool
def web_search(query: str, max_results: int = DEFAULT_MAX_RESULTS) -> str:
    """搜索公开网页，获取实时新闻、天气、文档和其他外部信息。

    - query: 搜索词，使用用户问题里的关键信息
    - max_results: 返回条数，默认 5，最多 10

    根据返回的标题、摘要和链接回答，并给出信息来源。不要编造搜索结果。
    """
    return search_web(query, max_results=max_results).model_dump_json()
