from pydantic import BaseModel, ConfigDict, Field


class TicketAssignmentUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    assigned_agent_id: int | None = Field(default=None, gt=0)