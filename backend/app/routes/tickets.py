
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from backend.app.dependencies import get_current_agent, get_db
from backend.app.models.agent import Agent
from backend.app.models.customer import Customer
from backend.app.models.message import (
    Message,
    MessageAuthorType,
)
from backend.app.models.ticket import Ticket, TicketPriority 
from backend.app.models.ticket_event import (
    TicketEvent,
    TicketEventActorType,
    TicketEventType,
)
from backend.app.schemas.message import MessageCreate, MessageResponse
from backend.app.schemas.ticket import TicketCreate, TicketListResponse, TicketResponse
from backend.app.schemas.ticket_assignment import TicketAssignmentUpdate
from backend.app.schemas.ticket_priority import TicketPriorityUpdate
from backend.app.schemas.ticket_status import TicketStatusUpdate

router = APIRouter(
    prefix="/api/v1/tickets",
    tags=["Tickets"],
)


@router.get("", response_model=TicketListResponse)
def list_tickets(
    db: Annotated[Session, Depends(get_db)],
    current_agent: Annotated[Agent, Depends(get_current_agent)],
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> TicketListResponse:
    total = db.scalar(
        select(func.count()).select_from(Ticket),
    )

    statement = (
        select(Ticket)
        .options(joinedload(Ticket.customer))
        .order_by(Ticket.created_at.desc(), Ticket.id.desc())
        .limit(limit)
        .offset(offset)
    )

    tickets = db.scalars(statement).all()

    return TicketListResponse(
        items=tickets,
        total=total or 0,
        limit=limit,
        offset=offset,
    )

@router.post(
    "",
    response_model=TicketResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_ticket(
    ticket_data: TicketCreate,
    db: Annotated[Session, Depends(get_db)],
    current_agent: Annotated[Agent, Depends(get_current_agent)],
) -> TicketResponse:
    customer_statement = select(Customer).where(
        Customer.email == ticket_data.customer.email
    )
    customer = db.scalar(customer_statement)

    if customer is None:
        customer = Customer(
            full_name=ticket_data.customer.full_name,
            email=ticket_data.customer.email,
            phone=ticket_data.customer.phone,
        )
        db.add(customer)
        db.flush()

    ticket = Ticket(
        customer=customer,
        subject=ticket_data.subject,
        description=ticket_data.description,
        priority=ticket_data.priority or TicketPriority.NORMAL,
    )

    db.add(ticket)
    db.commit()

    statement = (
        select(Ticket)
        .options(joinedload(Ticket.customer))
        .where(Ticket.id == ticket.id)
    )
    created_ticket = db.scalar(statement)

    return TicketResponse.model_validate(created_ticket)


@router.get("/{ticket_id}", response_model=TicketResponse)
def get_ticket(
    ticket_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_agent: Annotated[Agent, Depends(get_current_agent)],
) -> TicketResponse:
    statement = (
        select(Ticket)
        .options(joinedload(Ticket.customer))
        .where(Ticket.id == ticket_id)
    )

    ticket = db.scalar(statement)

    if ticket is None:
        raise HTTPException(
            status_code=404,
            detail="Ticket not found",
        )

    return TicketResponse.model_validate(ticket)


@router.patch(
    "/{ticket_id}/status",
    response_model=TicketResponse,
)
def update_ticket_status(
    ticket_id: int,
    status_data: TicketStatusUpdate,
    db: Annotated[Session, Depends(get_db)],
    current_agent: Annotated[Agent, Depends(get_current_agent)],
) -> TicketResponse:
    statement = (
        select(Ticket)
        .options(joinedload(Ticket.customer))
        .where(Ticket.id == ticket_id)
    )

    ticket = db.scalar(statement)

    if ticket is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found",
        )

    old_status = ticket.status
    new_status = status_data.status

    if old_status != new_status:
        event = TicketEvent(
            ticket_id=ticket.id,
            actor_id=current_agent.id,
            event_type=TicketEventType.STATUS_CHANGED,
            old_value=old_status.value,
            new_value=new_status.value,
            actor_type=TicketEventActorType.AGENT,
        )

        ticket.status = new_status
        db.add(event)
        db.commit()
        db.refresh(ticket)

    return TicketResponse.model_validate(ticket)


@router.get(
    "/{ticket_id}/messages",
    response_model=list[MessageResponse],
)
def get_ticket_messages(
    ticket_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_agent: Annotated[Agent, Depends(get_current_agent)],
) -> list[MessageResponse]:
    ticket = db.get(Ticket, ticket_id)

    if ticket is None:
        raise HTTPException(
            status_code=404,
            detail="Ticket not found",
        )

    statement = (
        select(Message)
        .where(Message.ticket_id == ticket_id)
        .order_by(Message.created_at.asc(), Message.id.asc())
    )

    messages = db.scalars(statement).all()

    return [
        MessageResponse.model_validate(message)
        for message in messages
    ]


@router.post(
    "/{ticket_id}/messages",
    response_model=MessageResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_ticket_message(
    ticket_id: int,
    message_data: MessageCreate,
    db: Annotated[Session, Depends(get_db)],
    current_agent: Annotated[Agent, Depends(get_current_agent)],
) -> MessageResponse:
    ticket = db.get(Ticket, ticket_id)

    if ticket is None:
        raise HTTPException(
            status_code=404,
            detail="Ticket not found",
        )

    message = Message(
        ticket_id=ticket_id,
        author_type=MessageAuthorType.AGENT,
        visibility=message_data.visibility,
        body=message_data.body,
    )

    db.add(message)
    db.commit()
    db.refresh(message)

    return MessageResponse.model_validate(message)

@router.patch(
    "/{ticket_id}/priority",
    response_model=TicketResponse,
)
def update_ticket_priority(
    ticket_id: int,
    priority_data: TicketPriorityUpdate,
    db: Annotated[Session, Depends(get_db)],
    current_agent: Annotated[Agent, Depends(get_current_agent)],
) -> TicketResponse:
    statement = (
        select(Ticket)
        .options(joinedload(Ticket.customer))
        .where(Ticket.id == ticket_id)
    )
    ticket = db.scalar(statement)

    if ticket is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found",
        )

    old_priority = ticket.priority
    new_priority = priority_data.priority

    if old_priority != new_priority:
        event = TicketEvent(
            ticket_id=ticket.id,
            actor_id=current_agent.id,
            event_type=TicketEventType.PRIORITY_CHANGED,
            old_value=old_priority.value,
            new_value=new_priority.value,
            actor_type=TicketEventActorType.AGENT,
        )

        ticket.priority = new_priority
        db.add(event)
        db.commit()
        db.refresh(ticket)

    return TicketResponse.model_validate(ticket)

@router.patch(
    "/{ticket_id}/assignment",
    response_model=TicketResponse,
)
def update_ticket_assignment(
    ticket_id: int,
    assignment_data: TicketAssignmentUpdate,
    db: Annotated[Session, Depends(get_db)],
    current_agent: Annotated[Agent, Depends(get_current_agent)],
) -> TicketResponse:
    statement = (
        select(Ticket)
        .options(joinedload(Ticket.customer))
        .where(Ticket.id == ticket_id)
    )
    ticket = db.scalar(statement)

    if ticket is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found",
        )

    new_agent_id = assignment_data.assigned_agent_id
    old_agent_id = ticket.assigned_agent_id

    if new_agent_id is not None:
        assigned_agent = db.get(Agent, new_agent_id)

        if assigned_agent is None or not assigned_agent.is_active:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Agent not found",
            )

    if old_agent_id != new_agent_id:
        event = TicketEvent(
            ticket_id=ticket.id,
            actor_id=current_agent.id,
            event_type=TicketEventType.ASSIGNED,
            old_value=str(old_agent_id) if old_agent_id is not None else None,
            new_value=str(new_agent_id) if new_agent_id is not None else None,
            actor_type=TicketEventActorType.AGENT,
        )

        ticket.assigned_agent_id = new_agent_id
        db.add(event)
        db.commit()
        db.refresh(ticket)

    return TicketResponse.model_validate(ticket)