"""工具：每个工具只负责描述、参数校验，并调用 services 里的业务函数。一个文件一类工具。"""

from app.agent.tools.query_waybills import query_waybills

TOOLS = [query_waybills]

__all__ = ["TOOLS", "query_waybills"]
