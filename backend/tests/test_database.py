from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase

from backend.app.config import DatabaseSettings
from backend.app.database import (
    Base,
    create_database_engine,
    create_session_factory,
)


def set_database_environment(monkeypatch):
    monkeypatch.setenv("DB_USER", "ticketpilot_user")
    monkeypatch.setenv("DB_PASSWORD", "test-password")
    monkeypatch.setenv("DB_HOST", "127.0.0.1")
    monkeypatch.setenv("DB_PORT", "5432")
    monkeypatch.setenv("DB_NAME", "ticketpilot")


def test_create_database_engine(monkeypatch):
    set_database_environment(monkeypatch)

    settings = DatabaseSettings()

    engine = create_database_engine(settings.database_url)

    assert engine.dialect.name == "postgresql"
    assert engine.dialect.driver == "psycopg"

    engine.dispose()


def test_create_session_factory():
    engine = create_engine("sqlite:///:memory:")

    session_factory = create_session_factory(engine)

    assert session_factory.kw["bind"] is engine
    assert session_factory.kw["autoflush"] is False
    assert session_factory.kw["autocommit"] is False

    engine.dispose()


def test_base_is_declarative_base():
    assert issubclass(Base, DeclarativeBase)