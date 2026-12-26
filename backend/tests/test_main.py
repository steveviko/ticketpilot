
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from google.genai.errors import APIError

from backend.app.dependencies import get_current_agent
from backend.app.main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def authenticate_chat_tests():
    """Simulate an authenticated agent for every test in this module."""
    previous_overrides = app.dependency_overrides.copy()

    app.dependency_overrides[get_current_agent] = lambda: MagicMock()

    yield

    app.dependency_overrides.clear()
    app.dependency_overrides.update(previous_overrides)


def test_chat_endpoint_returns_ai_response():
    with (
        patch("backend.app.main.Settings") as mock_settings,
        patch("backend.app.main.create_gemini_client") as mock_client,
        patch("backend.app.main.GeminiService") as mock_service,
    ):
        mock_settings.return_value.gemini_api_key = "test-api-key"
        mock_settings.return_value.gemini_model = "gemini-test-model"

        mock_service.return_value.generate_response.return_value = (
            "Your order ORD-1001 has been shipped."
        )

        response = client.post(
            "/api/v1/chat",
            json={
                "message": "Where is my order ORD-1001?",
            },
        )

    assert response.status_code == 200

    assert response.json() == {
        "response": "Your order ORD-1001 has been shipped.",
    }

    mock_client.assert_called_once_with(
        mock_settings.return_value,
    )

    mock_service.assert_called_once_with(
        client=mock_client.return_value,
        model="gemini-test-model",
    )

    mock_service.return_value.generate_response.assert_called_once_with(
        "Where is my order ORD-1001?"
    )


def test_chat_endpoint_rejects_missing_message():
    response = client.post(
        "/api/v1/chat",
        json={},
    )

    assert response.status_code == 422


def test_chat_endpoint_rejects_non_string_message():
    response = client.post(
        "/api/v1/chat",
        json={
            "message": 123,
        },
    )

    assert response.status_code == 422


def test_chat_endpoint_rejects_empty_message():
    response = client.post(
        "/api/v1/chat",
        json={
            "message": "",
        },
    )

    assert response.status_code == 422


def test_chat_endpoint_handles_gemini_quota_error():
    with (
        patch("backend.app.main.Settings") as mock_settings,
        patch("backend.app.main.create_gemini_client"),
        patch("backend.app.main.GeminiService") as mock_service,
    ):
        mock_settings.return_value.gemini_api_key = "test-api-key"
        mock_settings.return_value.gemini_model = "gemini-test-model"

        mock_service.return_value.generate_response.side_effect = APIError(
            code=429,
            response_json={
                "message": "Gemini quota exceeded.",
                "status": "RESOURCE_EXHAUSTED",
            },
        )

        test_client = TestClient(
            app,
            raise_server_exceptions=False,
        )

        response = test_client.post(
            "/api/v1/chat",
            json={
                "message": "Where is my order ORD-1001?",
            },
        )

    assert response.status_code == 503

    assert response.json() == {
        "detail": "AI service is temporarily unavailable.",
    }


def test_chat_endpoint_handles_other_gemini_api_errors():
    with (
        patch("backend.app.main.Settings") as mock_settings,
        patch("backend.app.main.create_gemini_client"),
        patch("backend.app.main.GeminiService") as mock_service,
    ):
        mock_settings.return_value.gemini_api_key = "test-api-key"
        mock_settings.return_value.gemini_model = "gemini-test-model"

        mock_service.return_value.generate_response.side_effect = APIError(
            code=401,
            response_json={
                "message": "Invalid Gemini API key.",
                "status": "UNAUTHENTICATED",
            },
        )

        test_client = TestClient(
            app,
            raise_server_exceptions=False,
        )

        response = test_client.post(
            "/api/v1/chat",
            json={
                "message": "Where is my order ORD-1001?",
            },
        )

    assert response.status_code == 502

    assert response.json() == {
        "detail": "AI service request failed.",
    }


def test_chat_endpoint_handles_invalid_gemini_response():
    with (
        patch("backend.app.main.Settings") as mock_settings,
        patch("backend.app.main.create_gemini_client"),
        patch("backend.app.main.GeminiService") as mock_service,
    ):
        mock_settings.return_value.gemini_api_key = "test-api-key"
        mock_settings.return_value.gemini_model = "gemini-test-model"

        mock_service.return_value.generate_response.side_effect = ValueError(
            "Gemini returned no response candidates."
        )

        test_client = TestClient(
            app,
            raise_server_exceptions=False,
        )

        response = test_client.post(
            "/api/v1/chat",
            json={
                "message": "Where is my order ORD-1001?",
            },
        )

    assert response.status_code == 502

    assert response.json() == {
        "detail": "AI service returned an invalid response.",
    }


def test_chat_endpoint_handles_missing_api_configuration():
    with (
        patch("backend.app.main.Settings") as mock_settings,
        patch("backend.app.main.create_gemini_client") as mock_client,
    ):
        mock_settings.side_effect = ValueError(
            "GEMINI_API_KEY is required."
        )

        test_client = TestClient(
            app,
            raise_server_exceptions=False,
        )

        response = test_client.post(
            "/api/v1/chat",
            json={
                "message": "Where is my order ORD-1001?",
            },
        )

    assert response.status_code == 503

    assert response.json() == {
        "detail": "AI service is not configured.",
    }

    mock_client.assert_not_called()


def test_chat_endpoint_does_not_hide_unexpected_errors():
    with (
        patch("backend.app.main.Settings") as mock_settings,
        patch("backend.app.main.create_gemini_client"),
        patch("backend.app.main.GeminiService") as mock_service,
    ):
        mock_settings.return_value.gemini_api_key = "test-api-key"
        mock_settings.return_value.gemini_model = "gemini-test-model"

        mock_service.return_value.generate_response.side_effect = RuntimeError(
            "Unexpected application failure."
        )

        test_client = TestClient(
            app,
            raise_server_exceptions=False,
        )

        response = test_client.post(
            "/api/v1/chat",
            json={
                "message": "Where is my order ORD-1001?",
            },
        )

    assert response.status_code == 500
    assert response.text == "Internal Server Error"


def test_app_lifespan_initializes_and_disposes_database_resources():
    mock_settings = MagicMock()
    mock_settings.database_url = "postgresql+psycopg://test:test@localhost/test"

    mock_engine = MagicMock()
    mock_session_factory = MagicMock()

    with (
        patch(
            "backend.app.main.DatabaseSettings",
            return_value=mock_settings,
        ),
        patch(
            "backend.app.main.create_database_engine",
            return_value=mock_engine,
        ) as mock_create_engine,
        patch(
            "backend.app.main.create_session_factory",
            return_value=mock_session_factory,
        ) as mock_create_session_factory,
    ):
        with TestClient(app):
            assert app.state.engine is mock_engine
            assert app.state.session_factory is mock_session_factory

        mock_create_engine.assert_called_once_with(
            mock_settings.database_url,
        )

        mock_create_session_factory.assert_called_once_with(
            mock_engine,
        )

        mock_engine.dispose.assert_called_once()
