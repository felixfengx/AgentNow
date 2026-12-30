"""运单查询参数：对齐 listByPage 文档字段，并从用户提问中提取筛选条件。"""

from __future__ import annotations

import re
from datetime import date, timedelta
from typing import Any

from pydantic import BaseModel, Field

from app.services.region_codes import looks_like_region_code, resolve_region_code

SELECT_CODE_PATTERN = re.compile(r"\b([ZSzs]\d{10,}(?:-\d+)?)\b")
PAGE_PATTERN = re.compile(r"第\s*(\d+)\s*页")
PAGE_SIZE_PATTERN = re.compile(r"(?:每页|pageSize|page_size)\s*(\d+)", re.IGNORECASE)
VEHICLE_ID_PATTERN = re.compile(
    r"(?:车辆\s*ID|车辆id|vehicleId|vehicle_id)\s*[:：]?\s*([A-Za-z0-9_-]{6,})",
    re.IGNORECASE,
)
PERSON_PATTERN = re.compile(r"(?:联系人|关联人|发货人|收货人)\s*[:：]?\s*([^\s，。,.、]{1,20})")
ISO_DATE_PATTERN = re.compile(r"(20\d{2})[-/.年](\d{1,2})[-/.月](\d{1,2})日?")
MONTH_DAY_PATTERN = re.compile(r"(?<!\d)(\d{1,2})月(\d{1,2})日")
FROM_TO_PATTERN = re.compile(
    r"从(?P<send>.+?)(?:发往|运到|送到|到|至)(?P<recv>.+?)(?:的|运单|订单|$)"
)
SEND_TO_PATTERN = re.compile(
    r"(?P<send>[\u4e00-\u9fff]{2,12})(?:发往|运到|送到)(?P<recv>[\u4e00-\u9fff]{2,12})"
)
SEND_PLACE_PATTERN = re.compile(
    r"(?:发货地|发货地址|起点|出发地|装货地)\s*[:：]?\s*([^\s，。,.、]{2,20})"
)
RECV_PLACE_PATTERN = re.compile(
    r"(?:收货地|收货地址|终点|目的地|卸货地)\s*[:：]?\s*([^\s，。,.、]{2,20})"
)

TRANSPORT_STATUS_ALIASES: tuple[tuple[int, tuple[str, ...]], ...] = (
    (4, ("已签收", "签收完成")),
    (3, ("已到达", "已抵达")),
    (2, ("待签收", "已装运", "运输中", "在途")),
    (1, ("待提货", "待装运", "未装运", "待提货的")),
)
PAY_STATUS_ALIASES: tuple[tuple[int, tuple[str, ...]], ...] = (
    (4, ("物流商结算",)),
    (3, ("已结款", "已结算", "结清")),
    (2, ("部分结款", "部分结算")),
    (1, ("未结款", "未结算", "未付款")),
)
AUDIT_STATUS_ALIASES: tuple[tuple[int, tuple[str, ...]], ...] = (
    (2, ("审核不通过", "审核未通过", "驳回")),
    (1, ("审核通过", "已审核")),
    (0, ("待审核", "未审核")),
)
ALL_STATUS_WORDS = ("全部运单", "所有运单", "全部状态", "不限状态", "所有状态")


class WaybillQueryParams(BaseModel):
    """对应 POST /app/api/deliveryNote/listByPage 的请求体。"""

    transport_status: int | None = Field(
        default=1,
        description="运输状态：1-待提货/待装运，2-待签收/已装运，3-已到达，4-已签收；空表示不限",
    )
    select_code: str = Field(default="", description="装车单号或运单号")
    pay_status: int | None = Field(
        default=None,
        description="结算状态：1-未结款，2-部分结款，3-已结款，4-物流商结算",
    )
    send_address: str = Field(default="", description="发货地，传 6 位行政区划代码")
    receive_address: str = Field(default="", description="收货地，传 6 位行政区划代码")
    relation_person: str = Field(default="", description="关联联系人")
    vehicle_id: str | None = Field(default=None, description="车辆 ID")
    load_time: str | None = Field(default=None, description="装货日期，YYYY-MM-DD")
    unload_time: str | None = Field(default=None, description="卸货日期，YYYY-MM-DD")
    load_time_plan: str | None = Field(default=None, description="计划装货日期，YYYY-MM-DD")
    unload_time_plan: str | None = Field(default=None, description="计划卸货日期，YYYY-MM-DD")
    busi_audit_status: int | None = Field(
        default=None,
        description="业务审核状态：0-待审核，1-审核通过，2-审核不通过",
    )
    page_index: int = Field(default=1, ge=1, description="页码，从 1 开始")
    page_size: int = Field(default=10, ge=1, le=50, description="每页条数")

    def to_gateway_body(self) -> dict[str, Any]:
        return {
            "transportStatus": self.transport_status,
            "selectCode": self.select_code,
            "payStatus": self.pay_status,
            "sendAddress": self.send_address,
            "receiveAddress": self.receive_address,
            "relationPerson": self.relation_person,
            "vehicleId": self.vehicle_id,
            "loadTime": self.load_time,
            "unloadTime": self.unload_time,
            "loadTimePlan": self.load_time_plan,
            "unloadTimePlan": self.unload_time_plan,
            "busiAuditStatus": self.busi_audit_status,
            "pageIndex": self.page_index,
            "pageSize": self.page_size,
        }


def _today() -> date:
    return date.today()


def _format_date(year: int, month: int, day: int) -> str | None:
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def _extract_dates(text: str) -> list[str]:
    found: list[str] = []
    for match in ISO_DATE_PATTERN.finditer(text):
        value = _format_date(int(match.group(1)), int(match.group(2)), int(match.group(3)))
        if value:
            found.append(value)
    if found:
        return found
    today = _today()
    if "今天" in text or "今日" in text:
        found.append(today.isoformat())
    if "昨天" in text or "昨日" in text:
        found.append((today - timedelta(days=1)).isoformat())
    if found:
        return found
    for match in MONTH_DAY_PATTERN.finditer(text):
        value = _format_date(today.year, int(match.group(1)), int(match.group(2)))
        if value:
            found.append(value)
    return found


def _match_alias(text: str, groups: tuple[tuple[int, tuple[str, ...]], ...]) -> int | None:
    for value, aliases in groups:
        if any(alias in text for alias in aliases):
            return value
    return None


def _normalize_address(value: str) -> str:
    raw = (value or "").strip()
    if not raw:
        return ""
    if looks_like_region_code(raw):
        return resolve_region_code(raw) or ""
    return resolve_region_code(raw) or ""


def _clean_place(value: str) -> str:
    return re.sub(r"(的运单|运单|订单|的)$", "", value.strip())


def parse_waybill_query(text: str, base: WaybillQueryParams | None = None) -> WaybillQueryParams:
    """把用户提问映射成 listByPage 参数；未提到的字段沿用默认值。"""
    params = (base or WaybillQueryParams()).model_copy()
    question = (text or "").strip()
    if not question:
        return normalize_waybill_query(params)

    if any(word in question for word in ALL_STATUS_WORDS):
        params.transport_status = None
    else:
        status = _match_alias(question, TRANSPORT_STATUS_ALIASES)
        if status is not None:
            params.transport_status = status

    pay_status = _match_alias(question, PAY_STATUS_ALIASES)
    if pay_status is not None:
        params.pay_status = pay_status

    audit_status = _match_alias(question, AUDIT_STATUS_ALIASES)
    if audit_status is not None:
        params.busi_audit_status = audit_status

    code_match = SELECT_CODE_PATTERN.search(question)
    if code_match:
        params.select_code = code_match.group(1).upper()

    page_match = PAGE_PATTERN.search(question)
    if page_match:
        params.page_index = max(1, int(page_match.group(1)))

    size_match = PAGE_SIZE_PATTERN.search(question)
    if size_match:
        params.page_size = min(50, max(1, int(size_match.group(1))))

    vehicle_match = VEHICLE_ID_PATTERN.search(question)
    if vehicle_match:
        params.vehicle_id = vehicle_match.group(1)

    person_match = PERSON_PATTERN.search(question)
    if person_match:
        person = person_match.group(1).strip().lstrip("是为")
        if person not in {"运单", "列表", "信息"}:
            params.relation_person = person

    send_place = ""
    recv_place = ""
    from_to = FROM_TO_PATTERN.search(question) or SEND_TO_PATTERN.search(question)
    if from_to:
        send_place = _clean_place(from_to.group("send"))
        recv_place = _clean_place(from_to.group("recv"))
    send_match = SEND_PLACE_PATTERN.search(question)
    recv_match = RECV_PLACE_PATTERN.search(question)
    if send_match:
        send_place = _clean_place(send_match.group(1))
    if recv_match:
        recv_place = _clean_place(recv_match.group(1))
    if send_place:
        params.send_address = send_place
    if recv_place:
        params.receive_address = recv_place

    dates = _extract_dates(question)
    if dates:
        first = dates[0]
        if "计划卸货" in question or "计划到达" in question:
            params.unload_time_plan = first
        elif "计划装货" in question or "计划发车" in question:
            params.load_time_plan = first
        elif "卸货" in question or "签收时间" in question:
            params.unload_time = first
        else:
            params.load_time = first

    return normalize_waybill_query(params)


def normalize_waybill_query(params: WaybillQueryParams) -> WaybillQueryParams:
    data = params.model_copy()
    data.send_address = _normalize_address(data.send_address)
    data.receive_address = _normalize_address(data.receive_address)
    data.select_code = data.select_code.strip()
    data.relation_person = data.relation_person.strip()
    if data.vehicle_id is not None:
        vehicle_id = data.vehicle_id.strip()
        data.vehicle_id = vehicle_id or None
    return data


def merge_waybill_query(
    base: WaybillQueryParams, overlay: dict[str, Any] | WaybillQueryParams
) -> WaybillQueryParams:
    payload = overlay.model_dump() if isinstance(overlay, WaybillQueryParams) else overlay
    updates = {key: value for key, value in payload.items() if value not in (None, "")}
    if "transport_status" in payload:
        updates["transport_status"] = payload["transport_status"]
    if "pay_status" in payload and payload["pay_status"] is None:
        updates.pop("pay_status", None)
    return normalize_waybill_query(base.model_copy(update=updates))
