import pytest

from backend.app.config import DatabaseSettings


def set_database_environment(monkeypatch):
    monkeypatch.setenv("DB_USER", "ticketpilot_user")
    monkeypatch.setenv("DB_PASSWORD", "test-password")
    monkeypatch.setenv("DB_HOST", "127.0.0.1")
    monkeypatch.setenv("DB_PORT", "5432")
    monkeypatch.setenv("DB_NAME", "ticketpilot")


def test_build_database_url(monkeypatch):
    set_database_environment(monkeypatch)

    settings = DatabaseSettings()

    assert settings.database_url.drivername == "postgresql+psycopg"
    assert settings.database_url.username == "ticketpilot_user"
    assert settings.database_url.password == "test-password"
    assert settings.database_url.host == "127.0.0.1"
    assert settings.database_url.port == 5432
    assert settings.database_url.database == "ticketpilot"


def test_support_passwords_with_special_characters(monkeypatch):
    set_database_environment(monkeypatch)
    monkeypatch.setenv("DB_PASSWORD", "test@password/123")

    settings = DatabaseSettings()

    assert settings.database_url.password == "test@password/123"


def test_reject_missing_database_environment_variable(monkeypatch):
    set_database_environment(monkeypatch)
    monkeypatch.delenv("DB_PASSWORD")

    monkeypatch.setattr(
        "backend.app.config.load_dotenv",
        lambda *args, **kwargs: None,
    )    

    with pytest.raises(ValueError, match="DB_PASSWORD"):
        DatabaseSettings()


def test_reject_invalid_database_port(monkeypatch):
    set_database_environment(monkeypatch)
    monkeypatch.setenv("DB_PORT", "invalid")

    with pytest.raises(ValueError, match="DB_PORT"):
        DatabaseSettings()