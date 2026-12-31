
from datetime import UTC, datetime

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.database import Base
from backend.app.dependencies import AssistantIdentity
from backend.app.models.agent import Agent, AgentRole
from backend.app.models.customer import Customer
from backend.app.models.message import (
    Message,
    MessageAuthorType,
    MessageVisibility,
)
from backend.app.models.ticket import Ticket, TicketPriority, TicketStatus
from backend.app.tools.assistant_tools import (
    build_assistant_tool_registry,
)


@pytest.fixture
def db_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _record):
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    testing_session_factory = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
    )

    Base.metadata.create_all(bind=engine)
    db = testing_session_factory()

    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture
def customer(db_session):
    record = Customer(
        full_name="Jane Doe",
        email="jane@example.com",
        password_hash="test-password-hash",
    )
    db_session.add(record)
    db_session.commit()
    db_session.refresh(record)
    return record


@pytest.fixture
def another_customer(db_session):
    record = Customer(
        full_name="John Doe",
        email="john@example.com",
        password_hash="another-password-hash",
    )
    db_session.add(record)
    db_session.commit()
    db_session.refresh(record)
    return record


@pytest.fixture
def agent(db_session):
    record = Agent(
        full_name="Test Agent",
        email="agent@example.com",
        password_hash="test-agent-password-hash",
        is_active=True,
        role=AgentRole.AGENT,
    )
    db_session.add(record)
    db_session.commit()
    db_session.refresh(record)
    return record


@pytest.fixture
def sample_tickets(db_session, customer, another_customer):
    first = Ticket(
        customer_id=customer.id,
        subject="My delivery is late",
        description="My parcel has not arrived.",
        status=TicketStatus.OPEN,
        priority=TicketPriority.HIGH,
    )

    second = Ticket(
        customer_id=customer.id,
        subject="Payment issue",
        description="I was charged twice.",
        status=TicketStatus.IN_PROGRESS,
        priority=TicketPriority.NORMAL,
    )

    third = Ticket(
        customer_id=another_customer.id,
        subject="Another customer's ticket",
        description="This belongs to another account.",
        status=TicketStatus.OPEN,
        priority=TicketPriority.URGENT,
    )

    db_session.add_all([first, second, third])
    db_session.commit()

    for ticket in (first, second, third):
        db_session.refresh(ticket)

    return first, second, third


@pytest.fixture
def sample_messages(db_session, sample_tickets):
    first_ticket, _, _ = sample_tickets

    messages = [
        Message(
            ticket_id=first_ticket.id,
            author_type=MessageAuthorType.CUSTOMER,
            visibility=MessageVisibility.PUBLIC,
            body="My delivery has not arrived.",
            created_at=datetime(2026, 12, 25, 8, 0, tzinfo=UTC),
        ),
        Message(
            ticket_id=first_ticket.id,
            author_type=MessageAuthorType.AGENT,
            visibility=MessageVisibility.PUBLIC,
            body="We are investigating your delivery.",
            created_at=datetime(2026, 12, 25, 8, 10, tzinfo=UTC),
        ),
        Message(
            ticket_id=first_ticket.id,
            author_type=MessageAuthorType.AGENT,
            visibility=MessageVisibility.INTERNAL,
            body="Internal investigation: contact delivery provider.",
            created_at=datetime(2026, 12, 25, 8, 15, tzinfo=UTC),
        ),
    ]

    db_session.add_all(messages)
    db_session.commit()


def test_public_identity_has_no_private_tools(db_session):
    identity = AssistantIdentity(
        role="public",
        account_id=None,
    )

    registry = build_assistant_tool_registry(identity, db_session)

    assert registry == {}


def test_customer_registry_contains_only_customer_tools(
    db_session,
    customer,
):
    identity = AssistantIdentity(
        role="customer",
        account_id=customer.id,
    )

    registry = build_assistant_tool_registry(identity, db_session)

    assert set(registry) == {
        "get_my_tickets",
        "get_my_ticket",
        "get_my_ticket_messages",
    }

    assert "list_tickets" not in registry
    assert "get_ticket" not in registry
    assert "lookup_order_status" not in registry
    assert "check_refund_eligibility" not in registry


def test_agent_registry_contains_agent_tools(
    db_session,
    agent,
):
    identity = AssistantIdentity(
        role="agent",
        account_id=agent.id,
    )

    registry = build_assistant_tool_registry(identity, db_session)

    assert set(registry) == {
        "list_tickets",
        "get_ticket",
        "get_ticket_messages",
        "lookup_order_status",
        "check_refund_eligibility",
        "classify_ticket_category",
    }


def test_customer_can_only_list_own_tickets(
    db_session,
    customer,
    sample_tickets,
):
    identity = AssistantIdentity(
        role="customer",
        account_id=customer.id,
    )

    registry = build_assistant_tool_registry(identity, db_session)

    result = registry["get_my_tickets"]()

    assert len(result) == 2
    assert {
        ticket["subject"] for ticket in result
    } == {
        "My delivery is late",
        "Payment issue",
    }

    assert all(
        ticket["customer_id"] == customer.id
        for ticket in result
    )


def test_customer_cannot_access_another_customers_ticket(
    db_session,
    customer,
    sample_tickets,
):
    _, _, another_customers_ticket = sample_tickets

    identity = AssistantIdentity(
        role="customer",
        account_id=customer.id,
    )

    registry = build_assistant_tool_registry(identity, db_session)

    result = registry["get_my_ticket"](
        ticket_id=another_customers_ticket.id,
    )

    assert result["found"] is False


def test_customer_can_access_own_ticket(
    db_session,
    customer,
    sample_tickets,
):
    own_ticket, _, _ = sample_tickets

    identity = AssistantIdentity(
        role="customer",
        account_id=customer.id,
    )

    registry = build_assistant_tool_registry(identity, db_session)

    result = registry["get_my_ticket"](
        ticket_id=own_ticket.id,
    )

    assert result["found"] is True
    assert result["ticket"]["id"] == own_ticket.id
    assert result["ticket"]["subject"] == "My delivery is late"


def test_customer_ticket_messages_exclude_internal_notes(
    db_session,
    customer,
    sample_tickets,
    sample_messages,
):
    own_ticket, _, _ = sample_tickets

    identity = AssistantIdentity(
        role="customer",
        account_id=customer.id,
    )

    registry = build_assistant_tool_registry(identity, db_session)

    result = registry["get_my_ticket_messages"](
        ticket_id=own_ticket.id,
    )

    assert result["found"] is True
    assert len(result["messages"]) == 2

    assert all(
        message["visibility"] == "public"
        for message in result["messages"]
    )

    assert all(
        "Internal investigation" not in message["body"]
        for message in result["messages"]
    )


def test_customer_cannot_read_another_customers_messages(
    db_session,
    customer,
    sample_tickets,
    sample_messages,
):
    _, _, another_customers_ticket = sample_tickets

    identity = AssistantIdentity(
        role="customer",
        account_id=customer.id,
    )

    registry = build_assistant_tool_registry(identity, db_session)

    result = registry["get_my_ticket_messages"](
        ticket_id=another_customers_ticket.id,
    )

    assert result["found"] is False


def test_agent_can_list_tickets_across_customers(
    db_session,
    agent,
    sample_tickets,
):
    identity = AssistantIdentity(
        role="agent",
        account_id=agent.id,
    )

    registry = build_assistant_tool_registry(identity, db_session)

    result = registry["list_tickets"]()

    assert len(result) == 3
    assert {
        ticket["subject"] for ticket in result
    } == {
        "My delivery is late",
        "Payment issue",
        "Another customer's ticket",
    }


def test_agent_can_read_internal_ticket_messages(
    db_session,
    agent,
    sample_tickets,
    sample_messages,
):
    own_ticket, _, _ = sample_tickets

    identity = AssistantIdentity(
        role="agent",
        account_id=agent.id,
    )

    registry = build_assistant_tool_registry(identity, db_session)

    result = registry["get_ticket_messages"](
        ticket_id=own_ticket.id,
    )

    assert result["found"] is True
    assert len(result["messages"]) == 3

    assert any(
        message["visibility"] == "internal"
        for message in result["messages"]
    )


def test_agent_can_use_demo_order_tools(
    db_session,
    agent,
):
    identity = AssistantIdentity(
        role="agent",
        account_id=agent.id,
    )

    registry = build_assistant_tool_registry(identity, db_session)

    order = registry["lookup_order_status"](
        order_id="ORD-1001",
    )

    refund = registry["check_refund_eligibility"](
        order_id="ORD-1002",
    )

    assert order["found"] is True
    assert order["status"] == "shipped"

    assert refund["found"] is True
    assert refund["eligible"] is True


def test_customer_cannot_use_demo_order_tools(
    db_session,
    customer,
):
    identity = AssistantIdentity(
        role="customer",
        account_id=customer.id,
    )

    registry = build_assistant_tool_registry(identity, db_session)

    assert "lookup_order_status" not in registry
    assert "check_refund_eligibility" not in registry
