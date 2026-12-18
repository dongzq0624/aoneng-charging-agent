from uuid import UUID

from pydantic import BaseModel, Field, model_validator


class ChatRequest(BaseModel):
    """基础对话请求"""

    thread_id: UUID
    message: str | None = Field(default=None, min_length=1)
    decision: dict | None = None

    @model_validator(mode="after")
    def validate_payload(self):
        if not self.message and self.decision is None:
            raise ValueError("message 和 decision 不能同时为空")
        return self
