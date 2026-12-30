"""接口层的 Pydantic 请求和响应模型。前端用 openapi-typescript 据此生成 TS 类型。"""

from typing import Literal

from pydantic import BaseModel, Field, model_validator

from app.services.waybill import WaybillQueryResult


class HealthResponse(BaseModel):
    status: str = Field(examples=["ok"])
    version: str = Field(examples=["0.1.0"])


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(max_length=100_000)


class ChatRequest(BaseModel):
    thread_id: str | None = Field(default=None, max_length=128)
    messages: list[ChatMessage] = Field(min_length=1, max_length=200)

    @model_validator(mode="after")
    def last_message_is_user(self) -> "ChatRequest":
        last = self.messages[-1]
        if last.role != "user" or not last.content.strip():
            raise ValueError("最后一条消息必须是非空的用户消息")
        return self


class LoginRequest(BaseModel):
    phone: str = Field(min_length=1, max_length=20)
    message_code: str = Field(min_length=1, max_length=8)


class SessionResponse(BaseModel):
    logged_in: bool
    phone_masked: str = ""


class WaybillQueryRequest(BaseModel):
    """运单分页查询入参，字段对齐业务接口 /app/api/deliveryNote/listByPage。"""

    user_question: str = Field(default="", description="用户原话，服务会从中提取筛选条件")
    page_index: int = Field(default=1, ge=1, description="页码，从 1 开始")
    page_size: int = Field(default=10, ge=1, le=50, description="每页条数")
    transport_status: int | None = Field(
        default=1,
        description="运输状态：1-待提货/待装运，2-待签收/已装运，3-已到达，4-已签收；空表示不限",
    )
    select_code: str = Field(default="", description="装车单号或运单号")
    pay_status: int | None = Field(
        default=None,
        description="结算状态：1-未结款，2-部分结款，3-已结款，4-物流商结算",
    )
    send_address: str = Field(default="", description="发货地，地名或 6 位行政区划代码")
    receive_address: str = Field(default="", description="收货地，地名或 6 位行政区划代码")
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


class WaybillQueryResponse(WaybillQueryResult):
    """运单查询结果，供普通接口和前端弹窗使用。"""
