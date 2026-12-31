import hashlib

import pytest
from sqlalchemy import create_engine, event, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.database import Base
from backend.app.models.agent import Agent
from backend.app.models.assistant_conversation import (
    AssistantConversation,
    AssistantConversationOwnerType,
)
from backend.app.models.assistant_message import (
    AssistantMessage,
    AssistantMessageSender,
)
from backend.app.models.customer import Customer
from backend.app.services.assistant_conversation_service import (
    AssistantConversationAccessError,
    add_message,
    create_conversation,
    delete_conversation,
    get_conversation,
    get_conversation_messages,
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
    customer = Customer(
        full_name="Test Customer",
        email="customer@example.com",
        password_hash="test-password-hash",
    )
    db_session.add(customer)
    db_session.commit()
    db_session.refresh(customer)
    return customer


@pytest.fixture
def another_customer(db_session):
    customer = Customer(
        full_name="Another Customer",
        email="another@example.com",
        password_hash="another-password-hash",
    )
    db_session.add(customer)
    db_session.commit()
    db_session.refresh(customer)
    return customer


@pytest.fixture
def agent(db_session):
    agent = Agent(
        full_name="Test Agent",
        email="agent@example.com",
        password_hash="test-agent-password-hash",
    )
    db_session.add(agent)
    db_session.commit()
    db_session.refresh(agent)
    return agent


@pytest.fixture
def another_agent(db_session):
    agent = Agent(
        full_name="Another Agent",
        email="another-agent@example.com",
        password_hash="another-agent-password-hash",
    )
    db_session.add(agent)
    db_session.commit()
    db_session.refresh(agent)
    return agent


def test_create_public_conversation_returns_token_and_stores_only_hash(
    db_session,
):
    conversation, session_token = create_conversation(
        db_session,
        owner_type=AssistantConversationOwnerType.PUBLIC,
    )

    assert conversation.id is not None
    assert conversation.owner_type == AssistantConversationOwnerType.PUBLIC
    assert conversation.customer_id is None
    assert conversation.agent_id is None
    assert session_token is not None
    assert len(session_token) >= 32
    assert conversation.public_session_token_hash == hashlib.sha256(
        session_token.encode("utf-8")
    ).hexdigest()
    assert conversation.public_session_token_hash != session_token


def test_create_customer_conversation_belongs_to_customer(
    db_session,
    customer,
):
    conversation, session_token = create_conversation(
        db_session,
        owner_type=AssistantConversationOwnerType.CUSTOMER,
        account_id=customer.id,
    )

    assert conversation.id is not None
    assert conversation.owner_type == AssistantConversationOwnerType.CUSTOMER
    assert conversation.customer_id == customer.id
    assert conversation.agent_id is None
    assert conversation.public_session_token_hash is None
    assert session_token is None


def test_create_agent_conversation_belongs_to_agent(
    db_session,
    agent,
):
    conversation, session_token = create_conversation(
        db_session,
        owner_type=AssistantConversationOwnerType.AGENT,
        account_id=agent.id,
    )

    assert conversation.id is not None
    assert conversation.owner_type == AssistantConversationOwnerType.AGENT
    assert conversation.agent_id == agent.id
    assert conversation.customer_id is None
    assert conversation.public_session_token_hash is None
    assert session_token is None


def test_public_conversation_can_be_retrieved_with_valid_token(
    db_session,
):
    conversation, session_token = create_conversation(
        db_session,
        owner_type=AssistantConversationOwnerType.PUBLIC,
    )

    retrieved = get_conversation(
        db_session,
        conversation_id=conversation.id,
        owner_type=AssistantConversationOwnerType.PUBLIC,
        public_session_token=session_token,
    )

    assert retrieved.id == conversation.id


def test_public_conversation_rejects_invalid_token(db_session):
    conversation, _session_token = create_conversation(
        db_session,
        owner_type=AssistantConversationOwnerType.PUBLIC,
    )

    with pytest.raises(AssistantConversationAccessError):
        get_conversation(
            db_session,
            conversation_id=conversation.id,
            owner_type=AssistantConversationOwnerType.PUBLIC,
            public_session_token="invalid-session-token",
        )


def test_customer_can_retrieve_own_conversation(
    db_session,
    customer,
):
    conversation, _session_token = create_conversation(
        db_session,
        owner_type=AssistantConversationOwnerType.CUSTOMER,
        account_id=customer.id,
    )

    retrieved = get_conversation(
        db_session,
        conversation_id=conversation.id,
        owner_type=AssistantConversationOwnerType.CUSTOMER,
        account_id=customer.id,
    )

    assert retrieved.id == conversation.id


def test_customer_cannot_retrieve_another_customers_conversation(
    db_session,
    customer,
    another_customer,
):
    conversation, _session_token = create_conversation(
        db_session,
        owner_type=AssistantConversationOwnerType.CUSTOMER,
        account_id=customer.id,
    )

    with pytest.raises(AssistantConversationAccessError):
        get_conversation(
            db_session,
            conversation_id=conversation.id,
            owner_type=AssistantConversationOwnerType.CUSTOMER,
            account_id=another_customer.id,
        )


def test_agent_cannot_retrieve_another_agents_conversation(
    db_session,
    agent,
    another_agent,
):
    conversation, _session_token = create_conversation(
        db_session,
        owner_type=AssistantConversationOwnerType.AGENT,
        account_id=agent.id,
    )

    with pytest.raises(AssistantConversationAccessError):
        get_conversation(
            db_session,
            conversation_id=conversation.id,
            owner_type=AssistantConversationOwnerType.AGENT,
            account_id=another_agent.id,
        )


def test_customer_cannot_retrieve_agent_conversation(
    db_session,
    customer,
    agent,
):
    conversation, _session_token = create_conversation(
        db_session,
        owner_type=AssistantConversationOwnerType.AGENT,
        account_id=agent.id,
    )

    with pytest.raises(AssistantConversationAccessError):
        get_conversation(
            db_session,
            conversation_id=conversation.id,
            owner_type=AssistantConversationOwnerType.CUSTOMER,
            account_id=customer.id,
        )


def test_agent_cannot_retrieve_customer_conversation(
    db_session,
    customer,
    agent,
):
    conversation, _session_token = create_conversation(
        db_session,
        owner_type=AssistantConversationOwnerType.CUSTOMER,
        account_id=customer.id,
    )

    with pytest.raises(AssistantConversationAccessError):
        get_conversation(
            db_session,
            conversation_id=conversation.id,
            owner_type=AssistantConversationOwnerType.AGENT,
            account_id=agent.id,
        )


def test_add_message_persists_user_and_assistant_messages(
    db_session,
    customer,
):
    conversation, _session_token = create_conversation(
        db_session,
        owner_type=AssistantConversationOwnerType.CUSTOMER,
        account_id=customer.id,
    )

    user_message = add_message(
        db_session,
        conversation_id=conversation.id,
        sender=AssistantMessageSender.USER,
        content="Where is my ticket?",
        owner_type=AssistantConversationOwnerType.CUSTOMER,
        account_id=customer.id,
    )

    assistant_message = add_message(
        db_session,
        conversation_id=conversation.id,
        sender=AssistantMessageSender.ASSISTANT,
        content="I can help you check your ticket.",
        owner_type=AssistantConversationOwnerType.CUSTOMER,
        account_id=customer.id,
    )

    assert user_message.id is not None
    assert user_message.sender == AssistantMessageSender.USER
    assert assistant_message.id is not None
    assert assistant_message.sender == AssistantMessageSender.ASSISTANT


def test_messages_are_returned_in_chronological_order(
    db_session,
    customer,
):
    conversation, _session_token = create_conversation(
        db_session,
        owner_type=AssistantConversationOwnerType.CUSTOMER,
        account_id=customer.id,
    )

    first = add_message(
        db_session,
        conversation_id=conversation.id,
        sender=AssistantMessageSender.USER,
        content="First message",
        owner_type=AssistantConversationOwnerType.CUSTOMER,
        account_id=customer.id,
    )

    second = add_message(
        db_session,
        conversation_id=conversation.id,
        sender=AssistantMessageSender.ASSISTANT,
        content="Second message",
        owner_type=AssistantConversationOwnerType.CUSTOMER,
        account_id=customer.id,
    )

    messages = get_conversation_messages(
        db_session,
        conversation_id=conversation.id,
        owner_type=AssistantConversationOwnerType.CUSTOMER,
        account_id=customer.id,
    )

    assert [message.id for message in messages] == [
        first.id,
        second.id,
    ]
    assert [message.content for message in messages] == [
        "First message",
        "Second message",
    ]


def test_customer_cannot_add_message_to_another_customers_conversation(
    db_session,
    customer,
    another_customer,
):
    conversation, _session_token = create_conversation(
        db_session,
        owner_type=AssistantConversationOwnerType.CUSTOMER,
        account_id=customer.id,
    )

    with pytest.raises(AssistantConversationAccessError):
        add_message(
            db_session,
            conversation_id=conversation.id,
            sender=AssistantMessageSender.USER,
            content="Unauthorized message",
            owner_type=AssistantConversationOwnerType.CUSTOMER,
            account_id=another_customer.id,
        )

    message_count = db_session.scalar(
        select(func.count()).select_from(AssistantMessage)
    )
    assert message_count == 0


def test_delete_conversation_also_deletes_its_messages(
    db_session,
    customer,
):
    conversation, _session_token = create_conversation(
        db_session,
        owner_type=AssistantConversationOwnerType.CUSTOMER,
        account_id=customer.id,
    )

    add_message(
        db_session,
        conversation_id=conversation.id,
        sender=AssistantMessageSender.USER,
        content="Please help.",
        owner_type=AssistantConversationOwnerType.CUSTOMER,
        account_id=customer.id,
    )

    delete_conversation(
        db_session,
        conversation_id=conversation.id,
        owner_type=AssistantConversationOwnerType.CUSTOMER,
        account_id=customer.id,
    )

    assert db_session.get(AssistantConversation, conversation.id) is None
    assert db_session.scalar(
        select(func.count()).select_from(AssistantMessage)
    ) == 0

def test_customer_deletion_cascades_to_owned_conversations_and_messages(
    db_session,
    customer,
):
    conversation, _session_token = create_conversation(
        db_session,
        owner_type=AssistantConversationOwnerType.CUSTOMER,
        account_id=customer.id,
    )
    conversation_id = conversation.id

    add_message(
        db_session,
        conversation_id=conversation_id,
        sender=AssistantMessageSender.USER,
        content="Hello",
        owner_type=AssistantConversationOwnerType.CUSTOMER,
        account_id=customer.id,
    )

    db_session.delete(customer)
    db_session.commit()

    assert db_session.get(AssistantConversation, conversation_id) is None
    assert db_session.scalar(
        select(func.count()).select_from(AssistantMessage)
    ) == 0

def test_agent_deletion_cascades_to_owned_conversations_and_messages(
    db_session,
    agent,
):
    conversation, _session_token = create_conversation(
        db_session,
        owner_type=AssistantConversationOwnerType.AGENT,
        account_id=agent.id,
    )
    conversation_id = conversation.id

    add_message(
        db_session,
        conversation_id=conversation_id,
        sender=AssistantMessageSender.USER,
        content="Investigate ticket TKT-001",
        owner_type=AssistantConversationOwnerType.AGENT,
        account_id=agent.id,
    )

    db_session.delete(agent)
    db_session.commit()

    assert db_session.get(AssistantConversation, conversation_id) is None
    assert db_session.scalar(
        select(func.count()).select_from(AssistantMessage)
    ) == 0


def test_database_rejects_invalid_conversation_ownership(db_session):
    invalid_conversation = AssistantConversation(
        owner_type=AssistantConversationOwnerType.PUBLIC,
        customer_id=1,
        agent_id=None,
        public_session_token_hash="a" * 64,
    )

    db_session.add(invalid_conversation)

    with pytest.raises(IntegrityError):
        db_session.commit()

    db_session.rollback()