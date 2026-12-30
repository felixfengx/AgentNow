"""接口层的 Pydantic 请求和响应模型。前端用 openapi-typescript 据此生成 TS 类型。"""

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str = Field(examples=["ok"])
    version: str = Field(examples=["0.1.0"])
