
import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from google.genai.errors import APIError

from backend.app.config import Settings
from backend.app.dependencies import get_current_agent
from backend.app.models.agent import Agent
from backend.app.schemas.triage import TriageRequest, TriageResponse
from backend.app.services.gemini_client import create_gemini_client
from backend.app.services.gemini_service import GeminiService

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/v1/triage",
    tags=["AI Triage"],
)


def build_ticket_message(request: TriageRequest) -> str:
    """Build the context supplied to the triage agent."""

    message_parts = [
        f"Ticket subject: {request.subject}",
        f"Ticket body: {request.body}",
    ]

    if request.customer_email:
        message_parts.append(
            f"Customer email: {request.customer_email}"
        )

    if request.order_id:
        message_parts.append(
            f"Order ID: {request.order_id}"
        )

    return "\n".join(message_parts)


@router.post("", response_model=TriageResponse)
def triage_ticket(
    request: TriageRequest,
    current_agent: Annotated[Agent, Depends(get_current_agent)],
) -> TriageResponse:
    try:
        settings = Settings()
    except ValueError:
        logger.exception("TicketPilot configuration error.")

        raise HTTPException(
            status_code=503,
            detail="AI service is not configured.",
        ) from None

    client = create_gemini_client(settings)

    gemini_service = GeminiService(
        client=client,
        model=settings.gemini_model,
    )

    message = build_ticket_message(request)

    try:
        result = gemini_service.triage_ticket_result(message)

    except APIError as error:
        logger.error(
            "Gemini triage request failed. Code: %s, Status: %s",
            error.code,
            error.status,
        )

        if error.code == 429:
            raise HTTPException(
                status_code=503,
                detail="AI service is temporarily unavailable.",
            ) from None

        raise HTTPException(
            status_code=502,
            detail="AI service request failed.",
        ) from None

    except ValueError:
        logger.exception("Gemini returned an invalid triage response.")

        raise HTTPException(
            status_code=502,
            detail="AI service returned an invalid response.",
        ) from None

    return TriageResponse(
        category=result.category,
        tools_called=result.tools_called,
        drafted_reply=result.drafted_reply,
        safety_limit_reached=result.safety_limit_reached,
    )
