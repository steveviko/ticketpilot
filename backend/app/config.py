import os
from pathlib import Path

from dotenv import load_dotenv


class Settings:
    def __init__(self) -> None:
        project_root = Path(__file__).resolve().parents[2]

        load_dotenv(project_root / ".env")

        api_key = os.getenv("GEMINI_API_KEY")

        if not api_key:
            raise ValueError("GEMINI_API_KEY is required.")

        self.gemini_api_key = api_key

        self.gemini_model = os.getenv(
            "GEMINI_MODEL",
            "gemini-2.5-flash",
        )