import pytest

from app.services.session_store import clear_session


@pytest.fixture(autouse=True)
def _reset_biz_session() -> None:
    clear_session()
    yield
    clear_session()
