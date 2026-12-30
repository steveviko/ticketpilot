
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


TicketCategory = Literal[
    "billing",
    "shipping",
    "bug",
    "other",
]


class TriageRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    subject: str = Field(min_length=1, max_length=200)
    body: str = Field(min_length=1, max_length=10000)
    customer_email: str | None = Field(default=None, max_length=320)
    order_id: str | None = Field(default=None, max_length=64)


class TriageResponse(BaseModel):
    category: TicketCategory | None
    tools_called: list[str]
    drafted_reply: str
    safety_limit_reached: bool
