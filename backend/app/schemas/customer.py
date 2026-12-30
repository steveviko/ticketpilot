from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from backend.app.models.ticket import TicketPriority, TicketStatus


class CustomerResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: str
    phone: str | None
    created_at: datetime
    ticket_count: int


class CustomerListResponse(BaseModel):
    items: list[CustomerResponse]
    total: int
    limit: int
    offset: int


class CustomerDashboardProfile(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: str
    phone: str | None
    created_at: datetime


class CustomerDashboardTicket(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    subject: str
    status: TicketStatus
    priority: TicketPriority
    created_at: datetime
    updated_at: datetime


class CustomerDashboardResponse(BaseModel):
    customer: CustomerDashboardProfile
    total_tickets: int
    ticket_counts: dict[str, int]
    recent_tickets: list[CustomerDashboardTicket]


class CustomerTicketCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    subject: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1)
    priority: TicketPriority = TicketPriority.NORMAL

    @field_validator("subject", "description")
    @classmethod
    def strip_and_validate_text(cls, value: str) -> str:
        cleaned_value = value.strip()

        if not cleaned_value:
            raise ValueError("This field cannot be blank.")

        return cleaned_value


class CustomerTicketSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    subject: str
    status: TicketStatus
    priority: TicketPriority
    created_at: datetime
    updated_at: datetime


class CustomerTicketListResponse(BaseModel):
    items: list[CustomerTicketSummary]
    total: int
    limit: int
    offset: int
