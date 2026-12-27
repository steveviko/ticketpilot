
from sqlalchemy import CheckConstraint, inspect
from sqlalchemy import Enum as SQLEnum

from backend.app.models.ticket import Ticket
from backend.app.models.ticket_event import (
    TicketEvent,
    TicketEventActorType,
    TicketEventType,
)


def test_ticket_event_has_expected_columns():
    columns = inspect(TicketEvent).columns

    assert set(columns.keys()) == {
        "id",
        "ticket_id",
        "actor_id",
        "event_type",
        "old_value",
        "new_value",
        "actor_type",
        "created_at",
    }


def test_ticket_event_id_is_primary_key():
    columns = inspect(TicketEvent).columns

    assert columns["id"].primary_key is True


def test_ticket_event_requires_ticket():
    columns = inspect(TicketEvent).columns

    assert columns["ticket_id"].nullable is False
    assert any(
        foreign_key.target_fullname == "tickets.id"
        for foreign_key in columns["ticket_id"].foreign_keys
    )


def test_ticket_event_required_fields_cannot_be_null():
    columns = inspect(TicketEvent).columns

    assert columns["event_type"].nullable is False
    assert columns["old_value"].nullable is True
    assert columns["new_value"].nullable is True
    assert columns["actor_type"].nullable is False
    assert columns["created_at"].nullable is False


def test_ticket_event_type_uses_enum():
    column_type = inspect(TicketEvent).columns["event_type"].type

    assert isinstance(column_type, SQLEnum)
    assert column_type.enums == [
        "created",
        "status_changed",
        "priority_changed",
        "assigned",
    ]


def test_ticket_event_actor_type_uses_enum():
    column_type = inspect(TicketEvent).columns["actor_type"].type

    assert isinstance(column_type, SQLEnum)
    assert column_type.enums == ["agent", "system"]


def test_ticket_event_constraint_allows_all_event_types():
    constraints = TicketEvent.__table__.constraints

    event_type_constraint = next(
        constraint
        for constraint in constraints
        if isinstance(constraint, CheckConstraint)
        and constraint.name == "ck_ticket_events_event_type_valid"
    )

    constraint_sql = str(event_type_constraint.sqltext)

    assert "'created'" in constraint_sql
    assert "'status_changed'" in constraint_sql
    assert "'priority_changed'" in constraint_sql
    assert "'assigned'" in constraint_sql

def test_ticket_event_created_at_has_default():
    columns = inspect(TicketEvent).columns

    assert columns["created_at"].default is not None


def test_ticket_event_has_ticket_relationship():
    relationships = inspect(TicketEvent).relationships

    assert "ticket" in relationships
    assert relationships["ticket"].back_populates == "events"


def test_ticket_has_events_relationship():
    relationships = inspect(Ticket).relationships

    assert "events" in relationships
    assert relationships["events"].back_populates == "ticket"


def test_ticket_event_enum_values():
    assert [event.value for event in TicketEventType] == [
        "created",
        "status_changed",
        "priority_changed",
        "assigned",
    ]

    assert [actor.value for actor in TicketEventActorType] == [
        "agent",
        "system",
    ]
