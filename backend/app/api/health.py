"""健康检查接口。"""

from fastapi import APIRouter

from app import __version__
from app.api.schemas import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    return HealthResponse(status="ok", version=__version__)
