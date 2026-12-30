"""应用配置：从系统环境变量和 backend/.env 读取。

优先级：系统环境变量 > .env 文件 > 代码里的默认值。
所以即使 .env 里 XAI_API_KEY 留空，只要系统（用户级）环境变量里设置了 XAI_API_KEY，也能读到。
"""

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


@lru_cache
def get_settings() -> Settings:
    return Settings()
