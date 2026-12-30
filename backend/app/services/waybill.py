"""运单查询：登录校验、调用业务接口，并整理成前端卡片所需结构。"""

import re
from typing import Any, Literal

from pydantic import BaseModel, Field

from app.clients.wt4pl import Wt4plAuthError, Wt4plError, list_delivery_notes
from app.services.auth import require_access_token
from app.services.session_store import clear_session, mask_phone
from app.services.waybill_query import (
    WaybillQueryParams,
    merge_waybill_query,
    normalize_waybill_query,
    parse_waybill_query,
)

WAYBILL_QUERY_PATTERNS = (
    re.compile(r"查询.{0,40}运单"),
    re.compile(r"查看.{0,30}运单"),
    re.compile(r"查一?下.{0,30}运单"),
    re.compile(r"帮我查.{0,30}运单"),
    re.compile(r"运单查询"),
    re.compile(r"查运单"),
)


class DeliveryNoteCard(BaseModel):
    delivery_note_id: str = ""
    delivery_note_no: str = ""
    vehicle_plate: str = ""
    cargo: str = ""
    send_address: str = ""
    receive_address: str = ""
    load_time: str = ""
    unload_time: str = ""
    send_contact_name: str = ""
    send_contact_mobile: str = ""
    receive_contact_name: str = ""
    receive_contact_mobile: str = ""
    transport_status_name: str = ""
    audit_status_name: str = ""
    customer_receive_status_name: str = ""


class WaybillCard(BaseModel):
    waybill_id: str = ""
    loading_order_no: str = ""
    logistics_name: str = ""
    pay_status_name: str = ""
    audit_status_name: str = ""
    delivery_notes: list[DeliveryNoteCard] = Field(default_factory=list)


class WaybillQueryResult(BaseModel):
    status: Literal["ok", "need_login", "error"]
    message: str = ""
    total_count: int = 0
    current_page: int = 1
    total_page: int = 0
    items: list[WaybillCard] = Field(default_factory=list)
    query: WaybillQueryParams = Field(default_factory=WaybillQueryParams)


def contains_waybill_keyword(text: str) -> bool:
    """匹配“查询运单”“查询已签收运单”等同类问句，用于注入本轮运单工具提示词。"""
    compact = re.sub(r"\s+", "", text or "")
    if not compact:
        return False
    return any(pattern.search(compact) for pattern in WAYBILL_QUERY_PATTERNS)


def _join_address(region: Any, street: Any) -> str:
    parts = [str(part).strip() for part in (region, street) if str(part or "").strip()]
    return " ".join(parts)


def _map_note(raw: dict[str, Any]) -> DeliveryNoteCard:
    plate = f"{raw.get('vehicleCodePrefix') or ''}{raw.get('vehicleCodeSuffix') or ''}".strip()
    send_mobile = str(raw.get("sendContactMobile") or "")
    receive_mobile = str(raw.get("receiveContactMobile") or "")
    return DeliveryNoteCard(
        delivery_note_id=str(raw.get("deliveryNoteId") or ""),
        delivery_note_no=str(raw.get("deliveryNoteNo") or ""),
        vehicle_plate=plate,
        cargo=str(raw.get("cargo") or ""),
        send_address=_join_address(raw.get("sendAddress"), raw.get("sendAddressStreet")),
        receive_address=_join_address(raw.get("receiveAddress"), raw.get("receiveAddressStreet")),
        load_time=str(raw.get("loadTime") or ""),
        unload_time=str(raw.get("unLoadTime") or ""),
        send_contact_name=str(raw.get("sendContactName") or ""),
        send_contact_mobile=mask_phone(send_mobile) if send_mobile else "",
        receive_contact_name=str(raw.get("receiveContactName") or ""),
        receive_contact_mobile=mask_phone(receive_mobile) if receive_mobile else "",
        transport_status_name=str(raw.get("transportStatusName") or ""),
        audit_status_name=str(raw.get("auditStatusName") or ""),
        customer_receive_status_name=str(raw.get("customerReceiveStatusName") or ""),
    )


def _map_waybill(raw: dict[str, Any]) -> WaybillCard:
    notes_raw = raw.get("deliveryNoteList") or []
    notes = [_map_note(note) for note in notes_raw if isinstance(note, dict)]
    return WaybillCard(
        waybill_id=str(raw.get("waybillId") or ""),
        loading_order_no=str(raw.get("loadingOrderNo") or ""),
        logistics_name=str(raw.get("logisticsName") or ""),
        pay_status_name=str(raw.get("payStatusName") or ""),
        audit_status_name=str(raw.get("auditStatusName") or ""),
        delivery_notes=notes,
    )


def build_waybill_query(
    params: WaybillQueryParams | None = None,
    *,
    user_question: str = "",
    overrides: dict[str, Any] | None = None,
) -> WaybillQueryParams:
    query = parse_waybill_query(user_question, params or WaybillQueryParams())
    if overrides:
        query = merge_waybill_query(query, overrides)
    return normalize_waybill_query(query)


def query_waybills(
    params: WaybillQueryParams | None = None,
    *,
    user_question: str = "",
    overrides: dict[str, Any] | None = None,
) -> WaybillQueryResult:
    query = build_waybill_query(params, user_question=user_question, overrides=overrides)
    try:
        token = require_access_token()
    except PermissionError:
        return WaybillQueryResult(
            status="need_login",
            message="请先登录后再查询运单",
            query=query,
        )

    try:
        data = list_delivery_notes(token, query.to_gateway_body())
    except Wt4plAuthError:
        clear_session()
        return WaybillQueryResult(
            status="need_login",
            message="登录已失效，请重新登录后再查询运单",
            query=query,
        )
    except Wt4plError as exc:
        return WaybillQueryResult(
            status="error",
            message=str(exc) or "运单查询失败",
            query=query,
        )

    raw_items = data.get("objList") or []
    items = [_map_waybill(item) for item in raw_items if isinstance(item, dict)]
    total_count = int(data.get("totalCount") or len(items))
    current_page = int(data.get("currentPage") or query.page_index)
    total_page = int(data.get("totalPage") or 0)
    if not items:
        message = "没有查询到符合条件的运单"
    else:
        message = f"已查询到 {total_count} 条运单，当前展示第 {current_page} 页共 {len(items)} 条"
    return WaybillQueryResult(
        status="ok",
        message=message,
        total_count=total_count,
        current_page=current_page,
        total_page=total_page,
        items=items,
        query=query,
    )
