import logging

from fastapi import FastAPI, HTTPException
from google.genai.errors import APIError
from pydantic import BaseModel, Field

from backend.app.config import Settings
from backend.app.services.gemini_client import create_gemini_client
from backend.app.services.gemini_service import GeminiService

logger = logging.getLogger(__name__)

app = FastAPI(
    title="TicketPilot API",
    description="AI-powered customer support ticket triage.",
    version="1.0.0",
)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1)


class ChatResponse(BaseModel):
    response: str


@app.post("/api/v1/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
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

    try:
        answer = gemini_service.generate_response(request.message)

    except APIError as error:
        logger.error(
            "Gemini API request failed. Code: %s, Status: %s",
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
        logger.exception("Gemini returned an invalid response.")

        raise HTTPException(
            status_code=502,
            detail="AI service returned an invalid response.",
        ) from None

    return ChatResponse(response=answer)
