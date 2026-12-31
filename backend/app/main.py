import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from google.genai.errors import APIError
from pydantic import BaseModel, Field

from backend.app.config import DatabaseSettings, Settings
from backend.app.database import (
    create_database_engine,
    create_session_factory,
)
from backend.app.dependencies import get_current_agent
from backend.app.models.agent import Agent
from backend.app.routes.assistant import router as assistant_router
from backend.app.routes.auth import router as auth_router
from backend.app.routes.customers import router as customers_router
from backend.app.routes.tickets import router as tickets_router
from backend.app.routes.triage import router as triage_router
from backend.app.services.gemini_client import create_gemini_client
from backend.app.services.gemini_service import GeminiService

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncGenerator[None, None]:
    database_settings = DatabaseSettings()

    engine = create_database_engine(
        database_settings.database_url,
    )

    try:
        application.state.engine = engine
        application.state.session_factory = create_session_factory(engine)

        yield
    finally:
        engine.dispose()


app = FastAPI(
    title="TicketPilot API",
    description="AI-powered customer support ticket triage.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "https://ticketpilot.pages.dev",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Register application routers
app.include_router(auth_router)
app.include_router(tickets_router)
app.include_router(customers_router)
app.include_router(triage_router)
app.include_router(assistant_router)

class ChatRequest(BaseModel):
    message: str = Field(min_length=1)


class ChatResponse(BaseModel):
    response: str


@app.post("/api/v1/chat", response_model=ChatResponse)
def chat(
    request: ChatRequest,
    current_agent: Annotated[Agent, Depends(get_current_agent)],
) -> ChatResponse:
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
