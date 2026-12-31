
import logging
from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    Header,
    HTTPException,
    Path,
    status,
)
from google.genai.errors import APIError
from sqlalchemy.orm import Session

from backend.app.config import Settings
from backend.app.dependencies import (
    AssistantIdentity,
    get_assistant_identity,
    get_db,
)
from backend.app.models.assistant_conversation import (
    AssistantConversationOwnerType,
)
from backend.app.schemas.assistant import (
    AssistantConversationHistoryResponse,
    AssistantConversationRequest,
    AssistantConversationResponse,
)
from backend.app.services.assistant_conversation_service import (
    AssistantConversationAccessError,
    get_conversation_messages,
)
from backend.app.services.assistant_service import AssistantService
from backend.app.services.gemini_client import create_gemini_client

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/v1/assistant",
    tags=["AI Assistant"],
)


@router.post(
    "/conversations",
    response_model=AssistantConversationResponse,
    status_code=status.HTTP_200_OK,
)
def create_or_continue_assistant_conversation(
    request: AssistantConversationRequest,
    identity: Annotated[
        AssistantIdentity,
        Depends(get_assistant_identity),
    ],
    db: Annotated[Session, Depends(get_db)],
) -> AssistantConversationResponse:
    """Create or continue a role-aware assistant conversation."""

    if (
        identity.role != "public"
        and request.public_session_token is not None
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Authenticated conversations cannot use public session tokens.",
        )

    try:
        settings = Settings()
    except ValueError:
        logger.exception("Assistant configuration error.")

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI service is not configured.",
        ) from None

    client = create_gemini_client(settings)

    assistant_service = AssistantService(
        client=client,
        model=settings.gemini_model,
    )

    try:
        result = assistant_service.generate_response(
            db=db,
            identity=identity,
            message=request.message,
            conversation_id=request.conversation_id,
            public_session_token=request.public_session_token,
        )

    except AssistantConversationAccessError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Assistant conversation not found.",
        ) from None

    except APIError as error:
        logger.error(
            "Assistant Gemini request failed. Code: %s, Status: %s",
            error.code,
            error.status,
        )

        if error.code == 429:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="AI service is temporarily unavailable.",
            ) from None

        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="AI service request failed.",
        ) from None

    except ValueError:
        logger.exception("Assistant returned an invalid response.")

        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="AI service returned an invalid response.",
        ) from None

    return AssistantConversationResponse(
        conversation_id=result.conversation_id,
        response=result.response,
        public_session_token=(
            result.public_session_token
            if identity.role == "public"
            else None
        ),
    )


@router.get(
    "/conversations/{conversation_id}",
    response_model=AssistantConversationHistoryResponse,
    status_code=status.HTTP_200_OK,
)
def retrieve_assistant_conversation_history(
    conversation_id: Annotated[int, Path(gt=0)],
    identity: Annotated[
        AssistantIdentity,
        Depends(get_assistant_identity),
    ],
    db: Annotated[Session, Depends(get_db)],
    public_session_token: Annotated[
        str | None,
        Header(alias="X-Assistant-Session-Token"),
    ] = None,
) -> AssistantConversationHistoryResponse:
    """Retrieve conversation history after verifying ownership."""

    if (
        identity.role != "public"
        and public_session_token is not None
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Authenticated conversations cannot use public session tokens.",
        )

    owner_type = AssistantConversationOwnerType(identity.role)

    try:
        messages = get_conversation_messages(
            db=db,
            conversation_id=conversation_id,
            owner_type=owner_type,
            account_id=identity.account_id,
            public_session_token=public_session_token,
        )

    except AssistantConversationAccessError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Assistant conversation not found.",
        ) from None

    return AssistantConversationHistoryResponse(
        conversation_id=conversation_id,
        messages=messages,
    )
