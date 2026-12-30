from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from backend.app.dependencies import (
    get_current_agent,
    get_current_customer,
    get_db,
)
from backend.app.models.agent import Agent
from backend.app.models.customer import Customer
from backend.app.models.ticket import Ticket, TicketStatus
from backend.app.schemas.customer import (
    CustomerDashboardProfile,
    CustomerDashboardResponse,
    CustomerDashboardTicket,
    CustomerListResponse,
    CustomerResponse,
    CustomerTicketCreate,
    CustomerTicketListResponse,
    CustomerTicketSummary,
)
from backend.app.schemas.ticket import TicketResponse

router = APIRouter(
    prefix="/api/v1/customers",
    tags=["Customers"],
)


@router.get(
    "/me/dashboard",
    response_model=CustomerDashboardResponse,
)
def get_customer_dashboard(
    current_customer: Annotated[
        Customer,
        Depends(get_current_customer),
    ],
    db: Annotated[Session, Depends(get_db)],
):
    """Return dashboard information for the authenticated customer."""

    ticket_counts = {ticket_status.value: 0 for ticket_status in TicketStatus}

    status_counts = db.execute(
        select(
            Ticket.status,
            func.count(Ticket.id),
        )
        .where(Ticket.customer_id == current_customer.id)
        .group_by(Ticket.status)
    ).all()

    for ticket_status, count in status_counts:
        ticket_counts[ticket_status.value] = count

    total_tickets = sum(ticket_counts.values())

    recent_ticket_statement = (
        select(Ticket)
        .where(Ticket.customer_id == current_customer.id)
        .order_by(
            Ticket.updated_at.desc(),
            Ticket.id.desc(),
        )
        .limit(5)
    )

    recent_tickets = db.scalars(recent_ticket_statement).all()

    return CustomerDashboardResponse(
        customer=CustomerDashboardProfile.model_validate(current_customer),
        total_tickets=total_tickets,
        ticket_counts=ticket_counts,
        recent_tickets=[
            CustomerDashboardTicket.model_validate(ticket) for ticket in recent_tickets
        ],
    )


@router.post(
    "/me/tickets",
    response_model=CustomerTicketSummary,
    status_code=status.HTTP_201_CREATED,
)
def create_customer_ticket(
    ticket_data: CustomerTicketCreate,
    current_customer: Annotated[
        Customer,
        Depends(get_current_customer),
    ],
    db: Annotated[Session, Depends(get_db)],
):
    """Allow an authenticated customer to submit their own ticket."""

    ticket = Ticket(
        customer_id=current_customer.id,
        subject=ticket_data.subject,
        description=ticket_data.description,
        status=TicketStatus.OPEN,
        priority=ticket_data.priority,
    )

    db.add(ticket)
    db.commit()
    db.refresh(ticket)

    return CustomerTicketSummary.model_validate(ticket)


@router.get(
    "/me/tickets",
    response_model=CustomerTicketListResponse,
)
def list_customer_tickets(
    current_customer: Annotated[
        Customer,
        Depends(get_current_customer),
    ],
    db: Annotated[Session, Depends(get_db)],
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    """Return paginated ticket history belonging to the authenticated customer."""

    total = (
        db.scalar(
            select(func.count())
            .select_from(Ticket)
            .where(Ticket.customer_id == current_customer.id)
        )
        or 0
    )

    statement = (
        select(Ticket)
        .where(Ticket.customer_id == current_customer.id)
        .order_by(
            Ticket.created_at.desc(),
            Ticket.id.desc(),
        )
        .offset(offset)
        .limit(limit)
    )

    tickets = db.scalars(statement).all()

    return CustomerTicketListResponse(
        items=[CustomerTicketSummary.model_validate(ticket) for ticket in tickets],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("", response_model=CustomerListResponse)
def list_customers(
    current_agent: Annotated[Agent, Depends(get_current_agent)],
    db: Annotated[Session, Depends(get_db)],
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    total = db.scalar(select(func.count()).select_from(Customer)) or 0

    ticket_counts = (
        select(
            Ticket.customer_id,
            func.count(Ticket.id).label("ticket_count"),
        )
        .group_by(Ticket.customer_id)
        .subquery()
    )

    statement = (
        select(
            Customer,
            func.coalesce(
                ticket_counts.c.ticket_count,
                0,
            ).label("ticket_count"),
        )
        .outerjoin(
            ticket_counts,
            Customer.id == ticket_counts.c.customer_id,
        )
        .order_by(
            Customer.created_at.desc(),
            Customer.id.desc(),
        )
        .offset(offset)
        .limit(limit)
    )

    results = db.execute(statement).all()

    items = [
        CustomerResponse(
            id=customer.id,
            full_name=customer.full_name,
            email=customer.email,
            phone=customer.phone,
            created_at=customer.created_at,
            ticket_count=ticket_count,
        )
        for customer, ticket_count in results
    ]

    return CustomerListResponse(
        items=items,
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/{customer_id}", response_model=CustomerResponse)
def get_customer(
    customer_id: int,
    current_agent: Annotated[Agent, Depends(get_current_agent)],
    db: Annotated[Session, Depends(get_db)],
):
    customer = db.get(Customer, customer_id)

    if customer is None:
        raise HTTPException(
            status_code=404,
            detail="Customer not found",
        )

    ticket_count = (
        db.scalar(
            select(func.count())
            .select_from(Ticket)
            .where(Ticket.customer_id == customer_id)
        )
        or 0
    )

    return CustomerResponse(
        id=customer.id,
        full_name=customer.full_name,
        email=customer.email,
        phone=customer.phone,
        created_at=customer.created_at,
        ticket_count=ticket_count,
    )


@router.get(
    "/{customer_id}/tickets",
    response_model=list[TicketResponse],
)
def get_customer_tickets(
    customer_id: int,
    current_agent: Annotated[Agent, Depends(get_current_agent)],
    db: Annotated[Session, Depends(get_db)],
):
    customer = db.get(Customer, customer_id)

    if customer is None:
        raise HTTPException(
            status_code=404,
            detail="Customer not found",
        )

    statement = (
        select(Ticket)
        .options(joinedload(Ticket.customer))
        .where(Ticket.customer_id == customer_id)
        .order_by(
            Ticket.created_at.desc(),
            Ticket.id.desc(),
        )
    )

    return db.scalars(statement).all()
