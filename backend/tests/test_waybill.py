import pytest
from fastapi.testclient import TestClient

from app.clients.wt4pl import Wt4plAuthError
from app.main import app
from app.services import waybill
from app.services.session_store import BizSession, save_session

client = TestClient(app)

SAMPLE_PAGE = {
    "totalCount": 1,
    "currentPage": 1,
    "totalPage": 1,
    "objList": [
        {
            "waybillId": "wb-1",
            "loadingOrderNo": "Z2026122900004",
            "logisticsName": "测试物流",
            "payStatusName": "物流商结算",
            "auditStatusName": "待审核",
            "deliveryNoteList": [
                {
                    "deliveryNoteId": "dn-1",
                    "deliveryNoteNo": "S2026122900004-01",
                    "vehicleCodePrefix": "鲁",
                    "vehicleCodeSuffix": "FAA321",
                    "sendAddress": "河南省郑州市中原区",
                    "sendAddressStreet": "东风大街",
                    "receiveAddress": "河北省邯郸市成安县",
                    "receiveAddressStreet": "成安镇",
                    "cargo": "润滑油",
                    "loadTime": "12-28 14:51",
                    "unLoadTime": "12-31 14:51",
                    "sendContactName": "发货人",
                    "sendContactMobile": "15500001111",
                    "receiveContactName": "收货人",
                    "receiveContactMobile": "15500002222",
                    "transportStatusName": "待提货",
                    "auditStatusName": "待审核",
                    "customerReceiveStatusName": "未收货",
                }
            ],
        }
    ],
}


def test_query_requires_login() -> None:
    response = client.post(
        "/api/waybills/query",
        json={"user_question": "查询运单 从郑州到邯郸"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "need_login"
    assert data["items"] == []
    assert data["query"]["send_address"] == "410100"
    assert data["query"]["receive_address"] == "130400"


def test_query_maps_cards(monkeypatch: pytest.MonkeyPatch) -> None:
    save_session(BizSession(access_token="token", user_id="u1", phone="15522687531"))
    monkeypatch.setattr(waybill, "list_delivery_notes", lambda *args, **kwargs: SAMPLE_PAGE)
    response = client.post("/api/waybills/query", json={})
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["total_count"] == 1
    item = data["items"][0]
    assert item["loading_order_no"] == "Z2026122900004"
    note = item["delivery_notes"][0]
    assert note["vehicle_plate"] == "鲁FAA321"
    assert note["send_contact_mobile"] == "155****1111"
    assert "15500001111" not in response.text
    assert data["query"]["transport_status"] == 1


def test_query_forwards_full_filters(monkeypatch: pytest.MonkeyPatch) -> None:
    save_session(BizSession(access_token="token", user_id="u1", phone="15522687531"))
    captured: dict[str, object] = {}

    def _capture(_token: str, body: dict[str, object]) -> dict[str, object]:
        captured.update(body)
        return SAMPLE_PAGE

    monkeypatch.setattr(waybill, "list_delivery_notes", _capture)
    response = client.post(
        "/api/waybills/query",
        json={
            "user_question": "查询运单 从郑州到邯郸的已签收运单",
            "select_code": "Z2026122900004",
            "pay_status": 4,
            "relation_person": "张三",
            "page_size": 20,
        },
    )
    assert response.status_code == 200
    assert captured["transportStatus"] == 4
    assert captured["selectCode"] == "Z2026122900004"
    assert captured["payStatus"] == 4
    assert captured["sendAddress"] == "410100"
    assert captured["receiveAddress"] == "130400"
    assert captured["relationPerson"] == "张三"
    assert captured["pageSize"] == 20
    assert captured["pageIndex"] == 1
    assert "loadTime" in captured
    assert "busiAuditStatus" in captured


def test_query_clears_session_when_token_invalid(monkeypatch: pytest.MonkeyPatch) -> None:
    save_session(BizSession(access_token="expired", user_id="u1", phone="15522687531"))

    def _expired(*args: object, **kwargs: object) -> dict[str, object]:
        raise Wt4plAuthError("令牌不能为空", code=401)

    monkeypatch.setattr(waybill, "list_delivery_notes", _expired)
    response = client.post("/api/waybills/query", json={})
    assert response.json()["status"] == "need_login"
    assert client.get("/api/auth/session").json()["logged_in"] is False
