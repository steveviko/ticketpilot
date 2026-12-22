
import pytest

from backend.app.config import Settings


def test_load_api_key_from_environment(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-api-key")

    settings = Settings()

    assert settings.gemini_api_key == "test-api-key"


def test_load_default_model_name(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-api-key")
    monkeypatch.delenv("GEMINI_MODEL", raising=False)

    settings = Settings()

    assert settings.gemini_model == "gemini-2.5-flash"


def test_load_custom_model_name(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-api-key")
    monkeypatch.setenv("GEMINI_MODEL", "custom-test-model")

    settings = Settings()

    assert settings.gemini_model == "custom-test-model"


def test_reject_missing_api_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    with pytest.raises(ValueError, match="GEMINI_API_KEY"):
        Settings()
