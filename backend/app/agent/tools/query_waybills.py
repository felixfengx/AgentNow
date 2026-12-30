"""查询运单工具：只做参数说明，业务交给 services.waybill。"""

from langchain.tools import tool

from app.services.waybill import query_waybills as query_waybills_service


@tool
def query_waybills(
    page_index: int = 1,
    page_size: int = 10,
    send_address: str = "",
    receive_address: str = "",
) -> str:
    """查询当前登录用户的运单列表。用户提到“查询运单”或要查看运单时必须调用本工具。
    不要编造运单数据。若返回 need_login，告知用户先登录。
    """
    result = query_waybills_service(
        page_index=page_index,
        page_size=page_size,
        send_address=send_address,
        receive_address=receive_address,
    )
    return result.model_dump_json()
