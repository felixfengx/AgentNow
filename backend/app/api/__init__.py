"""接口层：只负责 HTTP（收请求、参数校验、流式响应），业务交给 services，Agent 交给 agent。"""

from fastapi import APIRouter

from app.api import chat, health

api_router = APIRouter(prefix="/api")
api_router.include_router(health.router)
api_router.include_router(chat.router)

__all__ = ["api_router"]
