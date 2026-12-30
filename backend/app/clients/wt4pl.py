"""万通业务网关客户端：登录、运单分页查询。"""

from typing import Any

import httpx

from app.config import get_settings

LOGIN_PATH = "/wtkm/login"
WAYBILL_LIST_PATH = "/api/deliveryNote/listByPage"
LOGIN_TYPE_SMS = 4
LOGIN_CLIENT_TYPE = "tms-wxmini"
REQUEST_TIMEOUT = 30.0


class Wt4plError(RuntimeError):
    """业务网关返回失败。"""

    def __init__(self, message: str, code: int | None = None) -> None:
        super().__init__(message)
        self.code = code


class Wt4plAuthError(Wt4plError):
    """登录失效或未携带有效令牌。"""


def _url(path: str) -> str:
    return get_settings().wt4pl_base_url.rstrip("/") + path


def _parse_payload(response: httpx.Response) -> dict[str, Any]:
    try:
        payload = response.json()
    except ValueError as exc:
        raise Wt4plError("业务接口返回了无法解析的内容") from exc
    if not isinstance(payload, dict):
        raise Wt4plError("业务接口返回格式不正确")
    return payload


def _ensure_success(payload: dict[str, Any]) -> dict[str, Any]:
    code = payload.get("code")
    message = str(payload.get("msg") or "业务接口调用失败")
    if code in (401, "401"):
        raise Wt4plAuthError(message or "登录已失效，请重新登录", code=401)
    if code not in (200, "200"):
        raise Wt4plError(message, code=int(code) if isinstance(code, int) else None)
    data = payload.get("data")
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise Wt4plError("业务接口返回格式不正确")
    return data


def login_with_sms(phone: str, message_code: str) -> dict[str, Any]:
    """使用手机号和短信验证码登录，成功时返回含 access_token 的 data。"""
    body = {
        "username": phone,
        "password": "",
        "type": LOGIN_CLIENT_TYPE,
        "loginType": LOGIN_TYPE_SMS,
        "messageCode": message_code,
        "captchaVerifyParam": "",
    }
    try:
        response = httpx.post(_url(LOGIN_PATH), json=body, timeout=REQUEST_TIMEOUT)
        response.raise_for_status()
    except httpx.HTTPError as exc:
        raise Wt4plError("无法连接业务登录接口，请检查网络后重试") from exc
    return _ensure_success(_parse_payload(response))


def list_delivery_notes(
    access_token: str,
    *,
    page_index: int = 1,
    page_size: int = 10,
    transport_status: int = 1,
    send_address: str = "",
    receive_address: str = "",
) -> dict[str, Any]:
    """分页查询运单列表。"""
    body = {
        "pageIndex": page_index,
        "pageSize": page_size,
        "transportStatus": transport_status,
        "sendAddress": send_address,
        "receiveAddress": receive_address,
    }
    headers = {"Authorization": f"Bearer {access_token}"}
    try:
        response = httpx.post(
            _url(WAYBILL_LIST_PATH), json=body, headers=headers, timeout=REQUEST_TIMEOUT
        )
        response.raise_for_status()
    except httpx.HTTPError as exc:
        raise Wt4plError("无法连接运单查询接口，请检查网络后重试") from exc
    return _ensure_success(_parse_payload(response))
