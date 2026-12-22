from unittest.mock import patch

from backend.app.config import Settings
from backend.app.services.gemini_client import create_gemini_client


def test_create_gemini_client():
    settings = Settings.__new__(Settings)
    settings.gemini_api_key = "test-api-key"

    with patch(
        "backend.app.services.gemini_client.genai.Client"
    ) as mock_client:
        client = create_gemini_client(settings)

    mock_client.assert_called_once_with(
        api_key="test-api-key",
    )

    assert client == mock_client.return_value