"""本机用户记忆：登录成功后把用户元信息和会话令牌写到本地文件。"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from app.config import BACKEND_DIR


def memory_path() -> Path:
    override = os.environ.get("AGENTNOW_USER_MEMORY", "").strip()
    if override:
        return Path(override)
    return BACKEND_DIR / ".data" / "user_session.json"


def save_user_memory(payload: dict[str, Any]) -> None:
    path = memory_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(".tmp")
    tmp_path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    tmp_path.replace(path)


def load_user_memory() -> dict[str, Any] | None:
    path = memory_path()
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return data if isinstance(data, dict) else None


def clear_user_memory() -> None:
    path = memory_path()
    tmp_path = path.with_suffix(".tmp")
    last_error: OSError | None = None
    for candidate in (path, tmp_path):
        for _ in range(3):
            try:
                candidate.unlink(missing_ok=True)
                last_error = None
                break
            except OSError as exc:
                last_error = exc
        if candidate.exists():
            raise OSError("无法清除登录记忆文件") from last_error
