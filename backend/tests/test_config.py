
import pytest

from backend.app.config import AuthSettings, Settings


def test_load_api_key_from_environment(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-api-key")

    settings = Settings()

    assert settings.gemini_api_key == "test-api-key"


def test_load_default_model_name(monkeypatch):
    monkeypatch.setattr(
            "backend.app.config.load_dotenv",
            lambda *args, **kwargs: None,
    )
    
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
    monkeypatch.setattr(
            "backend.app.config.load_dotenv",
            lambda *args, **kwargs: None,
    )
    
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    with pytest.raises(ValueError, match="GEMINI_API_KEY"):
        Settings()

def test_load_auth_settings_from_environment(monkeypatch):
    monkeypatch.setenv("JWT_SECRET_KEY", "a" * 64)
    monkeypatch.setenv("JWT_ALGORITHM", "HS256")
    monkeypatch.setenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "45")

    settings = AuthSettings()

    assert settings.jwt_secret_key == "a" * 64
    assert settings.jwt_algorithm == "HS256"
    assert settings.jwt_access_token_expire_minutes == 45


def test_load_default_auth_settings(monkeypatch):
    monkeypatch.setenv("JWT_SECRET_KEY", "a" * 64)
    monkeypatch.delenv("JWT_ALGORITHM", raising=False)
    monkeypatch.delenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", raising=False)

    settings = AuthSettings()

    assert settings.jwt_algorithm == "HS256"
    assert settings.jwt_access_token_expire_minutes == 30


def test_reject_missing_jwt_secret(monkeypatch):
    monkeypatch.delenv("JWT_SECRET_KEY", raising=False)

    monkeypatch.setattr(
        "backend.app.config.load_dotenv",
        lambda *args, **kwargs: None,
    )

    with pytest.raises(ValueError, match="JWT_SECRET_KEY"):
        AuthSettings()

def test_reject_short_jwt_secret(monkeypatch):
    monkeypatch.setenv("JWT_SECRET_KEY", "too-short")

    with pytest.raises(ValueError, match="at least 32 characters"):
        AuthSettings()


def test_reject_non_integer_token_expiration(monkeypatch):
    monkeypatch.setenv("JWT_SECRET_KEY", "a" * 64)
    monkeypatch.setenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "thirty")

    with pytest.raises(ValueError, match="positive integer"):
        AuthSettings()


def test_reject_non_positive_token_expiration(monkeypatch):
    monkeypatch.setenv("JWT_SECRET_KEY", "a" * 64)
    monkeypatch.setenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "0")

    with pytest.raises(ValueError, match="positive integer"):
        AuthSettings()