from datetime import UTC, datetime
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Text,
)
from sqlalchemy import Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.database import Base

if TYPE_CHECKING:
    from backend.app.models.assistant_conversation import (
        AssistantConversation,
    )


class AssistantMessageSender(StrEnum):
    USER = "user"
    ASSISTANT = "assistant"


class AssistantMessage(Base):
    __tablename__ = "assistant_messages"

    __table_args__ = (
        CheckConstraint(
            "sender IN ('user', 'assistant')",
            name="ck_assistant_messages_sender_valid",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    conversation_id: Mapped[int] = mapped_column(
        ForeignKey("assistant_conversations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    sender: Mapped[AssistantMessageSender] = mapped_column(
        SQLEnum(
            AssistantMessageSender,
            name="assistant_message_sender",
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

    content: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
    )

    conversation: Mapped["AssistantConversation"] = relationship(
        back_populates="messages",
    )
