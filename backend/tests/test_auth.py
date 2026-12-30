import pytest
from fastapi.testclient import TestClient

from app.clients.wt4pl import Wt4plError
from app.main import app
from app.services import auth

client = TestClient(app)


def test_login_rejects_invalid_phone() -> None:
    response = client.post("/api/auth/login", json={"phone": "123", "message_code": "1111"})
    assert response.status_code == 400
    assert "手机号" in response.json()["detail"]


def test_login_success_hides_token(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        auth,
        "login_with_sms",
        lambda phone, code: {
            "access_token": "secret-token",
            "id": "user-1",
            "driverStatus": "Y",
            "expires_in": 3600,
            "passwordModifyNum": 0,
        },
    )
    response = client.post("/api/auth/login", json={"phone": "15522687531", "message_code": "1111"})
    assert response.status_code == 200
    data = response.json()
    assert data["logged_in"] is True
    assert data["phone_masked"] == "155****7531"
    assert "secret-token" not in response.text
    assert "access_token" not in data

    from app.memory.user_memory import load_user_memory
    from app.services.session_store import get_session, reset_session_cache

    saved = load_user_memory()
    assert saved is not None
    assert saved["user_id"] == "user-1"
    assert saved["phone"] == "15522687531"
    assert saved["driver_status"] == "Y"
    assert saved["expires_in"] == 3600
    assert saved["password_modify_num"] == 0
    assert saved["access_token"] == "secret-token"

    reset_session_cache()
    restored = get_session()
    assert restored is not None
    assert restored.user_id == "user-1"
    assert restored.driver_status == "Y"
    assert client.get("/api/auth/session").json()["logged_in"] is True


def test_login_maps_gateway_error(monkeypatch: pytest.MonkeyPatch) -> None:
    def _fail(phone: str, code: str) -> dict[str, str]:
        raise Wt4plError("验证码错误")

    monkeypatch.setattr(auth, "login_with_sms", _fail)
    response = client.post("/api/auth/login", json={"phone": "15522687531", "message_code": "0000"})
    assert response.status_code == 400
    assert response.json()["detail"] == "验证码错误"


def test_session_and_logout(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        auth,
        "login_with_sms",
        lambda phone, code: {"access_token": "secret-token", "id": "user-1"},
    )
    client.post("/api/auth/login", json={"phone": "15522687531", "message_code": "1111"})
    assert client.get("/api/auth/session").json()["logged_in"] is True
    logout = client.post("/api/auth/logout")
    assert logout.json()["logged_in"] is False

    from app.memory.user_memory import load_user_memory
    from app.services.session_store import get_session, reset_session_cache

    assert load_user_memory() is None
    reset_session_cache()
    assert get_session() is None
    query = client.post("/api/waybills/query", json={"user_question": "查询运单"})
    assert query.status_code == 401
    assert client.get("/api/auth/session").json()["logged_in"] is False
