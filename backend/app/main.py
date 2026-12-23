from fastapi import FastAPI
from pydantic import BaseModel, Field

from backend.app.config import Settings
from backend.app.services.gemini_client import create_gemini_client
from backend.app.services.gemini_service import GeminiService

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
    settings = Settings()
    client = create_gemini_client(settings)

    gemini_service = GeminiService(
        client=client,
        model=settings.gemini_model,
    )

    answer = gemini_service.generate_response(request.message)

    return ChatResponse(response=answer)