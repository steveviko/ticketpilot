
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient
from google.genai.errors import APIError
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
from backend.app.services.assistant_service import AssistantResponse

PUBLIC_TOKEN = "p" * 43


@pytest.fixture
def assistant_api(monkeypatch):
    identity = {"value": AssistantIdentity(role="public", account_id=None)}
    db = MagicMock(spec=Session)

    app.dependency_overrides[get_assistant_identity] = (
        lambda: identity["value"]
    )
    app.dependency_overrides[get_db] = lambda: db

    service = MagicMock()
    service.generate_response.return_value = AssistantResponse(
        conversation_id=101,
        response="How can I help you?",
        public_session_token=PUBLIC_TOKEN,
    )

    monkeypatch.setattr(
        assistant_routes,
        "Settings",
        lambda: SimpleNamespace(gemini_model="test-model"),
    )
    monkeypatch.setattr(
        assistant_routes,
        "create_gemini_client",
        lambda settings: object(),
    )
    monkeypatch.setattr(
        assistant_routes,
        "AssistantService",
        lambda client, model: service,
    )

    client = TestClient(app)

    yield client, identity, service, db

    app.dependency_overrides.clear()


def test_public_conversation_returns_session_token(assistant_api):
    client, _, service, _ = assistant_api

    response = client.post(
        "/api/v1/assistant/conversations",
        json={"message": "Hello"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "conversation_id": 101,
        "response": "How can I help you?",
        "public_session_token": PUBLIC_TOKEN,
    }
    service.generate_response.assert_called_once()


@pytest.mark.parametrize(
    "role,account_id",
    [
        ("customer", 12),
        ("agent", 7),
    ],
)
def test_authenticated_conversation_does_not_return_public_token(
    assistant_api,
    role,
    account_id,
):
    client, identity, _, _ = assistant_api

    identity["value"] = AssistantIdentity(
        role=role,
        account_id=account_id,
    )

    response = client.post(
        "/api/v1/assistant/conversations",
        json={"message": "Hello"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "conversation_id": 101,
        "response": "How can I help you?",
        "public_session_token": None,
    }


def test_public_conversation_forwards_existing_session(
    assistant_api,
):
    client, _, service, _ = assistant_api

    response = client.post(
        "/api/v1/assistant/conversations",
        json={
            "message": "Continue our conversation",
            "conversation_id": 101,
            "public_session_token": PUBLIC_TOKEN,
        },
    )

    assert response.status_code == 200

    service.generate_response.assert_called_once()
    call_arguments = service.generate_response.call_args.kwargs

    assert call_arguments["conversation_id"] == 101
    assert call_arguments["public_session_token"] == PUBLIC_TOKEN


def test_authenticated_user_cannot_submit_public_session_token(
    assistant_api,
):
    client, identity, service, _ = assistant_api

    identity["value"] = AssistantIdentity(
        role="customer",
        account_id=12,
    )

    response = client.post(
        "/api/v1/assistant/conversations",
        json={
            "message": "Hello",
            "public_session_token": PUBLIC_TOKEN,
        },
    )

    assert response.status_code == 400
    service.generate_response.assert_not_called()


def test_inaccessible_conversation_returns_404(assistant_api):
    client, _, service, _ = assistant_api

    service.generate_response.side_effect = (
        AssistantConversationAccessError()
    )

    response = client.post(
        "/api/v1/assistant/conversations",
        json={
            "message": "Continue conversation",
            "conversation_id": 999,
            "public_session_token": PUBLIC_TOKEN,
        },
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Assistant conversation not found."


def test_missing_gemini_configuration_returns_503(
    assistant_api,
    monkeypatch,
):
    client, _, service, _ = assistant_api

    def raise_configuration_error():
        raise ValueError("Missing Gemini configuration")

    monkeypatch.setattr(
        assistant_routes,
        "Settings",
        raise_configuration_error,
    )

    response = client.post(
        "/api/v1/assistant/conversations",
        json={"message": "Hello"},
    )

    assert response.status_code == 503
    service.generate_response.assert_not_called()


def test_invalid_assistant_response_returns_502(
    assistant_api,
):
    client, _, service, _ = assistant_api

    service.generate_response.side_effect = ValueError(
        "Invalid Gemini response"
    )

    response = client.post(
        "/api/v1/assistant/conversations",
        json={"message": "Hello"},
    )

    assert response.status_code == 502
    assert response.json()["detail"] == (
        "AI service returned an invalid response."
    )


def test_empty_message_returns_422(assistant_api):
    client, _, service, _ = assistant_api

    response = client.post(
        "/api/v1/assistant/conversations",
        json={"message": "   "},
    )

    assert response.status_code == 422
    service.generate_response.assert_not_called()


def test_assistant_endpoint_handles_gemini_quota_error(
    assistant_api,
):
    client, _, service, _ = assistant_api

    service.generate_response.side_effect = APIError(
        code=429,
        response_json={
            "message": "Gemini quota exceeded.",
            "status": "RESOURCE_EXHAUSTED",
        },
    )

    response = client.post(
        "/api/v1/assistant/conversations",
        json={"message": "Hello"},
    )

    assert response.status_code == 503
    assert response.json() == {
        "detail": "AI service is temporarily unavailable.",
    }


def test_assistant_endpoint_handles_other_gemini_api_errors(
    assistant_api,
):
    client, _, service, _ = assistant_api

    service.generate_response.side_effect = APIError(
        code=401,
        response_json={
            "message": "Invalid Gemini API key.",
            "status": "UNAUTHENTICATED",
        },
    )

    response = client.post(
        "/api/v1/assistant/conversations",
        json={"message": "Hello"},
    )

    assert response.status_code == 502
    assert response.json() == {
        "detail": "AI service request failed.",
    }
