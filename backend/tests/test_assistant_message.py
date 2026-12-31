
from sqlalchemy import Enum as SQLEnum
from sqlalchemy import inspect

from backend.app.models.assistant_message import (
    AssistantMessage,
    AssistantMessageSender,
)


def test_assistant_message_has_expected_columns():
    columns = inspect(AssistantMessage).columns

    assert set(columns.keys()) == {
        "id",
        "conversation_id",
        "sender",
        "content",
        "created_at",
    }


def test_assistant_message_id_is_primary_key():
    columns = inspect(AssistantMessage).columns

    assert columns["id"].primary_key is True


def test_assistant_message_requires_conversation():
    column = inspect(AssistantMessage).columns["conversation_id"]

    assert column.nullable is False
    assert any(
        foreign_key.target_fullname == "assistant_conversations.id"
        for foreign_key in column.foreign_keys
    )


def test_assistant_message_sender_is_required_enum():
    column = inspect(AssistantMessage).columns["sender"]

    assert column.nullable is False
    assert isinstance(column.type, SQLEnum)
    assert column.type.enums == ["user", "assistant"]


def test_assistant_message_content_is_required():
    column = inspect(AssistantMessage).columns["content"]

    assert column.nullable is False


def test_assistant_message_created_at_is_required():
    column = inspect(AssistantMessage).columns["created_at"]

    assert column.nullable is False
    assert column.default is not None


def test_assistant_message_has_conversation_relationship():
    relationships = inspect(AssistantMessage).relationships

    assert "conversation" in relationships
    assert relationships["conversation"].back_populates == "messages"


def test_assistant_message_conversation_has_cascade_delete():
    foreign_keys = inspect(AssistantMessage).columns[
        "conversation_id"
    ].foreign_keys

    assert any(
        foreign_key.ondelete == "CASCADE"
        for foreign_key in foreign_keys
    )


def test_assistant_message_sender_enum_values():
    assert AssistantMessageSender.USER.value == "user"
    assert AssistantMessageSender.ASSISTANT.value == "assistant"
