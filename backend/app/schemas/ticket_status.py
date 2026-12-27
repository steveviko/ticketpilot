from pydantic import BaseModel

from backend.app.models.ticket import TicketStatus


class TicketStatusUpdate(BaseModel):
    status: TicketStatus