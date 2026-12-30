from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.app.config import AuthSettings
from backend.app.dependencies import get_db
from backend.app.models.agent import Agent
from backend.app.models.customer import Customer
from backend.app.schemas.auth import (
    CustomerRegistrationRequest,
    CustomerRegistrationResponse,
    LoginRequest,
    TokenResponse,
)
from backend.app.services.password_service import (
    hash_password,
    verify_password,
)
from backend.app.services.token_service import (
    create_access_token,
    create_customer_access_token,
)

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


@router.post(
    "/customer/login",
    response_model=TokenResponse,
)
def login_customer(
    login_data: LoginRequest,
    db: Annotated[Session, Depends(get_db)],
) -> TokenResponse:
    """Authenticate a customer and return an access token."""
    statement = select(Customer).where(
        func.lower(Customer.email) == login_data.email.lower(),
    )

    customer = db.scalar(statement)

    invalid_credentials = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid email or password.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if customer is None:
        raise invalid_credentials

    if customer.password_hash is None:
        raise invalid_credentials

    if not verify_password(
        login_data.password,
        customer.password_hash,
    ):
        raise invalid_credentials

    settings = AuthSettings()

    access_token = create_customer_access_token(
        customer_id=customer.id,
        settings=settings,
    )

    return TokenResponse(
        access_token=access_token,
    )


@router.post(
    "/customer/register",
    response_model=CustomerRegistrationResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_customer(
    registration_data: CustomerRegistrationRequest,
    db: Annotated[Session, Depends(get_db)],
) -> CustomerRegistrationResponse:
    """Register a new customer account."""
    existing_customer = db.scalar(
        select(Customer).where(
            func.lower(Customer.email) == registration_data.email,
        ),
    )

    if existing_customer is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    customer = Customer(
        full_name=registration_data.full_name,
        email=registration_data.email,
        password_hash=hash_password(registration_data.password),
        phone=registration_data.phone,
    )

    db.add(customer)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        ) from None

    db.refresh(customer)

    return CustomerRegistrationResponse.model_validate(customer)
