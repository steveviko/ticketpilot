from pydantic import BaseModel

from backend.app.models.ticket import TicketPriority


class TicketPriorityUpdate(BaseModel):
    priority: TicketPriority