"""业务登录：校验手机号和验证码，登录成功后写入本机会话并持久化用户元信息。"""

import re
import time
from typing import Any

from app.clients.wt4pl import Wt4plError, login_with_sms
from app.services.session_store import (
    BizSession,
    clear_session,
    get_session,
    mask_phone,
    save_session,
)

PHONE_PATTERN = re.compile(r"^1\d{10}$")
CODE_PATTERN = re.compile(r"^\d{4,8}$")


class AuthValidationError(ValueError):
    """登录参数不合法。"""


def _normalize_phone(phone: str) -> str:
    value = phone.strip()
    if not PHONE_PATTERN.fullmatch(value):
        raise AuthValidationError("请输入正确的 11 位手机号")
    return value


def _normalize_code(message_code: str) -> str:
    value = message_code.strip()
    if not CODE_PATTERN.fullmatch(value):
        raise AuthValidationError("请输入正确的验证码")
    return value


def login(phone: str, message_code: str) -> dict[str, str | bool]:
    phone = _normalize_phone(phone)
    message_code = _normalize_code(message_code)
    try:
        data = login_with_sms(phone, message_code)
    except Wt4plError as exc:
        raise AuthValidationError(str(exc) or "登录失败，请检查手机号和验证码") from exc

    token = str(data.get("access_token") or "")
    if not token:
        raise AuthValidationError("登录成功但未返回令牌，请重试")

    save_session(
        BizSession(
            access_token=token,
            user_id=str(data.get("id") or ""),
            phone=phone,
            driver_status=str(data.get("driverStatus") or ""),
            expires_in=_optional_int(data.get("expires_in")),
            password_modify_num=_optional_int(data.get("passwordModifyNum")),
            logged_in_at=time.time(),
        )
    )
    return session_status()


def logout() -> dict[str, str | bool]:
    """退出登录：同时清掉进程内会话和本机登录记忆。"""
    clear_session()
    return session_status()


def session_status() -> dict[str, str | bool]:
    session = get_session()
    if session is None:
        return {"logged_in": False, "phone_masked": ""}
    return {"logged_in": True, "phone_masked": mask_phone(session.phone)}


def require_access_token() -> str:
    session = get_session()
    if session is None or not session.access_token:
        raise PermissionError("请先登录")
    return session.access_token


def _optional_int(value: Any) -> int | None:
    if value in (None, ""):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None
