
from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

import backend.app.routes.assistant as assistant_routes
from backend.app.dependencies import (
    AssistantIdentity,
    get_assistant_identity,
    get_db,
)
from backend.app.main import app
from backend.app.services.assistant_conversation_service import (
    AssistantConversationAccessError,
)

PUBLIC_TOKEN = "p" * 43


@pytest.fixture
def assistant_history_api(monkeypatch):
    identity = {"value": AssistantIdentity(role="public", account_id=None)}
    db = MagicMock(spec=Session)
    history_service = MagicMock()

    created_at = datetime(2026, 12, 31, 8, 0, tzinfo=UTC)

    history_service.return_value = [
        SimpleNamespace(
            id=1,
            sender="user",
            content="Hello",
            created_at=created_at,
        ),
        SimpleNamespace(
            id=2,
            sender="assistant",
            content="How can I help?",
            created_at=created_at,
        ),
    ]

    app.dependency_overrides[get_assistant_identity] = (
        lambda: identity["value"]
    )
    app.dependency_overrides[get_db] = lambda: db

    monkeypatch.setattr(
        assistant_routes,
        "get_conversation_messages",
        history_service,
        raising=False,
    )

    client = TestClient(app)

    yield client, identity, history_service, db, created_at

    app.dependency_overrides.clear()


def test_public_user_can_retrieve_history_with_session_token(
    assistant_history_api,
):
    client, _, history_service, db, created_at = assistant_history_api

    response = client.get(
        "/api/v1/assistant/conversations/101",
        headers={"X-Assistant-Session-Token": PUBLIC_TOKEN},
    )

    assert response.status_code == 200
    assert response.json() == {
        "conversation_id": 101,
        "messages": [
            {
                "id": 1,
                "sender": "user",
                "content": "Hello",
                "created_at": created_at.isoformat().replace("+00:00", "Z"),
            },
            {
                "id": 2,
                "sender": "assistant",
                "content": "How can I help?",
                "created_at": created_at.isoformat().replace("+00:00", "Z"),
            },
        ],
    }

    history_service.assert_called_once()
    arguments = history_service.call_args.kwargs

    assert arguments["db"] is db
    assert arguments["conversation_id"] == 101
    assert arguments["public_session_token"] == PUBLIC_TOKEN


@pytest.mark.parametrize(
    "role,account_id",
    [
        ("customer", 12),
        ("agent", 7),
    ],
)
def test_authenticated_user_can_retrieve_owned_history(
    assistant_history_api,
    role,
    account_id,
):
    client, identity, history_service, _, _ = assistant_history_api

    identity["value"] = AssistantIdentity(
        role=role,
        account_id=account_id,
    )

    response = client.get(
        "/api/v1/assistant/conversations/101",
    )

    assert response.status_code == 200

    arguments = history_service.call_args.kwargs
    assert arguments["conversation_id"] == 101
    assert arguments["account_id"] == account_id
    assert arguments["public_session_token"] is None


def test_authenticated_user_cannot_use_public_session_token(
    assistant_history_api,
):
    client, identity, history_service, _, _ = assistant_history_api

    identity["value"] = AssistantIdentity(
        role="customer",
        account_id=12,
    )

    response = client.get(
        "/api/v1/assistant/conversations/101",
        headers={"X-Assistant-Session-Token": PUBLIC_TOKEN},
    )

    assert response.status_code == 400
    history_service.assert_not_called()


def test_missing_public_session_token_cannot_retrieve_history(
    assistant_history_api,
):
    client, _, history_service, _, _ = assistant_history_api

    history_service.side_effect = AssistantConversationAccessError()

    response = client.get(
        "/api/v1/assistant/conversations/101",
    )

    assert response.status_code == 404
    assert response.json()["detail"] == (
        "Assistant conversation not found."
    )


def test_inaccessible_conversation_returns_404(
    assistant_history_api,
):
    client, _, history_service, _, _ = assistant_history_api

    history_service.side_effect = AssistantConversationAccessError()

    response = client.get(
        "/api/v1/assistant/conversations/999",
        headers={"X-Assistant-Session-Token": PUBLIC_TOKEN},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == (
        "Assistant conversation not found."
    )


def test_history_rejects_non_positive_conversation_id(
    assistant_history_api,
):
    client, _, history_service, _, _ = assistant_history_api

    response = client.get(
        "/api/v1/assistant/conversations/0",
    )

    assert response.status_code == 422
    history_service.assert_not_called()
