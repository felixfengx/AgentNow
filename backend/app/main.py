"""FastAPI 入口：创建应用、配置 CORS、挂载 api 路由。"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import __version__
from app.api import api_router
from app.config import apply_langsmith_env

# 只放行本机来源：
# - 开发时渲染进程由 electron-vite 提供，来源是 http://localhost:<port> 或 http://127.0.0.1:<port>
# - 打包后页面以 file:// 加载，浏览器发出的 Origin 是 "null"
LOCAL_ORIGIN_REGEX = r"^(https?://(127\.0\.0\.1|localhost)(:\d+)?|null|file://.*)$"


def create_app() -> FastAPI:
    apply_langsmith_env()
    app = FastAPI(title="AgentNow backend", version=__version__)

    app.add_middleware(
        CORSMiddleware,
        allow_origin_regex=LOCAL_ORIGIN_REGEX,
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(api_router)
    return app


app = create_app()
