
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt

from backend.app.config import AuthSettings


def create_access_token(
    agent_id: int,
    settings: AuthSettings,
) -> str:
    """Create a signed JWT access token for an agent."""
    if agent_id <= 0:
        raise ValueError("Agent ID must be a positive integer.")

    issued_at = datetime.now(UTC)
    expires_at = issued_at + timedelta(
        minutes=settings.jwt_access_token_expire_minutes,
    )

    payload = {
        "sub": str(agent_id),
        "iat": issued_at,
        "exp": expires_at,
    }

    return jwt.encode(
        payload,
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )


def decode_access_token(
    token: str,
    settings: AuthSettings,
) -> dict[str, Any]:
    """Decode and validate a signed JWT access token."""
    payload = jwt.decode(
        token,
        settings.jwt_secret_key,
        algorithms=[settings.jwt_algorithm],
        options={
            "require": ["sub", "iat", "exp"],
        },
    )

    subject = payload.get("sub")

    if not isinstance(subject, str) or not subject.isdigit():
        raise jwt.InvalidTokenError("Invalid agent subject.")

    if int(subject) <= 0:
        raise jwt.InvalidTokenError("Invalid agent subject.")

    return payload
