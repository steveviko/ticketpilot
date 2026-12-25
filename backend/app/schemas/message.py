
from datetime import datetime

from pydantic import BaseModel, ConfigDict, field_validator

from backend.app.models.message import (
    MessageAuthorType,
    MessageVisibility,
)


class MessageCreate(BaseModel):
    body: str
    visibility: MessageVisibility

    @field_validator("body")
    @classmethod
    def validate_body(cls, value: str) -> str:
        cleaned_body = value.strip()

        if not cleaned_body:
            raise ValueError("Message body cannot be empty.")

        return cleaned_body


class MessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ticket_id: int
    author_type: MessageAuthorType
    visibility: MessageVisibility
    body: str
    created_at: datetime
