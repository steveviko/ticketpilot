from google import genai

from backend.app.config import Settings


def create_gemini_client(settings: Settings) -> genai.Client:
    return genai.Client(
        api_key=settings.gemini_api_key,
    )