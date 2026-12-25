import pytest
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.database import Base
from backend.app.models.agent import Agent, AgentRole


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


def test_agent_can_be_created(db_session):
    agent = Agent(
        full_name="John Agent",
        email="john@example.com",
        password_hash="hashed-password",
    )

    db_session.add(agent)
    db_session.commit()
    db_session.refresh(agent)

    assert agent.id is not None
    assert agent.full_name == "John Agent"
    assert agent.email == "john@example.com"
    assert agent.password_hash == "hashed-password"
    assert agent.is_active is True
    assert agent.role == AgentRole.AGENT


def test_agent_email_must_be_unique(db_session):
    first_agent = Agent(
        full_name="First Agent",
        email="same@example.com",
        password_hash="first-hash",
    )

    second_agent = Agent(
        full_name="Second Agent",
        email="same@example.com",
        password_hash="second-hash",
    )

    db_session.add(first_agent)
    db_session.commit()

    db_session.add(second_agent)

    with pytest.raises(IntegrityError):
        db_session.commit()


def test_agent_can_have_admin_role(db_session):
    agent = Agent(
        full_name="Admin Agent",
        email="admin@example.com",
        password_hash="admin-hash",
        role=AgentRole.ADMIN,
    )

    db_session.add(agent)
    db_session.commit()
    db_session.refresh(agent)

    assert agent.role == AgentRole.ADMIN