"""接口层的 Pydantic 请求和响应模型。前端用 openapi-typescript 据此生成 TS 类型。"""

from typing import Literal

from pydantic import BaseModel, Field, model_validator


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
