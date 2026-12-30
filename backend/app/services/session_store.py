"""本机登录会话：只保存在后端进程内存中，不把业务 token 发给前端。"""

from dataclasses import dataclass
from threading import Lock


@dataclass(frozen=True)
class BizSession:
    access_token: str
    user_id: str
    phone: str


_lock = Lock()
_session: BizSession | None = None


def save_session(session: BizSession) -> None:
    global _session
    with _lock:
        _session = session


def get_session() -> BizSession | None:
    with _lock:
        return _session


def clear_session() -> None:
    global _session
    with _lock:
        _session = None


def mask_phone(phone: str) -> str:
    if len(phone) >= 7:
        return f"{phone[:3]}****{phone[-4:]}"
    return phone
