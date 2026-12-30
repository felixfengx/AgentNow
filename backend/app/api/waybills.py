"""运单查询接口：给登录后的前端弹窗复用，业务逻辑在 services。"""

from fastapi import APIRouter

from app.api.schemas import WaybillQueryRequest, WaybillQueryResponse
from app.services.waybill import query_waybills

router = APIRouter(prefix="/waybills", tags=["waybills"])


@router.post("/query", response_model=WaybillQueryResponse)
def query_waybill_page(request: WaybillQueryRequest) -> WaybillQueryResponse:
    result = query_waybills(
        page_index=request.page_index,
        page_size=request.page_size,
        transport_status=request.transport_status,
        send_address=request.send_address,
        receive_address=request.receive_address,
    )
    return WaybillQueryResponse.model_validate(result.model_dump())
