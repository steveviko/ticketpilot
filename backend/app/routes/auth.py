from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.app.config import AuthSettings
from backend.app.dependencies import get_db
from backend.app.models.agent import Agent
from backend.app.schemas.auth import LoginRequest, TokenResponse
from backend.app.services.password_service import verify_password
from backend.app.services.token_service import create_access_token

router = APIRouter(
    prefix="/api/v1/auth",
    tags=["Authentication"],
)


@router.post(
    "/login",
    response_model=TokenResponse,
)
def login(
    login_data: LoginRequest,
    db: Annotated[Session, Depends(get_db)],
) -> TokenResponse:
    """Authenticate an agent and return an access token."""
    statement = select(Agent).where(
        func.lower(Agent.email) == login_data.email.lower(),
    )

    agent = db.scalar(statement)

    invalid_credentials = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid email or password.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if agent is None:
        raise invalid_credentials

    if not agent.is_active:
        raise invalid_credentials

    if not verify_password(
        login_data.password,
        agent.password_hash,
    ):
        raise invalid_credentials

    settings = AuthSettings()

    access_token = create_access_token(
        agent_id=agent.id,
        settings=settings,
    )

    return TokenResponse(
        access_token=access_token,
    )