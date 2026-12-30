"""查询运单工具：只做参数说明，业务交给 services.waybill。"""

from langchain.tools import tool

from app.services.waybill import query_waybills as query_waybills_service
from app.services.waybill_query import WaybillQueryParams


@tool
def query_waybills(
    user_question: str = "",
    page_index: int = 1,
    page_size: int = 10,
    transport_status: int | None = 1,
    select_code: str = "",
    pay_status: int | None = None,
    send_address: str = "",
    receive_address: str = "",
    relation_person: str = "",
    vehicle_id: str | None = None,
    load_time: str | None = None,
    unload_time: str | None = None,
    load_time_plan: str | None = None,
    unload_time_plan: str | None = None,
    busi_audit_status: int | None = None,
) -> str:
    """查询当前登录用户的运单列表。用户提到“查询运单”或要查看运单时必须调用本工具。

    把用户提问原文放到 user_question，服务会把其中的状态、单号、地点、联系人、日期映射到接口参数。
    也可直接填写下列字段，对应 POST /app/api/deliveryNote/listByPage：
    - transport_status: 运输状态。1 待提货/待装运，2 待签收/已装运，3 已到达，4 已签收；查全部时传空
    - select_code: 装车单号或运单号，例如 Z2026122900004、S2026122900004-01
    - pay_status: 结算状态。1 未结款，2 部分结款，3 已结款，4 物流商结算
    - send_address / receive_address: 发货地、收货地。可传地名如 郑州、邯郸，或 6 位行政区划代码
    - relation_person: 关联联系人
    - vehicle_id: 车辆 ID
    - load_time / unload_time: 装货、卸货日期，YYYY-MM-DD
    - load_time_plan / unload_time_plan: 计划装货、计划卸货日期，YYYY-MM-DD
    - busi_audit_status: 业务审核状态。0 待审核，1 审核通过，2 审核不通过
    - page_index / page_size: 分页，页码从 1 开始

    不要编造运单数据。若返回 need_login，告知用户先登录。
    """
    params = WaybillQueryParams(
        page_index=page_index,
        page_size=page_size,
        transport_status=transport_status,
        select_code=select_code,
        pay_status=pay_status,
        send_address=send_address,
        receive_address=receive_address,
        relation_person=relation_person,
        vehicle_id=vehicle_id,
        load_time=load_time,
        unload_time=unload_time,
        load_time_plan=load_time_plan,
        unload_time_plan=unload_time_plan,
        busi_audit_status=busi_audit_status,
    )
    result = query_waybills_service(params, user_question=user_question)
    return result.model_dump_json()
