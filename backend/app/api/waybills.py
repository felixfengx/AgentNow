"""运单查询接口：给登录后的前端弹窗复用，业务逻辑在 services。"""

from fastapi import APIRouter, HTTPException

from app.api.schemas import WaybillQueryRequest, WaybillQueryResponse
from app.services.session_store import get_session
from app.services.waybill import query_waybills
from app.services.waybill_query import WaybillQueryParams

router = APIRouter(prefix="/waybills", tags=["waybills"])


@router.post("/query", response_model=WaybillQueryResponse)
def query_waybill_page(request: WaybillQueryRequest) -> WaybillQueryResponse:
    if get_session() is None:
        raise HTTPException(status_code=401, detail="请先登录后再查询运单")
    payload = request.model_dump()
    user_question = str(payload.pop("user_question", "") or "")
    result = query_waybills(
        WaybillQueryParams.model_validate(payload),
        user_question=user_question,
    )
    return WaybillQueryResponse.model_validate(result.model_dump())
