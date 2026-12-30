import os

os.environ["LANGSMITH_TRACING"] = "false"

import pytest  # noqa: E402

from app.services.session_store import clear_session


@pytest.fixture(autouse=True)
def _reset_biz_session(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AGENTNOW_USER_MEMORY", str(tmp_path / "user_session.json"))
    clear_session()
    yield
    clear_session()
