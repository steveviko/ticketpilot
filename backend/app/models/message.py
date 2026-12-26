
from datetime import UTC, datetime
from enum import StrEnum

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Text,
)
from sqlalchemy import Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.database import Base
from backend.app.models.ticket import Ticket


class MessageAuthorType(StrEnum):
    CUSTOMER = "customer"
    AGENT = "agent"


class MessageVisibility(StrEnum):
    PUBLIC = "public"
    INTERNAL = "internal"


class Message(Base):
    __tablename__ = "messages"

    __table_args__ = (
        CheckConstraint(
            "author_type IN ('customer', 'agent')",
            name="ck_messages_author_type_valid",
        ),
        CheckConstraint(
            "visibility IN ('public', 'internal')",
            name="ck_messages_visibility_valid",
        ),
        CheckConstraint(
            "visibility != 'internal' OR author_type = 'agent'",
            name="ck_message_internal_note_requires_agent",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    ticket_id: Mapped[int] = mapped_column(
        ForeignKey("tickets.id"),
        nullable=False,
    )

    author_type: Mapped[MessageAuthorType] = mapped_column(
        SQLEnum(
            MessageAuthorType,
            name="message_author_type",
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

    visibility: Mapped[MessageVisibility] = mapped_column(
        SQLEnum(
            MessageVisibility,
            name="message_visibility",
            native_enum=False,
            create_constraint=False,
            validate_strings=True,
            values_callable=lambda enum_class: [
                member.value for member in enum_class
            ],
            length=20,
        ),
        nullable=False,
        default=MessageVisibility.PUBLIC.value,
    )

    body: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
    )

    ticket: Mapped[Ticket] = relationship(
        back_populates="messages",
    )
