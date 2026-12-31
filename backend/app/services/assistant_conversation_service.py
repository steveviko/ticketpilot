import hashlib
import secrets
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models.assistant_conversation import (
    AssistantConversation,
    AssistantConversationOwnerType,
)
from backend.app.models.assistant_message import (
    AssistantMessage,
    AssistantMessageSender,
)


class AssistantConversationAccessError(Exception):
    """Raised when a requester cannot access an assistant conversation."""


def _normalize_owner_type(
    owner_type: AssistantConversationOwnerType | str,
) -> AssistantConversationOwnerType:
    """Validate and normalize a conversation owner type."""
    try:
        return AssistantConversationOwnerType(owner_type)
    except ValueError:
        raise ValueError("Invalid assistant conversation owner type.") from None


def _hash_public_session_token(session_token: str) -> str:
    """Return the SHA-256 hash of a public session token."""
    return hashlib.sha256(
        session_token.encode("utf-8")
    ).hexdigest()


def _validate_account_id(account_id: int | None) -> int:
    """Require a positive account ID for authenticated owners."""
    if (
        isinstance(account_id, bool)
        or not isinstance(account_id, int)
        or account_id <= 0
    ):
        raise ValueError(
            "A positive account ID is required for this owner type."
        )

    return account_id


def create_conversation(
    db: Session,
    owner_type: AssistantConversationOwnerType | str,
    account_id: int | None = None,
) -> tuple[AssistantConversation, str | None]:
    """Create a conversation and return its public token when applicable."""
    normalized_owner_type = _normalize_owner_type(owner_type)

    session_token: str | None = None
    customer_id: int | None = None
    agent_id: int | None = None
    token_hash: str | None = None

    if normalized_owner_type == AssistantConversationOwnerType.PUBLIC:
        if account_id is not None:
            raise ValueError(
                "Public conversations cannot have an account ID."
            )

        session_token = secrets.token_urlsafe(32)
        token_hash = _hash_public_session_token(session_token)

    elif normalized_owner_type == AssistantConversationOwnerType.CUSTOMER:
        customer_id = _validate_account_id(account_id)

    elif normalized_owner_type == AssistantConversationOwnerType.AGENT:
        agent_id = _validate_account_id(account_id)

    conversation = AssistantConversation(
        owner_type=normalized_owner_type,
        customer_id=customer_id,
        agent_id=agent_id,
        public_session_token_hash=token_hash,
    )

    try:
        db.add(conversation)
        db.commit()
        db.refresh(conversation)
    except Exception:
        db.rollback()
        raise

    return conversation, session_token


def get_conversation(
    db: Session,
    conversation_id: int,
    owner_type: AssistantConversationOwnerType | str,
    account_id: int | None = None,
    public_session_token: str | None = None,
) -> AssistantConversation:
    """Retrieve a conversation only when its owner is authorized."""
    normalized_owner_type = _normalize_owner_type(owner_type)

    if (
        isinstance(conversation_id, bool)
        or not isinstance(conversation_id, int)
        or conversation_id <= 0
    ):
        raise AssistantConversationAccessError(
            "Assistant conversation not found."
        )

    conversation = db.get(AssistantConversation, conversation_id)

    if conversation is None or conversation.owner_type != normalized_owner_type:
        raise AssistantConversationAccessError(
            "Assistant conversation not found."
        )

    if normalized_owner_type == AssistantConversationOwnerType.PUBLIC:
        if account_id is not None or not public_session_token:
            raise AssistantConversationAccessError(
                "Assistant conversation not found."
            )

        supplied_hash = _hash_public_session_token(public_session_token)
        stored_hash = conversation.public_session_token_hash

        if (
            stored_hash is None
            or not secrets.compare_digest(supplied_hash, stored_hash)
        ):
            raise AssistantConversationAccessError(
                "Assistant conversation not found."
            )

    elif normalized_owner_type == AssistantConversationOwnerType.CUSTOMER:
        if public_session_token is not None:
            raise AssistantConversationAccessError(
                "Assistant conversation not found."
            )

        try:
            requester_id = _validate_account_id(account_id)
        except ValueError:
            raise AssistantConversationAccessError(
                "Assistant conversation not found."
            ) from None

        if conversation.customer_id != requester_id:
            raise AssistantConversationAccessError(
                "Assistant conversation not found."
            )

    elif normalized_owner_type == AssistantConversationOwnerType.AGENT:
        if public_session_token is not None:
            raise AssistantConversationAccessError(
                "Assistant conversation not found."
            )

        try:
            requester_id = _validate_account_id(account_id)
        except ValueError:
            raise AssistantConversationAccessError(
                "Assistant conversation not found."
            ) from None

        if conversation.agent_id != requester_id:
            raise AssistantConversationAccessError(
                "Assistant conversation not found."
            )

    return conversation


def add_message(
    db: Session,
    conversation_id: int,
    sender: AssistantMessageSender | str,
    content: str,
    owner_type: AssistantConversationOwnerType | str,
    account_id: int | None = None,
    public_session_token: str | None = None,
) -> AssistantMessage:
    """Add a message after verifying conversation ownership."""
    conversation = get_conversation(
        db,
        conversation_id=conversation_id,
        owner_type=owner_type,
        account_id=account_id,
        public_session_token=public_session_token,
    )

    try:
        normalized_sender = AssistantMessageSender(sender)
    except ValueError:
        raise ValueError("Invalid assistant message sender.") from None

    if not isinstance(content, str) or not content.strip():
        raise ValueError("Assistant message content cannot be empty.")

    message = AssistantMessage(
        conversation_id=conversation.id,
        sender=normalized_sender,
        content=content.strip(),
    )

    try:
        db.add(message)
        db.commit()
        db.refresh(message)
    except Exception:
        db.rollback()
        raise

    return message


def get_conversation_messages(
    db: Session,
    conversation_id: int,
    owner_type: AssistantConversationOwnerType | str,
    account_id: int | None = None,
    public_session_token: str | None = None,
) -> Sequence[AssistantMessage]:
    """Return conversation messages in chronological order."""
    conversation = get_conversation(
        db,
        conversation_id=conversation_id,
        owner_type=owner_type,
        account_id=account_id,
        public_session_token=public_session_token,
    )

    statement = (
        select(AssistantMessage)
        .where(AssistantMessage.conversation_id == conversation.id)
        .order_by(
            AssistantMessage.created_at.asc(),
            AssistantMessage.id.asc(),
        )
    )

    return list(db.scalars(statement).all())


def delete_conversation(
    db: Session,
    conversation_id: int,
    owner_type: AssistantConversationOwnerType | str,
    account_id: int | None = None,
    public_session_token: str | None = None,
) -> None:
    """Delete a conversation after verifying ownership."""
    conversation = get_conversation(
        db,
        conversation_id=conversation_id,
        owner_type=owner_type,
        account_id=account_id,
        public_session_token=public_session_token,
    )

    try:
        db.delete(conversation)
        db.commit()
    except Exception:
        db.rollback()
        raise