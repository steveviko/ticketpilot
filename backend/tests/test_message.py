
from sqlalchemy import Enum as SQLEnum
from sqlalchemy import inspect

from backend.app.models.message import (
    Message,
)
from backend.app.models.ticket import Ticket


def test_message_has_expected_columns():
    columns = inspect(Message).columns

    assert set(columns.keys()) == {
        "id",
        "ticket_id",
        "author_type",
        "visibility",
        "body",
        "created_at",
    }


def test_message_id_is_primary_key():
    columns = inspect(Message).columns

    assert columns["id"].primary_key is True


def test_message_requires_ticket():
    columns = inspect(Message).columns

    assert columns["ticket_id"].nullable is False
    assert any(
        foreign_key.target_fullname == "tickets.id"
        for foreign_key in columns["ticket_id"].foreign_keys
    )


def test_message_required_fields_cannot_be_null():
    columns = inspect(Message).columns

    assert columns["author_type"].nullable is False
    assert columns["visibility"].nullable is False
    assert columns["body"].nullable is False
    assert columns["created_at"].nullable is False


def test_message_author_type_uses_enum():
    column_type = inspect(Message).columns["author_type"].type

    assert isinstance(column_type, SQLEnum)
    assert column_type.enums == ["customer", "agent"]


def test_message_visibility_uses_enum():
    column_type = inspect(Message).columns["visibility"].type

    assert isinstance(column_type, SQLEnum)
    assert column_type.enums == ["public", "internal"]


def test_message_defaults_to_public_visibility():
    columns = inspect(Message).columns

    assert columns["visibility"].default.arg == "public"


def test_message_created_at_has_default():
    columns = inspect(Message).columns

    assert columns["created_at"].default is not None


def test_message_has_internal_note_constraint():
    constraints = Message.__table__.constraints

    check_constraints = [
        constraint
        for constraint in constraints
        if constraint.__class__.__name__ == "CheckConstraint"
    ]

    assert any(
        "internal" in str(constraint.sqltext)
        and "agent" in str(constraint.sqltext)
        for constraint in check_constraints
    )

def test_message_has_ticket_relationship():
    relationships = inspect(Message).relationships

    assert "ticket" in relationships
    assert relationships["ticket"].back_populates == "messages"


def test_ticket_has_messages_relationship():
    relationships = inspect(Ticket).relationships

    assert "messages" in relationships
    assert relationships["messages"].back_populates == "ticket"