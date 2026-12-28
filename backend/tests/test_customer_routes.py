
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.database import Base
from backend.app.dependencies import get_current_agent, get_db
from backend.app.main import app
from backend.app.models.agent import Agent, AgentRole
from backend.app.models.customer import Customer
from backend.app.models.ticket import Ticket, TicketPriority, TicketStatus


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
def sample_customers(db_session):
    now = datetime.now(UTC)

    first_customer = Customer(
        full_name="Jane Doe",
        email="jane@example.com",
        phone="+256700000001",
        created_at=now - timedelta(days=2),
    )

    second_customer = Customer(
        full_name="John Doe",
        email="john@example.com",
        phone="+256700000002",
        created_at=now - timedelta(days=1),
    )

    third_customer = Customer(
        full_name="Mary Smith",
        email="mary@example.com",
        phone=None,
        created_at=now,
    )

    db_session.add_all(
        [first_customer, second_customer, third_customer]
    )
    db_session.flush()

    tickets = [
        Ticket(
            customer_id=first_customer.id,
            subject="First issue",
            description="First customer issue",
            status=TicketStatus.OPEN,
            priority=TicketPriority.NORMAL,
        ),
        Ticket(
            customer_id=first_customer.id,
            subject="Second issue",
            description="Another customer issue",
            status=TicketStatus.IN_PROGRESS,
            priority=TicketPriority.HIGH,
        ),
        Ticket(
            customer_id=second_customer.id,
            subject="Third issue",
            description="Second customer issue",
            status=TicketStatus.OPEN,
            priority=TicketPriority.LOW,
        ),
    ]

    db_session.add_all(tickets)
    db_session.commit()

    return {
        "jane": first_customer,
        "john": second_customer,
        "mary": third_customer,
    }


# -------------------------------------------------------------------
# Customer directory
# -------------------------------------------------------------------


def test_list_customers_returns_customer_details_and_ticket_counts(
    agent_client,
    sample_customers,
):
    response = agent_client.get("/api/v1/customers")

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 3
    assert data["limit"] == 20
    assert data["offset"] == 0

    # Customers should be ordered from newest to oldest.
    assert [item["email"] for item in data["items"]] == [
        "mary@example.com",
        "john@example.com",
        "jane@example.com",
    ]

    mary = data["items"][0]
    john = data["items"][1]
    jane = data["items"][2]

    assert mary["full_name"] == "Mary Smith"
    assert mary["phone"] is None
    assert mary["ticket_count"] == 0

    assert john["full_name"] == "John Doe"
    assert john["phone"] == "+256700000002"
    assert john["ticket_count"] == 1

    assert jane["full_name"] == "Jane Doe"
    assert jane["phone"] == "+256700000001"
    assert jane["ticket_count"] == 2

    for customer in data["items"]:
        assert "id" in customer
        assert "created_at" in customer


def test_list_customers_returns_empty_list_when_no_customers_exist(
    agent_client,
):
    response = agent_client.get("/api/v1/customers")

    assert response.status_code == 200
    assert response.json() == {
        "items": [],
        "total": 0,
        "limit": 20,
        "offset": 0,
    }


def test_list_customers_supports_pagination(
    agent_client,
    sample_customers,
):
    response = agent_client.get(
        "/api/v1/customers",
        params={"limit": 1, "offset": 1},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 3
    assert data["limit"] == 1
    assert data["offset"] == 1
    assert len(data["items"]) == 1
    assert data["items"][0]["email"] == "john@example.com"


@pytest.mark.parametrize(
    "params",
    [
        {"limit": 0},
        {"limit": 101},
        {"offset": -1},
    ],
)
def test_list_customers_rejects_invalid_pagination_parameters(
    agent_client,
    params,
):
    response = agent_client.get(
        "/api/v1/customers",
        params=params,
    )

    assert response.status_code == 422


def test_list_customers_requires_authentication(client):
    response = client.get("/api/v1/customers")

    assert response.status_code == 401
    assert response.json() == {
        "detail": "Invalid or missing authentication credentials.",
    }


# -------------------------------------------------------------------
# Customer profile
# -------------------------------------------------------------------


def test_get_customer_returns_customer_details(
    agent_client,
    sample_customers,
):
    customer = sample_customers["jane"]

    response = agent_client.get(
        f"/api/v1/customers/{customer.id}"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == customer.id
    assert data["full_name"] == "Jane Doe"
    assert data["email"] == "jane@example.com"
    assert data["phone"] == "+256700000001"
    assert "created_at" in data
    assert data["ticket_count"] == 2


def test_get_customer_returns_zero_ticket_count(
    agent_client,
    sample_customers,
):
    customer = sample_customers["mary"]

    response = agent_client.get(
        f"/api/v1/customers/{customer.id}"
    )

    assert response.status_code == 200
    assert response.json()["ticket_count"] == 0


def test_get_customer_returns_404_when_customer_does_not_exist(
    agent_client,
):
    response = agent_client.get("/api/v1/customers/999")

    assert response.status_code == 404
    assert response.json() == {
        "detail": "Customer not found",
    }


def test_get_customer_rejects_invalid_customer_id(agent_client):
    response = agent_client.get("/api/v1/customers/invalid")

    assert response.status_code == 422


def test_get_customer_requires_authentication(client):
    response = client.get("/api/v1/customers/1")

    assert response.status_code == 401
    assert response.json() == {
        "detail": "Invalid or missing authentication credentials.",
    }


# -------------------------------------------------------------------
# Customer ticket history
# -------------------------------------------------------------------


def test_get_customer_tickets_returns_ticket_history(
    agent_client,
    sample_customers,
):
    customer = sample_customers["jane"]

    response = agent_client.get(
        f"/api/v1/customers/{customer.id}/tickets"
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 2

    # Most recently created ticket should appear first.
    assert data[0]["subject"] == "Second issue"
    assert data[0]["status"] == "in_progress"
    assert data[0]["priority"] == "high"

    assert data[1]["subject"] == "First issue"
    assert data[1]["status"] == "open"
    assert data[1]["priority"] == "normal"

    for ticket in data:
        assert ticket["customer_id"] == customer.id
        assert ticket["customer"]["id"] == customer.id
        assert ticket["customer"]["email"] == "jane@example.com"
        assert "created_at" in ticket
        assert "updated_at" in ticket


def test_get_customer_tickets_returns_empty_list_when_customer_has_no_tickets(
    agent_client,
    sample_customers,
):
    customer = sample_customers["mary"]

    response = agent_client.get(
        f"/api/v1/customers/{customer.id}/tickets"
    )

    assert response.status_code == 200
    assert response.json() == []


def test_get_customer_tickets_returns_404_for_missing_customer(
    agent_client,
):
    response = agent_client.get(
        "/api/v1/customers/999/tickets"
    )

    assert response.status_code == 404
    assert response.json() == {
        "detail": "Customer not found",
    }


def test_get_customer_tickets_rejects_invalid_customer_id(
    agent_client,
):
    response = agent_client.get(
        "/api/v1/customers/invalid/tickets"
    )

    assert response.status_code == 422


def test_get_customer_tickets_requires_authentication(client):
    response = client.get("/api/v1/customers/1/tickets")

    assert response.status_code == 401
    assert response.json() == {
        "detail": "Invalid or missing authentication credentials.",
    }
