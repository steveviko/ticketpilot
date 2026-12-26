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