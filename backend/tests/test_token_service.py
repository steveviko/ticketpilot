from datetime import UTC, datetime, timedelta

import jwt
import pytest

from backend.app.config import AuthSettings
from backend.app.services.token_service import (
    create_access_token,
    create_customer_access_token,
    decode_access_token,
)


@pytest.fixture
def auth_settings(monkeypatch):
    monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-" * 4)
    monkeypatch.setenv("JWT_ALGORITHM", "HS256")
    monkeypatch.setenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "30")

    return AuthSettings()

def test_create_access_token_returns_valid_token(auth_settings):
    token = create_access_token(
        agent_id=1,
        settings=auth_settings,
    )

    payload = jwt.decode(
        token,
        auth_settings.jwt_secret_key,
        algorithms=[auth_settings.jwt_algorithm],
    )

    assert payload["sub"] == "1"
    assert payload["type"] == "agent"
    assert "exp" in payload
    assert "iat" in payload

def test_decode_access_token_returns_agent_id(auth_settings):
    token = create_access_token(
        agent_id=42,
        settings=auth_settings,
    )

    payload = decode_access_token(
        token,
        settings=auth_settings,
    )

    assert payload["sub"] == "42"
    assert payload["type"] == "agent"

def test_create_customer_access_token_returns_customer_token(auth_settings):
    token = create_customer_access_token(
        customer_id=7,
        settings=auth_settings,
    )

    payload = jwt.decode(
        token,
        auth_settings.jwt_secret_key,
        algorithms=[auth_settings.jwt_algorithm],
    )

    assert payload["sub"] == "7"
    assert payload["type"] == "customer"
    assert "exp" in payload
    assert "iat" in payload


def test_decode_access_token_rejects_unsupported_account_type(auth_settings):
    issued_at = datetime.now(UTC)
    payload = {
        "sub": "1",
        "type": "administrator",
        "iat": issued_at,
        "exp": issued_at + timedelta(minutes=5),
    }

    invalid_token = jwt.encode(
        payload,
        auth_settings.jwt_secret_key,
        algorithm=auth_settings.jwt_algorithm,
    )

    with pytest.raises(jwt.InvalidTokenError):
        decode_access_token(
            invalid_token,
            settings=auth_settings,
        )

def test_decode_access_token_rejects_invalid_signature(auth_settings):
    invalid_token = jwt.encode(
        {"sub": "1"},
        "different-test-signing-key-for-tests",
        algorithm="HS256",
    )

    with pytest.raises(jwt.InvalidTokenError):
        decode_access_token(
            invalid_token,
            settings=auth_settings,
        )

def test_decode_access_token_rejects_expired_token(auth_settings):
    expired_payload = {
        "sub": "1",
        "type": "agent",
        "iat": datetime.now(UTC) - timedelta(minutes=10),
        "exp": datetime.now(UTC) - timedelta(minutes=5),
    }

    expired_token = jwt.encode(
        expired_payload,
        auth_settings.jwt_secret_key,
        algorithm=auth_settings.jwt_algorithm,
    )

    with pytest.raises(jwt.ExpiredSignatureError):
        decode_access_token(
            expired_token,
            settings=auth_settings,
        )