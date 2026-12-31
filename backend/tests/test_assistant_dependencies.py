from datetime import UTC, datetime, timedelta
from typing import Annotated

import jwt
import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.config import AuthSettings
from backend.app.database import Base
from backend.app.dependencies import (
    AssistantIdentity,
    get_assistant_identity,
    get_db,
)
from backend.app.models.agent import Agent, AgentRole
from backend.app.models.customer import Customer
from backend.app.services.password_service import hash_password
from backend.app.services.token_service import (
    create_access_token,
    create_customer_access_token,
)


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
def assistant_client(db_session, monkeypatch):
    monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-" * 6)
    monkeypatch.setenv("JWT_ALGORITHM", "HS256")
    monkeypatch.setenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "30")

    test_app = FastAPI()

    def override_get_db():
        yield db_session

    test_app.dependency_overrides[get_db] = override_get_db

    @test_app.get("/assistant-identity")
    def read_assistant_identity(
        identity: Annotated[
            AssistantIdentity,
            Depends(get_assistant_identity),
        ],
    ):
        return {
            "role": identity.role,
            "account_id": identity.account_id,
        }

    with TestClient(test_app) as test_client:
        yield test_client


@pytest.fixture
def sample_agent(db_session):
    agent = Agent(
        full_name="Assistant Test Agent",
        email="assistant-agent@example.com",
        password_hash=hash_password("CorrectPassword123!"),
        is_active=True,
        role=AgentRole.AGENT,
    )

    db_session.add(agent)
    db_session.commit()
    db_session.refresh(agent)

    return agent


@pytest.fixture
def sample_customer(db_session):
    customer = Customer(
        full_name="Assistant Test Customer",
        email="assistant-customer@example.com",
        password_hash=hash_password("CorrectPassword123!"),
    )

    db_session.add(customer)
    db_session.commit()
    db_session.refresh(customer)

    return customer


def test_assistant_identity_allows_public_visitor(assistant_client):
    response = assistant_client.get("/assistant-identity")

    assert response.status_code == 200
    assert response.json() == {
        "role": "public",
        "account_id": None,
    }


def test_assistant_identity_accepts_valid_agent_token(
    assistant_client,
    sample_agent,
):
    token = create_access_token(
        agent_id=sample_agent.id,
        settings=AuthSettings(),
    )

    response = assistant_client.get(
        "/assistant-identity",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "role": "agent",
        "account_id": sample_agent.id,
    }


def test_assistant_identity_accepts_valid_customer_token(
    assistant_client,
    sample_customer,
):
    token = create_customer_access_token(
        customer_id=sample_customer.id,
        settings=AuthSettings(),
    )

    response = assistant_client.get(
        "/assistant-identity",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "role": "customer",
        "account_id": sample_customer.id,
    }


@pytest.mark.parametrize(
    "authorization",
    [
        "Bearer invalid.token.value",
        "Basic dXNlcjpwYXNzd29yZA==",
        "Bearer",
        "InvalidHeader",
    ],
)
def test_assistant_identity_rejects_malformed_or_invalid_authorization(
    assistant_client,
    authorization,
):
    response = assistant_client.get(
        "/assistant-identity",
        headers={"Authorization": authorization},
    )

    assert response.status_code == 401


def test_assistant_identity_rejects_expired_token(
    assistant_client,
    sample_agent,
):
    settings = AuthSettings()

    expired_token = jwt.encode(
        {
            "sub": str(sample_agent.id),
            "type": "agent",
            "iat": datetime.now(UTC) - timedelta(minutes=10),
            "exp": datetime.now(UTC) - timedelta(minutes=5),
        },
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )

    response = assistant_client.get(
        "/assistant-identity",
        headers={"Authorization": f"Bearer {expired_token}"},
    )

    assert response.status_code == 401


def test_assistant_identity_rejects_agent_token_for_missing_account(
    assistant_client,
):
    token = create_access_token(
        agent_id=999,
        settings=AuthSettings(),
    )

    response = assistant_client.get(
        "/assistant-identity",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401


def test_assistant_identity_rejects_inactive_agent(
    assistant_client,
    db_session,
    sample_agent,
):
    token = create_access_token(
        agent_id=sample_agent.id,
        settings=AuthSettings(),
    )

    sample_agent.is_active = False
    db_session.commit()

    response = assistant_client.get(
        "/assistant-identity",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401


def test_assistant_identity_rejects_customer_without_password(
    assistant_client,
    db_session,
):
    customer = Customer(
        full_name="Legacy Customer",
        email="legacy-customer@example.com",
        password_hash=None,
    )

    db_session.add(customer)
    db_session.commit()
    db_session.refresh(customer)

    token = create_customer_access_token(
        customer_id=customer.id,
        settings=AuthSettings(),
    )

    response = assistant_client.get(
        "/assistant-identity",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401


def test_assistant_identity_rejects_customer_token_for_missing_account(
    assistant_client,
):
    token = create_customer_access_token(
        customer_id=999,
        settings=AuthSettings(),
    )

    response = assistant_client.get(
        "/assistant-identity",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401
