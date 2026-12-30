from datetime import UTC, datetime, timedelta
from typing import Any

import jwt

from backend.app.config import AuthSettings


def _create_access_token(
    account_id: int,
    account_type: str,
    settings: AuthSettings,
) -> str:
    """Create a signed JWT access token for an account."""
    if account_id <= 0:
        raise ValueError("Account ID must be a positive integer.")

    issued_at = datetime.now(UTC)
    expires_at = issued_at + timedelta(
        minutes=settings.jwt_access_token_expire_minutes,
    )

    payload = {
        "sub": str(account_id),
        "type": account_type,
        "iat": issued_at,
        "exp": expires_at,
    }

    return jwt.encode(
        payload,
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )


def create_access_token(
    agent_id: int,
    settings: AuthSettings,
) -> str:
    """Create a signed JWT access token for an agent."""
    return _create_access_token(
        account_id=agent_id,
        account_type="agent",
        settings=settings,
    )


def create_customer_access_token(
    customer_id: int,
    settings: AuthSettings,
) -> str:
    """Create a signed JWT access token for a customer."""
    return _create_access_token(
        account_id=customer_id,
        account_type="customer",
        settings=settings,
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
            "require": ["sub", "type", "iat", "exp"],
        },
    )

    subject = payload.get("sub")
    account_type = payload.get("type")

    if not isinstance(subject, str) or not subject.isdigit():
        raise jwt.InvalidTokenError("Invalid account subject.")

    if int(subject) <= 0:
        raise jwt.InvalidTokenError("Invalid account subject.")

    if account_type not in {"agent", "customer"}:
        raise jwt.InvalidTokenError("Invalid account type.")

    return payload
