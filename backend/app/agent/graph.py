"""Agent 组装入口：用 create_agent 把模型、工具、中间件组装起来。"""

from functools import lru_cache

from langchain.agents import create_agent
from langchain_core.language_models import BaseChatModel
from langchain_xai import ChatXAI
from langgraph.graph.state import CompiledStateGraph

from app.agent.context import AgentContext
from app.agent.middleware.dynamic_prompt import runtime_system_prompt
from app.agent.middleware.waybill_login import waybill_login_guard
from app.agent.tools import TOOLS
from app.config import get_settings


class MissingApiKeyError(RuntimeError):
    """没有配置 XAI_API_KEY。"""


def build_model() -> BaseChatModel:
    settings = get_settings()
    if not settings.xai_api_key:
        raise MissingApiKeyError("未配置 XAI_API_KEY，请在环境变量或 backend/.env 中设置后重试")
    return ChatXAI(
        model=settings.model_name,
        api_key=settings.xai_api_key,
        base_url=settings.xai_base_url,
        timeout=120,
    )


def build_agent(model: BaseChatModel) -> CompiledStateGraph:
    # create_agent 会 bind_tools，并按文档完成：模型发起 tool_calls -> 执行工具
    # -> 写入 ToolMessage -> 模型根据工具结果生成最终回复。
    return create_agent(
        model,
        tools=TOOLS,
        middleware=[runtime_system_prompt, waybill_login_guard],
        context_schema=AgentContext,
        name="agent-now",
    )


@lru_cache
def get_agent() -> CompiledStateGraph:
    return build_agent(build_model())
