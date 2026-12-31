from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class AssistantConversationRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    message: str = Field(min_length=1, max_length=8000)
    conversation_id: int | None = Field(default=None, gt=0)
    public_session_token: str | None = Field(
        default=None,
        min_length=43,
        max_length=128,
    )


class AssistantConversationResponse(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    conversation_id: int = Field(gt=0)
    response: str = Field(min_length=1, max_length=8000)
    public_session_token: str | None = Field(
        default=None,
        min_length=43,
        max_length=128,
    )


class AssistantMessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int = Field(gt=0)
    sender: Literal["user", "assistant"]
    content: str
    created_at: datetime


class AssistantConversationHistoryResponse(BaseModel):
    conversation_id: int = Field(gt=0)
    messages: list[AssistantMessageResponse]
