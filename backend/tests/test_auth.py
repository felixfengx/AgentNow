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
        lambda phone, code: {"access_token": "secret-token", "id": "user-1"},
    )
    response = client.post("/api/auth/login", json={"phone": "15522687531", "message_code": "1111"})
    assert response.status_code == 200
    data = response.json()
    assert data["logged_in"] is True
    assert data["phone_masked"] == "155****7531"
    assert "secret-token" not in response.text
    assert "access_token" not in data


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
