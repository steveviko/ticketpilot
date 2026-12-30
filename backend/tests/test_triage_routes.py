
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from google.genai.errors import APIError

from backend.app.dependencies import get_current_agent
from backend.app.main import app
from backend.app.services.gemini_service import TriageResult


client = TestClient(app)


@pytest.fixture(autouse=True)
def authenticate_triage_tests():
    """Simulate an authenticated agent for triage tests."""
    previous_overrides = app.dependency_overrides.copy()

    app.dependency_overrides[get_current_agent] = lambda: MagicMock()

    yield

    app.dependency_overrides.clear()
    app.dependency_overrides.update(previous_overrides)


def test_triage_endpoint_returns_structured_result():
    expected_result = TriageResult(
        category="billing",
        tools_called=[
            "classify_ticket_category",
            "check_refund_eligibility",
        ],
        drafted_reply="Your order qualifies under our demo refund policy.",
        safety_limit_reached=False,
    )

    with (
        patch("backend.app.routes.triage.Settings") as mock_settings,
        patch("backend.app.routes.triage.create_gemini_client") as mock_client,
        patch("backend.app.routes.triage.GeminiService") as mock_service,
    ):
        mock_settings.return_value.gemini_api_key = "test-api-key"
        mock_settings.return_value.gemini_model = "gemini-test-model"

        mock_service.return_value.triage_ticket_result.return_value = (
            expected_result
        )

        response = client.post(
            "/api/v1/triage",
            json={
                "subject": "Refund request",
                "body": "Please refund my payment for ORD-1002.",
                "customer_email": "customer@example.com",
                "order_id": "ORD-1002",
            },
        )

    assert response.status_code == 200

    assert response.json() == {
        "category": "billing",
        "tools_called": [
            "classify_ticket_category",
            "check_refund_eligibility",
        ],
        "drafted_reply": (
            "Your order qualifies under our demo refund policy."
        ),
        "safety_limit_reached": False,
    }

    mock_client.assert_called_once_with(
        mock_settings.return_value,
    )

    mock_service.assert_called_once_with(
        client=mock_client.return_value,
        model="gemini-test-model",
    )

    mock_service.return_value.triage_ticket_result.assert_called_once_with(
        "Ticket subject: Refund request\n"
        "Ticket body: Please refund my payment for ORD-1002.\n"
        "Customer email: customer@example.com\n"
        "Order ID: ORD-1002"
    )


def test_triage_endpoint_accepts_missing_optional_metadata():
    expected_result = TriageResult(
        category="bug",
        tools_called=["classify_ticket_category"],
        drafted_reply="Thank you for reporting this issue.",
        safety_limit_reached=False,
    )

    with (
        patch("backend.app.routes.triage.Settings") as mock_settings,
        patch("backend.app.routes.triage.create_gemini_client"),
        patch("backend.app.routes.triage.GeminiService") as mock_service,
    ):
        mock_settings.return_value.gemini_api_key = "test-api-key"
        mock_settings.return_value.gemini_model = "gemini-test-model"

        mock_service.return_value.triage_ticket_result.return_value = (
            expected_result
        )

        response = client.post(
            "/api/v1/triage",
            json={
                "subject": "Application crashes",
                "body": "The application crashes when I log in.",
            },
        )

    assert response.status_code == 200

    mock_service.return_value.triage_ticket_result.assert_called_once_with(
        "Ticket subject: Application crashes\n"
        "Ticket body: The application crashes when I log in."
    )


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"body": "My application is broken."},
        {"subject": "Application issue"},
        {"subject": "", "body": "My application is broken."},
        {"subject": "Application issue", "body": ""},
        {"subject": "   ", "body": "My application is broken."},
        {"subject": "Application issue", "body": "   "},
        {"subject": 123, "body": "My application is broken."},
        {"subject": "Application issue", "body": 123},
    ],
)
def test_triage_endpoint_rejects_invalid_ticket_input(payload):
    response = client.post(
        "/api/v1/triage",
        json=payload,
    )

    assert response.status_code == 422


def test_triage_endpoint_handles_missing_api_configuration():
    with (
        patch("backend.app.routes.triage.Settings") as mock_settings,
        patch("backend.app.routes.triage.create_gemini_client") as mock_client,
    ):
        mock_settings.side_effect = ValueError(
            "GEMINI_API_KEY is required."
        )

        test_client = TestClient(
            app,
            raise_server_exceptions=False,
        )

        response = test_client.post(
            "/api/v1/triage",
            json={
                "subject": "Refund request",
                "body": "Please refund my payment.",
            },
        )

    assert response.status_code == 503

    assert response.json() == {
        "detail": "AI service is not configured.",
    }

    mock_client.assert_not_called()


def test_triage_endpoint_handles_gemini_quota_error():
    with (
        patch("backend.app.routes.triage.Settings") as mock_settings,
        patch("backend.app.routes.triage.create_gemini_client"),
        patch("backend.app.routes.triage.GeminiService") as mock_service,
    ):
        mock_settings.return_value.gemini_api_key = "test-api-key"
        mock_settings.return_value.gemini_model = "gemini-test-model"

        mock_service.return_value.triage_ticket_result.side_effect = APIError(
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
            "/api/v1/triage",
            json={
                "subject": "Refund request",
                "body": "Please refund my payment.",
            },
        )

    assert response.status_code == 503

    assert response.json() == {
        "detail": "AI service is temporarily unavailable.",
    }


def test_triage_endpoint_handles_other_gemini_api_errors():
    with (
        patch("backend.app.routes.triage.Settings") as mock_settings,
        patch("backend.app.routes.triage.create_gemini_client"),
        patch("backend.app.routes.triage.GeminiService") as mock_service,
    ):
        mock_settings.return_value.gemini_api_key = "test-api-key"
        mock_settings.return_value.gemini_model = "gemini-test-model"

        mock_service.return_value.triage_ticket_result.side_effect = APIError(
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
            "/api/v1/triage",
            json={
                "subject": "Refund request",
                "body": "Please refund my payment.",
            },
        )

    assert response.status_code == 502

    assert response.json() == {
        "detail": "AI service request failed.",
    }


def test_triage_endpoint_handles_invalid_gemini_response():
    with (
        patch("backend.app.routes.triage.Settings") as mock_settings,
        patch("backend.app.routes.triage.create_gemini_client"),
        patch("backend.app.routes.triage.GeminiService") as mock_service,
    ):
        mock_settings.return_value.gemini_api_key = "test-api-key"
        mock_settings.return_value.gemini_model = "gemini-test-model"

        mock_service.return_value.triage_ticket_result.side_effect = ValueError(
            "Gemini returned no response candidates."
        )

        test_client = TestClient(
            app,
            raise_server_exceptions=False,
        )

        response = test_client.post(
            "/api/v1/triage",
            json={
                "subject": "Refund request",
                "body": "Please refund my payment.",
            },
        )

    assert response.status_code == 502

    assert response.json() == {
        "detail": "AI service returned an invalid response.",
    }
