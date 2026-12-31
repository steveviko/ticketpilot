from datetime import UTC, datetime
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    String,
)
from sqlalchemy import Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.database import Base

if TYPE_CHECKING:
    from backend.app.models.assistant_message import AssistantMessage


class AssistantConversationOwnerType(StrEnum):
    PUBLIC = "public"
    CUSTOMER = "customer"
    AGENT = "agent"


class AssistantConversation(Base):
    __tablename__ = "assistant_conversations"

    __table_args__ = (
        CheckConstraint(
            """
            (
                owner_type = 'public'
                AND customer_id IS NULL
                AND agent_id IS NULL
                AND public_session_token_hash IS NOT NULL
            )
            OR
            (
                owner_type = 'customer'
                AND customer_id IS NOT NULL
                AND agent_id IS NULL
                AND public_session_token_hash IS NULL
            )
            OR
            (
                owner_type = 'agent'
                AND customer_id IS NULL
                AND agent_id IS NOT NULL
                AND public_session_token_hash IS NULL
            )
            """,
            name="ck_assistant_conversations_owner_valid",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    owner_type: Mapped[AssistantConversationOwnerType] = mapped_column(
        SQLEnum(
            AssistantConversationOwnerType,
            name="assistant_conversation_owner_type",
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

    customer_id: Mapped[int | None] = mapped_column(
        ForeignKey("customers.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )

    agent_id: Mapped[int | None] = mapped_column(
        ForeignKey("agents.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )

    public_session_token_hash: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True,
        unique=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
    )

    messages: Mapped[list["AssistantMessage"]] = relationship(
        back_populates="conversation",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="AssistantMessage.created_at",
    )
