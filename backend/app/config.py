import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import URL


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


class DatabaseSettings:
    def __init__(self) -> None:
        project_root = Path(__file__).resolve().parents[2]

        load_dotenv(project_root / ".env")

        required_variables = [
            "DB_USER",
            "DB_PASSWORD",
            "DB_HOST",
            "DB_PORT",
            "DB_NAME",
        ]

        missing_variables = [
            variable
            for variable in required_variables
            if not os.getenv(variable)
        ]

        if missing_variables:
            raise ValueError(
                f"Missing database configuration: {', '.join(missing_variables)}"
            )

        try:
            database_port = int(os.environ["DB_PORT"])
        except ValueError:
            raise ValueError("DB_PORT must be a valid integer.") from None

        if not 1 <= database_port <= 65535:
            raise ValueError("DB_PORT must be between 1 and 65535.")

        self.database_url = URL.create(
            drivername="postgresql+psycopg",
            username=os.environ["DB_USER"],
            password=os.environ["DB_PASSWORD"],
            host=os.environ["DB_HOST"],
            port=database_port,
            database=os.environ["DB_NAME"],
        )

class AuthSettings:
    def __init__(self) -> None:
        project_root = Path(__file__).resolve().parents[2]

        load_dotenv(project_root / ".env")

        secret_key = os.getenv("JWT_SECRET_KEY")

        if not secret_key:
            raise ValueError("JWT_SECRET_KEY is required.")

        if len(secret_key) < 32:
            raise ValueError(
                "JWT_SECRET_KEY must contain at least 32 characters."
            )

        self.jwt_secret_key = secret_key

        self.jwt_algorithm = os.getenv(
            "JWT_ALGORITHM",
            "HS256",
        )

        expiration = os.getenv(
            "JWT_ACCESS_TOKEN_EXPIRE_MINUTES",
            "30",
        )

        try:
            expiration_minutes = int(expiration)
        except ValueError:
            raise ValueError(
                "JWT_ACCESS_TOKEN_EXPIRE_MINUTES must be a positive integer."
            ) from None

        if expiration_minutes <= 0:
            raise ValueError(
                "JWT_ACCESS_TOKEN_EXPIRE_MINUTES must be a positive integer."
            )

        self.jwt_access_token_expire_minutes = expiration_minutes