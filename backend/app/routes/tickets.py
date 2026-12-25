
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from backend.app.dependencies import get_current_agent, get_db
from backend.app.models.message import (
    Message,
    MessageAuthorType,
)
from backend.app.models.ticket import Ticket
from backend.app.schemas.message import MessageCreate, MessageResponse
from backend.app.schemas.ticket import TicketListResponse, TicketResponse

router = APIRouter(
    prefix="/api/v1/tickets",
    tags=["Tickets"],
)


@router.get("", response_model=TicketListResponse)
def list_tickets(
    db: Annotated[Session, Depends(get_db)],
    current_agent: Annotated[object, Depends(get_current_agent)],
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


@router.get("/{ticket_id}", response_model=TicketResponse)
def get_ticket(
    ticket_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_agent: Annotated[object, Depends(get_current_agent)],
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


@router.get(
    "/{ticket_id}/messages",
    response_model=list[MessageResponse],
)
def get_ticket_messages(
    ticket_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_agent: Annotated[object, Depends(get_current_agent)],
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
    current_agent: Annotated[object, Depends(get_current_agent)],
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
