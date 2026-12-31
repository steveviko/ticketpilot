
from collections.abc import Generator
from dataclasses import dataclass
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session, sessionmaker

from backend.app.config import AuthSettings
from backend.app.models.agent import Agent
from backend.app.models.customer import Customer
from backend.app.services.token_service import decode_access_token

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class AssistantIdentity:
    """Represent the authenticated identity accessing the AI assistant."""

    role: str
    account_id: int | None


def get_session_factory(request: Request) -> sessionmaker[Session]:
    return request.app.state.session_factory


def get_db(
    session_factory: Annotated[
        sessionmaker[Session],
        Depends(get_session_factory),
    ],
) -> Generator[Session, None, None]:
    db = session_factory()

    try:
        yield db
    finally:
        db.close()


def get_assistant_identity(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
) -> AssistantIdentity:
    """Resolve public, customer, or agent identity for the AI assistant."""
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or missing authentication credentials.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    authorization = request.headers.get("Authorization")

    # Requests without credentials are treated as public visitors.
    if authorization is None:
        return AssistantIdentity(role="public", account_id=None)

    # If credentials are supplied, they must be a valid Bearer token.
    scheme, separator, token = authorization.partition(" ")

    if (
        not separator
        or scheme.lower() != "bearer"
        or not token
        or any(character.isspace() for character in token)
    ):
        raise unauthorized

    try:
        settings = AuthSettings()
        payload = decode_access_token(token, settings)

        account_type = payload["type"]
        account_id = int(payload["sub"])

    except (jwt.InvalidTokenError, KeyError, TypeError, ValueError):
        raise unauthorized from None

    if account_type == "agent":
        agent = db.get(Agent, account_id)

        if agent is None or not agent.is_active:
            raise unauthorized

        return AssistantIdentity(
            role="agent",
            account_id=agent.id,
        )

    if account_type == "customer":
        customer = db.get(Customer, account_id)

        if customer is None or customer.password_hash is None:
            raise unauthorized

        return AssistantIdentity(
            role="customer",
            account_id=customer.id,
        )

    raise unauthorized


def get_current_agent(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(bearer_scheme),
    ],
    db: Annotated[Session, Depends(get_db)],
) -> Agent:
    """Authenticate a request and return its active agent."""
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or missing authentication credentials.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if credentials is None:
        raise unauthorized

    try:
        settings = AuthSettings()

        payload = decode_access_token(
            credentials.credentials,
            settings,
        )

        if payload["type"] != "agent":
            raise unauthorized

        agent_id = int(payload["sub"])

    except (jwt.InvalidTokenError, KeyError, TypeError, ValueError):
        raise unauthorized from None

    agent = db.get(Agent, agent_id)

    if agent is None or not agent.is_active:
        raise unauthorized

    return agent


def get_current_customer(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(bearer_scheme),
    ],
    db: Annotated[Session, Depends(get_db)],
) -> Customer:
    """Authenticate a request and return its registered customer."""
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or missing authentication credentials.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if credentials is None:
        raise unauthorized

    try:
        settings = AuthSettings()

        payload = decode_access_token(
            credentials.credentials,
            settings,
        )

        if payload["type"] != "customer":
            raise unauthorized

        customer_id = int(payload["sub"])

    except (jwt.InvalidTokenError, KeyError, TypeError, ValueError):
        raise unauthorized from None

    customer = db.get(Customer, customer_id)

    if customer is None or customer.password_hash is None:
        raise unauthorized

    return customer
