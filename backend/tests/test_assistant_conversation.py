
from sqlalchemy import CheckConstraint, inspect
from sqlalchemy import Enum as SQLEnum

from backend.app.models.assistant_conversation import (
    AssistantConversation,
)
from backend.app.models.assistant_message import AssistantMessage


def test_assistant_conversation_has_expected_columns():
    columns = inspect(AssistantConversation).columns

    assert set(columns.keys()) == {
        "id",
        "owner_type",
        "customer_id",
        "agent_id",
        "public_session_token_hash",
        "created_at",
        "updated_at",
    }


def test_assistant_conversation_id_is_primary_key():
    columns = inspect(AssistantConversation).columns

    assert columns["id"].primary_key is True


def test_assistant_conversation_owner_type_is_required_enum():
    columns = inspect(AssistantConversation).columns
    owner_type = columns["owner_type"]

    assert owner_type.nullable is False
    assert isinstance(owner_type.type, SQLEnum)
    assert owner_type.type.enums == ["public", "customer", "agent"]


def test_assistant_conversation_has_customer_foreign_key():
    column = inspect(AssistantConversation).columns["customer_id"]

    assert column.nullable is True
    assert any(
        foreign_key.target_fullname == "customers.id"
        for foreign_key in column.foreign_keys
    )


def test_assistant_conversation_has_agent_foreign_key():
    column = inspect(AssistantConversation).columns["agent_id"]

    assert column.nullable is True
    assert any(
        foreign_key.target_fullname == "agents.id"
        for foreign_key in column.foreign_keys
    )


def test_assistant_conversation_has_public_session_token_hash():
    column = inspect(AssistantConversation).columns[
        "public_session_token_hash"
    ]

    assert column.nullable is True
    assert column.type.length == 64
    assert column.unique is True


def test_assistant_conversation_has_owner_constraint():
    constraints = AssistantConversation.__table__.constraints

    owner_constraints = [
        constraint
        for constraint in constraints
        if isinstance(constraint, CheckConstraint)
    ]

    assert any(
        "customer_id" in str(constraint.sqltext)
        and "agent_id" in str(constraint.sqltext)
        and "public_session_token_hash" in str(constraint.sqltext)
        for constraint in owner_constraints
    )


def test_assistant_conversation_timestamps_are_required():
    columns = inspect(AssistantConversation).columns

    assert columns["created_at"].nullable is False
    assert columns["created_at"].default is not None

    assert columns["updated_at"].nullable is False
    assert columns["updated_at"].default is not None
    assert columns["updated_at"].onupdate is not None


def test_assistant_conversation_has_messages_relationship():
    relationships = inspect(AssistantConversation).relationships

    assert "messages" in relationships
    assert relationships["messages"].back_populates == "conversation"
    assert "delete-orphan" in relationships["messages"].cascade


def test_assistant_message_has_conversation_relationship():
    relationships = inspect(AssistantMessage).relationships

    assert "conversation" in relationships
    assert relationships["conversation"].back_populates == "messages"


def test_agent_is_available_for_conversation_ownership():
    assert "agents.id" in {
        foreign_key.target_fullname
        for foreign_key in inspect(
            AssistantConversation
        ).columns["agent_id"].foreign_keys
    }
