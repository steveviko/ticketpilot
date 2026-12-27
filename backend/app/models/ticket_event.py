from datetime import UTC, datetime
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String
from sqlalchemy import Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.database import Base
from backend.app.models.ticket import Ticket

if TYPE_CHECKING:
    from backend.app.models.agent import Agent

class TicketEventType(StrEnum):
    CREATED = "created"
    STATUS_CHANGED = "status_changed"
    PRIORITY_CHANGED = "priority_changed"
    ASSIGNED = "assigned"


class TicketEventActorType(StrEnum):
    AGENT = "agent"
    SYSTEM = "system"


class TicketEvent(Base):
    __tablename__ = "ticket_events"

    __table_args__ = (
        CheckConstraint(
            "event_type IN "
            "('created', 'status_changed', 'priority_changed', 'assigned')",
            name="ck_ticket_events_event_type_valid",
        ),
        CheckConstraint(
            "actor_type IN ('agent', 'system')",
            name="ck_ticket_events_actor_type_valid",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    ticket_id: Mapped[int] = mapped_column(
        ForeignKey("tickets.id"),
        nullable=False,
    )

    actor_id: Mapped[int | None] = mapped_column(
        ForeignKey("agents.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    event_type: Mapped[TicketEventType] = mapped_column(
        SQLEnum(
            TicketEventType,
            name="ticket_event_type",
            native_enum=False,
            create_constraint=False,
            validate_strings=True,
            values_callable=lambda enum_class: [
                member.value for member in enum_class
            ],
            length=30,
        ),
        nullable=False,
    )

    old_value: Mapped[str] = mapped_column(
        String(30),
        nullable=True,
    )

    new_value: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True,
    )

    actor_type: Mapped[TicketEventActorType] = mapped_column(
        SQLEnum(
            TicketEventActorType,
            name="ticket_event_actor_type",
            native_enum=False,
            create_constraint=False,
            validate_strings=True,
            values_callable=lambda enum_class: [
                member.value for member in enum_class
            ],
            length=20,
        ),
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
    )

    ticket: Mapped[Ticket] = relationship(
        back_populates="events",
    )

    actor: Mapped["Agent | None"] = relationship(
        foreign_keys=[actor_id],
    )