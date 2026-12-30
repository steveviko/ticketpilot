from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        cleaned_email = value.strip().lower()

        if "@" not in cleaned_email:
            raise ValueError("A valid email address is required.")

        if cleaned_email.startswith("@") or cleaned_email.endswith("@"):
            raise ValueError("A valid email address is required.")

        return cleaned_email


class TokenResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    access_token: str
    token_type: str = "bearer"


class CustomerRegistrationRequest(BaseModel):
    full_name: str = Field(min_length=1, max_length=150)
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=8, max_length=128)
    phone: str | None = Field(default=None, max_length=30)

    @field_validator("full_name")
    @classmethod
    def normalize_full_name(cls, value: str) -> str:
        cleaned_name = value.strip()

        if not cleaned_name:
            raise ValueError("Full name is required.")

        return cleaned_name

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        cleaned_email = value.strip().lower()

        if "@" not in cleaned_email:
            raise ValueError("A valid email address is required.")

        if cleaned_email.startswith("@") or cleaned_email.endswith("@"):
            raise ValueError("A valid email address is required.")

        return cleaned_email

    @field_validator("phone")
    @classmethod
    def normalize_phone(cls, value: str | None) -> str | None:
        if value is None:
            return None

        cleaned_phone = value.strip()

        return cleaned_phone or None


class CustomerRegistrationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: str
    phone: str | None
    created_at: datetime
