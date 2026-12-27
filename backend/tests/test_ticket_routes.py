from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.database import Base
from backend.app.dependencies import get_current_agent, get_db
from backend.app.main import app
from backend.app.models.agent import Agent, AgentRole
from backend.app.models.customer import Customer
from backend.app.models.message import (
    Message,
    MessageAuthorType,
    MessageVisibility,
)
from backend.app.models.ticket import Ticket, TicketPriority, TicketStatus
from backend.app.models.ticket_event import (
    TicketEvent,
    TicketEventActorType,
    TicketEventType,
)


@pytest.fixture
def db_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    TestingSessionLocal = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
    )

    Base.metadata.create_all(bind=engine)

    db = TestingSessionLocal()

    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture
def client(db_session):
    previous_overrides = app.dependency_overrides.copy()

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(previous_overrides)


@pytest.fixture
def agent_client(db_session):
    previous_overrides = app.dependency_overrides.copy()

    agent = Agent(
        full_name="Test Agent",
        email="test-agent@example.com",
        password_hash="test-password-hash",
        is_active=True,
        role=AgentRole.AGENT,
    )

    db_session.add(agent)
    db_session.commit()
    db_session.refresh(agent)

    def override_get_db():
        yield db_session

    def override_get_current_agent():
        return agent

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_agent] = (
        override_get_current_agent
    )

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(previous_overrides)

@pytest.fixture
def sample_tickets(db_session):
    db = db_session

    customer = Customer(
        full_name="Jane Doe",
        email="jane@example.com",
        phone="+256700000000",
    )
    db.add(customer)
    db.flush()

    now = datetime.now(UTC)

    tickets = [
        Ticket(
            customer_id=customer.id,
            subject="First ticket",
            description="First issue",
            status=TicketStatus.OPEN,
            priority=TicketPriority.NORMAL,
            created_at=now - timedelta(days=2),
            updated_at=now - timedelta(days=2),
        ),
        Ticket(
            customer_id=customer.id,
            subject="Second ticket",
            description="Second issue",
            status=TicketStatus.IN_PROGRESS,
            priority=TicketPriority.HIGH,
            created_at=now - timedelta(days=1),
            updated_at=now - timedelta(days=1),
        ),
        Ticket(
            customer_id=customer.id,
            subject="Third ticket",
            description="Third issue",
            status=TicketStatus.OPEN,
            priority=TicketPriority.URGENT,
            created_at=now,
            updated_at=now,
        ),
    ]

    db.add_all(tickets)
    db.commit()


@pytest.fixture
def sample_messages(db_session, sample_tickets):
    db = db_session

    messages = [
        Message(
            ticket_id=3,
            author_type=MessageAuthorType.CUSTOMER,
            visibility=MessageVisibility.PUBLIC,
            body="My order has not arrived.",
            created_at=datetime(2026, 12, 25, 8, 0, tzinfo=UTC),
        ),
        Message(
            ticket_id=3,
            author_type=MessageAuthorType.AGENT,
            visibility=MessageVisibility.PUBLIC,
            body="We are investigating your order.",
            created_at=datetime(2026, 12, 25, 8, 10, tzinfo=UTC),
        ),
        Message(
            ticket_id=3,
            author_type=MessageAuthorType.AGENT,
            visibility=MessageVisibility.INTERNAL,
            body="Check the delivery provider's tracking records.",
            created_at=datetime(2026, 12, 25, 8, 15, tzinfo=UTC),
        ),
    ]

    db.add_all(messages)
    db.commit()


def test_list_tickets_returns_ticket_details_and_customer(
    agent_client,
    sample_tickets,
):
    response = agent_client.get("/api/v1/tickets")

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 3
    assert data["limit"] == 20
    assert data["offset"] == 0

    assert data["items"][0]["subject"] == "Third ticket"
    assert data["items"][0]["status"] == "open"
    assert data["items"][0]["priority"] == "urgent"

    assert data["items"][0]["customer"] == {
        "id": 1,
        "full_name": "Jane Doe",
        "email": "jane@example.com",
    }


def test_list_tickets_returns_empty_list_when_no_tickets_exist(agent_client):
    response = agent_client.get("/api/v1/tickets")

    assert response.status_code == 200
    assert response.json() == {
        "items": [],
        "total": 0,
        "limit": 20,
        "offset": 0,
    }


def test_create_ticket_creates_customer_and_ticket(
    agent_client,
    db_session,
):
    response = agent_client.post(
        "/api/v1/tickets",
        json={
            "customer": {
                "full_name": "John Doe",
                "email": "john@example.com",
                "phone": "+256700000001",
            },
            "subject": "Unable to access my account",
            "description": "I cannot log into my account.",
            "priority": "high",
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["subject"] == "Unable to access my account"
    assert data["description"] == "I cannot log into my account."
    assert data["status"] == "open"
    assert data["priority"] == "high"
    assert data["customer"]["full_name"] == "John Doe"
    assert data["customer"]["email"] == "john@example.com"

    customer_count = db_session.scalar(
        select(func.count()).select_from(Customer)
    )
    ticket_count = db_session.scalar(
        select(func.count()).select_from(Ticket)
    )

    assert customer_count == 1
    assert ticket_count == 1


def test_create_ticket_reuses_existing_customer(
    agent_client,
    db_session,
):
    customer = Customer(
        full_name="Jane Doe",
        email="jane@example.com",
        phone="+256700000000",
    )
    db_session.add(customer)
    db_session.commit()
    db_session.refresh(customer)

    response = agent_client.post(
        "/api/v1/tickets",
        json={
            "customer": {
                "full_name": "Jane Doe",
                "email": "jane@example.com",
            },
            "subject": "Payment issue",
            "description": "My payment is not reflecting.",
        },
    )

    assert response.status_code == 201
    assert response.json()["customer_id"] == customer.id
    assert response.json()["priority"] == "normal"

    customer_count = db_session.scalar(
        select(func.count()).select_from(Customer)
    )

    assert customer_count == 1


def test_create_ticket_rejects_invalid_customer_email(agent_client):
    response = agent_client.post(
        "/api/v1/tickets",
        json={
            "customer": {
                "full_name": "John Doe",
                "email": "invalid-email",
            },
            "subject": "Account issue",
            "description": "I need help.",
        },
    )

    assert response.status_code == 422


def test_create_ticket_rejects_empty_subject(agent_client):
    response = agent_client.post(
        "/api/v1/tickets",
        json={
            "customer": {
                "full_name": "John Doe",
                "email": "john@example.com",
            },
            "subject": "",
            "description": "I need help.",
        },
    )

    assert response.status_code == 422


def test_create_ticket_requires_authentication(client):
    response = client.post(
        "/api/v1/tickets",
        json={
            "customer": {
                "full_name": "John Doe",
                "email": "john@example.com",
            },
            "subject": "Account issue",
            "description": "I need help.",
        },
    )

    assert response.status_code == 401


def test_list_tickets_supports_pagination(agent_client, sample_tickets):
    response = agent_client.get("/api/v1/tickets?limit=1&offset=1")

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 3
    assert data["limit"] == 1
    assert data["offset"] == 1
    assert len(data["items"]) == 1
    assert data["items"][0]["subject"] == "Second ticket"


@pytest.mark.parametrize(
    "params",
    [
        {"limit": 0},
        {"limit": 101},
        {"offset": -1},
    ],
)
def test_list_tickets_rejects_invalid_pagination_parameters(
    agent_client,
    params,
):
    response = agent_client.get("/api/v1/tickets", params=params)

    assert response.status_code == 422


def test_get_ticket_returns_ticket_details_and_customer(
    agent_client,
    sample_tickets,
):
    response = agent_client.get("/api/v1/tickets/3")

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == 3
    assert data["customer_id"] == 1
    assert data["subject"] == "Third ticket"
    assert data["description"] == "Third issue"
    assert data["status"] == "open"
    assert data["priority"] == "urgent"

    assert data["customer"] == {
        "id": 1,
        "full_name": "Jane Doe",
        "email": "jane@example.com",
    }


def test_get_ticket_returns_404_when_ticket_does_not_exist(agent_client):
    response = agent_client.get("/api/v1/tickets/999")

    assert response.status_code == 404
    assert response.json() == {
        "detail": "Ticket not found",
    }


def test_get_ticket_rejects_invalid_ticket_id(agent_client):
    response = agent_client.get("/api/v1/tickets/invalid")

    assert response.status_code == 422


def test_get_ticket_messages_returns_all_messages(
    agent_client,
    sample_messages,
):
    response = agent_client.get("/api/v1/tickets/3/messages")

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 3

    assert data[0]["body"] == "My order has not arrived."
    assert data[1]["body"] == "We are investigating your order."
    assert data[2]["body"] == (
        "Check the delivery provider's tracking records."
    )


def test_get_ticket_messages_includes_visibility_and_author(
    agent_client,
    sample_messages,
):
    response = agent_client.get("/api/v1/tickets/3/messages")

    assert response.status_code == 200

    data = response.json()

    assert data[0]["author_type"] == "customer"
    assert data[0]["visibility"] == "public"

    assert data[1]["author_type"] == "agent"
    assert data[1]["visibility"] == "public"

    assert data[2]["author_type"] == "agent"
    assert data[2]["visibility"] == "internal"


def test_get_ticket_messages_returns_empty_list_when_no_messages_exist(
    agent_client,
    sample_tickets,
):
    response = agent_client.get("/api/v1/tickets/1/messages")

    assert response.status_code == 200
    assert response.json() == []


def test_get_ticket_messages_returns_404_for_missing_ticket(agent_client):
    response = agent_client.get("/api/v1/tickets/999/messages")

    assert response.status_code == 404
    assert response.json() == {
        "detail": "Ticket not found",
    }


def test_get_ticket_messages_requires_agent_authentication(client):
    response = client.get("/api/v1/tickets/3/messages")

    assert response.status_code == 401
    assert response.json() == {
        "detail": "Invalid or missing authentication credentials.",
    }


def test_create_public_reply_returns_created_message(
    agent_client,
    db_session,
    sample_tickets,
):
    response = agent_client.post(
        "/api/v1/tickets/3/messages",
        json={
            "body": "Your order is being investigated.",
            "visibility": "public",
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["ticket_id"] == 3
    assert data["author_type"] == "agent"
    assert data["visibility"] == "public"
    assert data["body"] == "Your order is being investigated."
    assert "id" in data
    assert "created_at" in data

    saved_message = db_session.get(Message, data["id"])

    assert saved_message is not None
    assert saved_message.body == "Your order is being investigated."


def test_create_internal_note_returns_created_message(
    agent_client,
    sample_tickets,
):
    response = agent_client.post(
        "/api/v1/tickets/3/messages",
        json={
            "body": "Check the delivery provider's tracking records.",
            "visibility": "internal",
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["author_type"] == "agent"
    assert data["visibility"] == "internal"
    assert data["body"] == (
        "Check the delivery provider's tracking records."
    )


def test_create_message_rejects_empty_body(
    agent_client,
    sample_tickets,
):
    response = agent_client.post(
        "/api/v1/tickets/3/messages",
        json={
            "body": "",
            "visibility": "public",
        },
    )

    assert response.status_code == 422


def test_create_message_rejects_whitespace_only_body(
    agent_client,
    sample_tickets,
):
    response = agent_client.post(
        "/api/v1/tickets/3/messages",
        json={
            "body": "   ",
            "visibility": "public",
        },
    )

    assert response.status_code == 422


def test_create_message_rejects_invalid_visibility(
    agent_client,
    sample_tickets,
):
    response = agent_client.post(
        "/api/v1/tickets/3/messages",
        json={
            "body": "This message has an invalid visibility.",
            "visibility": "private",
        },
    )

    assert response.status_code == 422


def test_create_message_returns_404_for_missing_ticket(
    agent_client,
):
    response = agent_client.post(
        "/api/v1/tickets/999/messages",
        json={
            "body": "This ticket does not exist.",
            "visibility": "public",
        },
    )

    assert response.status_code == 404
    assert response.json() == {
        "detail": "Ticket not found",
    }


def test_create_message_requires_agent_authentication(
    client,
    sample_tickets,
):
    response = client.post(
        "/api/v1/tickets/3/messages",
        json={
            "body": "This request should not be authorized.",
            "visibility": "public",
        },
    )

    assert response.status_code == 401
    assert response.json() == {
        "detail": "Invalid or missing authentication credentials.",
    }


def test_list_tickets_requires_agent_authentication(client):
    response = client.get("/api/v1/tickets")

    assert response.status_code == 401
    assert response.json() == {
        "detail": "Invalid or missing authentication credentials.",
    }


def test_get_ticket_requires_agent_authentication(client):
    response = client.get("/api/v1/tickets/1")

    assert response.status_code == 401
    assert response.json() == {
        "detail": "Invalid or missing authentication credentials.",
    }

def test_update_ticket_status_changes_status_and_records_event(
    agent_client,
    db_session,
    sample_tickets,
):
    agent = db_session.query(Agent).filter_by(
        email="test-agent@example.com"
    ).one()

    response = agent_client.patch(
        "/api/v1/tickets/1/status",
        json={"status": "in_progress"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "in_progress"

    db_session.expire_all()

    ticket = db_session.get(Ticket, 1)

    assert ticket.status == TicketStatus.IN_PROGRESS

    event = db_session.scalar(
        select(TicketEvent).where(
            TicketEvent.ticket_id == 1,
            TicketEvent.event_type == TicketEventType.STATUS_CHANGED,
        )
    )

    assert event is not None
    assert event.old_value == "open"
    assert event.new_value == "in_progress"
    assert event.actor_type == TicketEventActorType.AGENT
    assert event.actor_id == agent.id


def test_update_ticket_status_does_not_record_event_when_unchanged(
    agent_client,
    db_session,
    sample_tickets,
):
    response = agent_client.patch(
        "/api/v1/tickets/1/status",
        json={"status": "open"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "open"

    event_count = db_session.scalar(
        select(func.count()).select_from(TicketEvent)
    )

    assert event_count == 0


def test_update_ticket_status_returns_404_for_missing_ticket(
    agent_client,
):
    response = agent_client.patch(
        "/api/v1/tickets/999/status",
        json={"status": "resolved"},
    )

    assert response.status_code == 404
    assert response.json() == {
        "detail": "Ticket not found",
    }


def test_update_ticket_status_rejects_invalid_status(
    agent_client,
    sample_tickets,
):
    response = agent_client.patch(
        "/api/v1/tickets/1/status",
        json={"status": "invalid_status"},
    )

    assert response.status_code == 422


def test_update_ticket_status_requires_agent_authentication(
    client,
    sample_tickets,
):
    response = client.patch(
        "/api/v1/tickets/1/status",
        json={"status": "resolved"},
    )

    assert response.status_code == 401

def test_update_ticket_priority_changes_priority_and_records_event(agent_client, db_session, sample_tickets):
    response = agent_client.patch(
        "/api/v1/tickets/1/priority",
        json={"priority": "urgent"},
    )

    assert response.status_code == 200
    assert response.json()["priority"] == "urgent"

    ticket = db_session.get(Ticket, 1)
    assert ticket.priority == TicketPriority.URGENT

    event = db_session.scalar(
        select(TicketEvent).where(
            TicketEvent.ticket_id == 1,
            TicketEvent.event_type == TicketEventType.PRIORITY_CHANGED,
        )
    )

    assert event is not None
    assert event.old_value == "normal"
    assert event.new_value == "urgent"
    assert event.actor_type == TicketEventActorType.AGENT
    assert event.actor_id is not None


def test_update_ticket_priority_does_not_record_event_when_unchanged(
    agent_client,
    db_session,
    sample_tickets,
):
    response = agent_client.patch(
        "/api/v1/tickets/1/priority",
        json={"priority": "normal"},
    )

    assert response.status_code == 200
    assert response.json()["priority"] == "normal"

    event_count = db_session.scalar(
        select(func.count())
        .select_from(TicketEvent)
        .where(
            TicketEvent.ticket_id == 1,
            TicketEvent.event_type == TicketEventType.PRIORITY_CHANGED,
        )
    )

    assert event_count == 0


def test_update_ticket_priority_returns_404_for_missing_ticket(agent_client):
    response = agent_client.patch(
        "/api/v1/tickets/999/priority",
        json={"priority": "high"},
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "Ticket not found"}


def test_update_ticket_priority_rejects_invalid_priority(agent_client):
    response = agent_client.patch(
        "/api/v1/tickets/1/priority",
        json={"priority": "critical"},
    )

    assert response.status_code == 422


def test_update_ticket_priority_requires_authentication(client):
    response = client.patch(
        "/api/v1/tickets/1/priority",
        json={"priority": "high"},
    )

    assert response.status_code == 401
    assert response.json() == {
        "detail": "Invalid or missing authentication credentials."
    }

def test_assign_ticket_to_agent_records_event(
    agent_client,
    db_session,
    sample_tickets,
):
    assigned_agent = Agent(
        full_name="Second Agent",
        email="second-agent@example.com",
        password_hash="test-password-hash",
        is_active=True,
        role=AgentRole.AGENT,
    )
    db_session.add(assigned_agent)
    db_session.commit()
    db_session.refresh(assigned_agent)

    response = agent_client.patch(
        "/api/v1/tickets/1/assignment",
        json={"assigned_agent_id": assigned_agent.id},
    )

    assert response.status_code == 200

    ticket = db_session.get(Ticket, 1)
    assert ticket.assigned_agent_id == assigned_agent.id

    event = db_session.scalar(
        select(TicketEvent).where(
            TicketEvent.ticket_id == 1,
            TicketEvent.event_type == TicketEventType.ASSIGNED,
        )
    )

    assert event is not None
    assert event.old_value is None
    assert event.new_value == str(assigned_agent.id)
    assert event.actor_type == TicketEventActorType.AGENT


def test_unassign_ticket_records_event(
    agent_client,
    db_session,
    sample_tickets,
):
    assigned_agent = Agent(
        full_name="Second Agent",
        email="second-agent@example.com",
        password_hash="test-password-hash",
        is_active=True,
        role=AgentRole.AGENT,
    )
    db_session.add(assigned_agent)
    db_session.commit()

    ticket = db_session.get(Ticket, 1)
    ticket.assigned_agent_id = assigned_agent.id
    db_session.commit()

    response = agent_client.patch(
        "/api/v1/tickets/1/assignment",
        json={"assigned_agent_id": None},
    )

    assert response.status_code == 200
    assert db_session.get(Ticket, 1).assigned_agent_id is None

    event = db_session.scalar(
        select(TicketEvent).where(
            TicketEvent.ticket_id == 1,
            TicketEvent.event_type == TicketEventType.ASSIGNED,
        )
    )

    assert event is not None
    assert event.old_value == str(assigned_agent.id)
    assert event.new_value is None


def test_assignment_does_not_record_event_when_unchanged(
    agent_client,
    db_session,
    sample_tickets,
):
    response = agent_client.patch(
        "/api/v1/tickets/1/assignment",
        json={"assigned_agent_id": None},
    )

    assert response.status_code == 200

    event_count = db_session.scalar(
        select(func.count())
        .select_from(TicketEvent)
        .where(
            TicketEvent.ticket_id == 1,
            TicketEvent.event_type == TicketEventType.ASSIGNED,
        )
    )

    assert event_count == 0


def test_assignment_returns_404_for_missing_ticket(agent_client):
    response = agent_client.patch(
        "/api/v1/tickets/999/assignment",
        json={"assigned_agent_id": 1},
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "Ticket not found"}


def test_assignment_rejects_nonexistent_agent(
    agent_client,
    sample_tickets,
):
    response = agent_client.patch(
        "/api/v1/tickets/1/assignment",
        json={"assigned_agent_id": 999},
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "Agent not found"}


def test_assignment_requires_authentication(client):
    response = client.patch(
        "/api/v1/tickets/1/assignment",
        json={"assigned_agent_id": 1},
    )

    assert response.status_code == 401