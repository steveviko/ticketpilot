from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.app.main import app

client = TestClient(app)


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