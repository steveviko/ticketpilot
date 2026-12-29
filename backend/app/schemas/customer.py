from datetime import datetime

from pydantic import BaseModel, ConfigDict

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
