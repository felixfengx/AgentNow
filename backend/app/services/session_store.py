"""本机登录会话：进程内缓存，并持久化到本地文件。业务 token 不发给前端。"""

from __future__ import annotations

import time
from dataclasses import asdict, dataclass
from threading import Lock
from typing import Any

from app.memory.user_memory import clear_user_memory, load_user_memory, save_user_memory


@dataclass(frozen=True)
class BizSession:
    access_token: str
    user_id: str
    phone: str
    driver_status: str = ""
    expires_in: int | None = None
    password_modify_num: int | None = None
    logged_in_at: float = 0.0


_lock = Lock()
_session: BizSession | None = None


def _as_optional_int(value: Any) -> int | None:
    if value in (None, ""):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _is_expired(session: BizSession) -> bool:
    if not session.expires_in or session.expires_in <= 0 or not session.logged_in_at:
        return False
    return time.time() >= session.logged_in_at + session.expires_in


def _session_from_payload(payload: dict[str, Any]) -> BizSession | None:
    token = str(payload.get("access_token") or "")
    if not token:
        return None
    session = BizSession(
        access_token=token,
        user_id=str(payload.get("user_id") or ""),
        phone=str(payload.get("phone") or ""),
        driver_status=str(payload.get("driver_status") or ""),
        expires_in=_as_optional_int(payload.get("expires_in")),
        password_modify_num=_as_optional_int(payload.get("password_modify_num")),
        logged_in_at=float(payload.get("logged_in_at") or 0),
    )
    if _is_expired(session):
        return None
    return session


def save_session(session: BizSession) -> None:
    global _session
    with _lock:
        _session = session
        save_user_memory(asdict(session))


def get_session() -> BizSession | None:
    global _session
    with _lock:
        if _session is not None:
            if _is_expired(_session):
                _session = None
                clear_user_memory()
                return None
            return _session
        payload = load_user_memory()
        if payload is None:
            return None
        restored = _session_from_payload(payload)
        if restored is None:
            clear_user_memory()
            return None
        _session = restored
        return _session


def clear_session() -> None:
    global _session
    with _lock:
        _session = None
        clear_user_memory()


def reset_session_cache() -> None:
    """只清进程内缓存，保留本地记忆，用于测试恢复。"""
    global _session
    with _lock:
        _session = None


def mask_phone(phone: str) -> str:
    if len(phone) >= 7:
        return f"{phone[:3]}****{phone[-4:]}"
    return phone
