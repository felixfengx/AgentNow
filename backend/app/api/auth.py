"""业务登录接口：收手机号和验证码，会话保存在后端。"""

from fastapi import APIRouter, HTTPException

from app.api.schemas import LoginRequest, SessionResponse
from app.services.auth import AuthValidationError, login, logout, session_status

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/session", response_model=SessionResponse)
def get_session_status() -> SessionResponse:
    return SessionResponse.model_validate(session_status())


@router.post("/login", response_model=SessionResponse)
def login_with_code(request: LoginRequest) -> SessionResponse:
    try:
        return SessionResponse.model_validate(login(request.phone, request.message_code))
    except AuthValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/logout", response_model=SessionResponse)
def logout_session() -> SessionResponse:
    return SessionResponse.model_validate(logout())
