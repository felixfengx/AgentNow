"""应用配置：从系统环境变量和 backend/.env 读取。

优先级：系统环境变量 > .env 文件 > 代码里的默认值。
所以即使 .env 里 XAI_API_KEY 留空，只要系统（用户级）环境变量里设置了 XAI_API_KEY，也能读到。
"""

import os
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    xai_api_key: str = ""
    xai_base_url: str = "https://api.grok.com/v1"
    model_name: str = "grok-4.7"
    port: int = 8765
    wt4pl_base_url: str = "https://gateway-k8s-test.wt4pl.com/app"
    tavily_api_key: str = ""
    tavily_base_url: str = "https://api.tavily.com"
    langsmith_tracing: bool = False
    langsmith_api_key: str = ""
    langsmith_agent_id: str = "agent-now"
    langsmith_agent_environment: str = "local"
    langsmith_endpoint: str = ""
    langsmith_workspace_id: str = ""


@lru_cache
def get_settings() -> Settings:
    return Settings()


def apply_langsmith_env(settings: Settings | None = None) -> None:
    """把 LangSmith 配置写入进程环境，供 SDK 在模型调用时自动采集 trace。"""
    current = settings or get_settings()
    if not current.langsmith_tracing or not current.langsmith_api_key:
        return
    values = {
        "LANGSMITH_TRACING": "true",
        "LANGSMITH_API_KEY": current.langsmith_api_key,
        "LANGSMITH_AGENT_ID": current.langsmith_agent_id,
        "LANGSMITH_AGENT_ENVIRONMENT": current.langsmith_agent_environment,
    }
    if current.langsmith_endpoint:
        values["LANGSMITH_ENDPOINT"] = current.langsmith_endpoint
    if current.langsmith_workspace_id:
        values["LANGSMITH_WORKSPACE_ID"] = current.langsmith_workspace_id
    for key, value in values.items():
        os.environ.setdefault(key, value)
