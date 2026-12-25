from datetime import UTC, datetime, timedelta

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.config import AuthSettings
from backend.app.database import Base
from backend.app.dependencies import get_db
from backend.app.main import app
from backend.app.models.agent import Agent, AgentRole
from backend.app.services.password_service import hash_password
from backend.app.services.token_service import create_access_token


@pytest.fixture
def db_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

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
def client(db_session, monkeypatch):
    monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-" * 6)
    monkeypatch.setenv("JWT_ALGORITHM", "HS256")
    monkeypatch.setenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "30")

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
def sample_agent(db_session):
    agent = Agent(
        full_name="Test Agent",
        email="agent@example.com",
        password_hash=hash_password("CorrectPassword123!"),
        is_active=True,
        role=AgentRole.AGENT,
    )

    db_session.add(agent)
    db_session.commit()
    db_session.refresh(agent)

    return agent


def test_login_returns_access_token(client, sample_agent):
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "agent@example.com",
            "password": "CorrectPassword123!",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["token_type"] == "bearer"
    assert isinstance(data["access_token"], str)

    payload = jwt.decode(
        data["access_token"],
        AuthSettings().jwt_secret_key,
        algorithms=["HS256"],
    )

    assert payload["sub"] == str(sample_agent.id)
    assert "iat" in payload
    assert "exp" in payload


def test_login_accepts_email_with_different_case(
    client,
    sample_agent,
):
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "AGENT@EXAMPLE.COM",
            "password": "CorrectPassword123!",
        },
    )

    assert response.status_code == 200


def test_login_rejects_unknown_email(client):
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "unknown@example.com",
            "password": "CorrectPassword123!",
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password."


def test_login_rejects_incorrect_password(
    client,
    sample_agent,
):
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "agent@example.com",
            "password": "WrongPassword123!",
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password."


def test_login_rejects_inactive_agent(
    client,
    db_session,
    sample_agent,
):
    sample_agent.is_active = False
    db_session.commit()

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "agent@example.com",
            "password": "CorrectPassword123!",
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password."


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"email": "agent@example.com"},
        {"password": "CorrectPassword123!"},
        {"email": "not-an-email", "password": "password"},
        {"email": "agent@example.com", "password": ""},
    ],
)
def test_login_rejects_invalid_request_data(client, payload):
    response = client.post(
        "/api/v1/auth/login",
        json=payload,
    )

    assert response.status_code == 422


def test_ticket_endpoint_rejects_missing_token(client):
    response = client.get("/api/v1/tickets")

    assert response.status_code == 401


def test_ticket_endpoint_accepts_valid_agent_token(
    client,
    sample_agent,
):
    token = create_access_token(
        agent_id=sample_agent.id,
        settings=AuthSettings(),
    )

    response = client.get(
        "/api/v1/tickets",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json()["items"] == []


def test_ticket_endpoint_rejects_invalid_token(client):
    response = client.get(
        "/api/v1/tickets",
        headers={"Authorization": "Bearer invalid.token.value"},
    )

    assert response.status_code == 401


def test_ticket_endpoint_rejects_expired_token(
    client,
    sample_agent,
):
    settings = AuthSettings()

    expired_token = jwt.encode(
        {
            "sub": str(sample_agent.id),
            "iat": datetime.now(UTC) - timedelta(minutes=10),
            "exp": datetime.now(UTC) - timedelta(minutes=5),
        },
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )

    response = client.get(
        "/api/v1/tickets",
        headers={"Authorization": f"Bearer {expired_token}"},
    )

    assert response.status_code == 401


def test_ticket_endpoint_rejects_inactive_agent_token(
    client,
    db_session,
    sample_agent,
):
    token = create_access_token(
        agent_id=sample_agent.id,
        settings=AuthSettings(),
    )

    sample_agent.is_active = False
    db_session.commit()

    response = client.get(
        "/api/v1/tickets",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401


def test_login_token_can_access_ticket_endpoint(
    client,
    sample_agent,
):
    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "agent@example.com",
            "password": "CorrectPassword123!",
        },
    )

    token = login_response.json()["access_token"]

    ticket_response = client.get(
        "/api/v1/tickets",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert ticket_response.status_code == 200