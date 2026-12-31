
from collections.abc import Callable
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.dependencies import AssistantIdentity
from backend.app.models.message import Message, MessageVisibility
from backend.app.models.ticket import Ticket
from backend.app.tools.orders import (
    check_refund_eligibility,
    lookup_order_status,
)
from backend.app.tools.triage import classify_ticket_category

AssistantTool = Callable[..., dict | list]


def _validate_identity(identity: AssistantIdentity) -> None:
    """Reject identities that cannot safely receive a tool registry."""

    if identity.role == "public":
        if identity.account_id is not None:
            raise ValueError("Public identity cannot have an account ID.")
        return

    if identity.role in {"customer", "agent"}:
        if (
            not isinstance(identity.account_id, int)
            or isinstance(identity.account_id, bool)
            or identity.account_id <= 0
        ):
            raise ValueError("Authenticated identity requires a valid account ID.")
        return

    raise ValueError("Unsupported assistant identity role.")


def _format_datetime(value: datetime | None) -> str | None:
    if value is None:
        return None
    return value.isoformat()


def _serialize_ticket(ticket: Ticket) -> dict:
    """Return ticket fields safe for the relevant role-specific tool."""

    return {
        "id": ticket.id,
        "customer_id": ticket.customer_id,
        "subject": ticket.subject,
        "description": ticket.description,
        "status": ticket.status.value,
        "priority": ticket.priority.value,
        "created_at": _format_datetime(ticket.created_at),
        "updated_at": _format_datetime(ticket.updated_at),
    }


def _serialize_agent_ticket(ticket: Ticket) -> dict:
    """Include customer contact details for authenticated agents."""

    result = _serialize_ticket(ticket)
    result["customer"] = {
        "id": ticket.customer.id,
        "full_name": ticket.customer.full_name,
        "email": ticket.customer.email,
    }
    result["assigned_agent_id"] = ticket.assigned_agent_id
    return result


def _serialize_message(message: Message) -> dict:
    return {
        "id": message.id,
        "ticket_id": message.ticket_id,
        "author_type": message.author_type.value,
        "visibility": message.visibility.value,
        "body": message.body,
        "created_at": _format_datetime(message.created_at),
    }


def _valid_ticket_id(ticket_id: int) -> bool:
    return (
        isinstance(ticket_id, int)
        and not isinstance(ticket_id, bool)
        and ticket_id > 0
    )


def _build_customer_tools(
    db: Session,
    customer_id: int,
) -> dict[str, AssistantTool]:
    """Build tools whose database queries are scoped to one customer."""

    def get_my_tickets() -> list[dict]:
        statement = (
            select(Ticket)
            .where(Ticket.customer_id == customer_id)
            .order_by(Ticket.created_at.desc(), Ticket.id.desc())
        )

        tickets = db.scalars(statement).all()
        return [_serialize_ticket(ticket) for ticket in tickets]

    def get_my_ticket(ticket_id: int) -> dict:
        if not _valid_ticket_id(ticket_id):
            return {"found": False}

        statement = select(Ticket).where(
            Ticket.id == ticket_id,
            Ticket.customer_id == customer_id,
        )

        ticket = db.scalar(statement)

        if ticket is None:
            return {"found": False}

        return {
            "found": True,
            "ticket": _serialize_ticket(ticket),
        }

    def get_my_ticket_messages(ticket_id: int) -> dict:
        if not _valid_ticket_id(ticket_id):
            return {"found": False, "messages": []}

        # Ownership is checked in the same query that retrieves messages.
        # Internal notes are excluded at the database query level.
        statement = (
            select(Message)
            .join(Ticket, Message.ticket_id == Ticket.id)
            .where(
                Ticket.id == ticket_id,
                Ticket.customer_id == customer_id,
                Message.visibility == MessageVisibility.PUBLIC,
            )
            .order_by(Message.created_at.asc(), Message.id.asc())
        )

        messages = db.scalars(statement).all()

        ticket_exists = db.scalar(
            select(Ticket.id).where(
                Ticket.id == ticket_id,
                Ticket.customer_id == customer_id,
            )
        )

        if ticket_exists is None:
            return {"found": False, "messages": []}

        return {
            "found": True,
            "messages": [
                _serialize_message(message)
                for message in messages
            ],
        }

    return {
        "get_my_tickets": get_my_tickets,
        "get_my_ticket": get_my_ticket,
        "get_my_ticket_messages": get_my_ticket_messages,
    }


def _build_agent_tools(
    db: Session,
) -> dict[str, AssistantTool]:
    """Build tools available only to authenticated agents."""

    def list_tickets() -> list[dict]:
        statement = (
            select(Ticket)
            .order_by(Ticket.created_at.desc(), Ticket.id.desc())
        )

        tickets = db.scalars(statement).all()
        return [
            _serialize_agent_ticket(ticket)
            for ticket in tickets
        ]

    def get_ticket(ticket_id: int) -> dict:
        if not _valid_ticket_id(ticket_id):
            return {"found": False}

        statement = select(Ticket).where(Ticket.id == ticket_id)
        ticket = db.scalar(statement)

        if ticket is None:
            return {"found": False}

        return {
            "found": True,
            "ticket": _serialize_agent_ticket(ticket),
        }

    def get_ticket_messages(ticket_id: int) -> dict:
        if not _valid_ticket_id(ticket_id):
            return {"found": False, "messages": []}

        ticket = db.get(Ticket, ticket_id)

        if ticket is None:
            return {"found": False, "messages": []}

        statement = (
            select(Message)
            .where(Message.ticket_id == ticket_id)
            .order_by(Message.created_at.asc(), Message.id.asc())
        )

        messages = db.scalars(statement).all()

        return {
            "found": True,
            "messages": [
                _serialize_message(message)
                for message in messages
            ],
        }

    return {
        "list_tickets": list_tickets,
        "get_ticket": get_ticket,
        "get_ticket_messages": get_ticket_messages,
        "lookup_order_status": lookup_order_status,
        "check_refund_eligibility": check_refund_eligibility,
        "classify_ticket_category": classify_ticket_category,
    }


def build_assistant_tool_registry(
    identity: AssistantIdentity,
    db: Session,
) -> dict[str, AssistantTool]:
    """Return only the tools permitted for the verified assistant identity."""

    _validate_identity(identity)

    if identity.role == "public":
        return {}

    if identity.role == "customer":
        return _build_customer_tools(
            db=db,
            customer_id=identity.account_id,
        )

    if identity.role == "agent":
        return _build_agent_tools(db=db)

    # Defensive fallback if additional roles are introduced later.
    raise ValueError("Unsupported assistant identity role.")
