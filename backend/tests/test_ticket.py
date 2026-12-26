
from sqlalchemy import Enum as SQLEnum
from sqlalchemy import inspect

from backend.app.models.ticket import Ticket, TicketPriority, TicketStatus


def test_ticket_has_expected_columns():
    columns = inspect(Ticket).columns

    assert set(columns.keys()) == {
        "id",
        "customer_id",
        "assigned_agent_id",
        "subject",
        "description",
        "status",
        "priority",
        "created_at",
        "updated_at",
    }


def test_ticket_id_is_primary_key():
    columns = inspect(Ticket).columns

    assert columns["id"].primary_key is True


def test_ticket_requires_customer():
    columns = inspect(Ticket).columns

    assert columns["customer_id"].nullable is False
    assert any(
        foreign_key.target_fullname == "customers.id"
        for foreign_key in columns["customer_id"].foreign_keys
    )


def test_ticket_required_fields_cannot_be_null():
    columns = inspect(Ticket).columns

    assert columns["subject"].nullable is False
    assert columns["description"].nullable is False
    assert columns["status"].nullable is False
    assert columns["priority"].nullable is False


def test_ticket_status_defaults_to_open():
    columns = inspect(Ticket).columns

    assert columns["status"].default.arg == "open"


def test_ticket_priority_defaults_to_normal():
    columns = inspect(Ticket).columns

    assert columns["priority"].default.arg == "normal"


def test_ticket_timestamps_are_required():
    columns = inspect(Ticket).columns

    assert columns["created_at"].nullable is False
    assert columns["updated_at"].nullable is False
    assert columns["created_at"].default is not None
    assert columns["updated_at"].default is not None


def test_ticket_has_customer_relationship():
    relationships = inspect(Ticket).relationships

    assert "customer" in relationships
    assert relationships["customer"].back_populates == "tickets"

def test_ticket_status_uses_enum_type():
    column_type = inspect(Ticket).columns["status"].type

    assert isinstance(column_type, SQLEnum)
    assert column_type.native_enum is False
    assert column_type.create_constraint is False
    assert column_type.validate_strings is True


def test_ticket_status_stores_enum_values():
    column_type = inspect(Ticket).columns["status"].type

    assert column_type.enums == [
        "open",
        "in_progress",
        "waiting_on_customer",
        "resolved",
        "closed",
    ]


def test_ticket_priority_uses_enum_type():
    column_type = inspect(Ticket).columns["priority"].type

    assert isinstance(column_type, SQLEnum)
    assert column_type.native_enum is False
    assert column_type.create_constraint is False
    assert column_type.validate_strings is True

def test_ticket_has_named_enum_constraints():
    constraint_names = {
        constraint.name
        for constraint in Ticket.__table__.constraints
    }

    assert "ck_tickets_status_valid" in constraint_names
    assert "ck_tickets_priority_valid" in constraint_names

def test_ticket_priority_stores_enum_values():
    column_type = inspect(Ticket).columns["priority"].type

    assert column_type.enums == [
        "low",
        "normal",
        "high",
        "urgent",
    ]


def test_ticket_enum_defaults_are_valid_members():
    assert TicketStatus.OPEN.value == "open"
    assert TicketPriority.NORMAL.value == "normal"