
import pytest
from pydantic import ValidationError

from backend.app.schemas.assistant import (
    AssistantConversationRequest,
    AssistantConversationResponse,
)


def test_assistant_request_accepts_a_new_conversation():
    request = AssistantConversationRequest(
        message="  Hello, I need help.  ",
    )

    assert request.message == "Hello, I need help."
    assert request.conversation_id is None
    assert request.public_session_token is None


def test_assistant_request_accepts_an_existing_conversation():
    request = AssistantConversationRequest(
        message="Where is my ticket?",
        conversation_id=12,
        public_session_token="a" * 43,
    )

    assert request.conversation_id == 12
    assert request.public_session_token == "a" * 43


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"message": ""},
        {"message": "   "},
        {"message": 123},
    ],
)
def test_assistant_request_rejects_invalid_messages(payload):
    with pytest.raises(ValidationError):
        AssistantConversationRequest(**payload)


def test_assistant_request_rejects_messages_over_8000_characters():
    with pytest.raises(ValidationError):
        AssistantConversationRequest(message="a" * 8001)


@pytest.mark.parametrize("conversation_id", [0, -1])
def test_assistant_request_rejects_non_positive_conversation_ids(
    conversation_id,
):
    with pytest.raises(ValidationError):
        AssistantConversationRequest(
            message="Hello",
            conversation_id=conversation_id,
        )


def test_assistant_request_rejects_short_public_session_tokens():
    with pytest.raises(ValidationError):
        AssistantConversationRequest(
            message="Hello",
            public_session_token="too-short",
        )


def test_assistant_response_accepts_a_customer_response():
    response = AssistantConversationResponse(
        conversation_id=15,
        response="Your ticket is being reviewed.",
    )

    assert response.conversation_id == 15
    assert response.response == "Your ticket is being reviewed."
    assert response.public_session_token is None


def test_assistant_response_accepts_a_public_session_token():
    response = AssistantConversationResponse(
        conversation_id=16,
        response="How can I help?",
        public_session_token="b" * 43,
    )

    assert response.public_session_token == "b" * 43


def test_assistant_response_rejects_invalid_conversation_ids():
    with pytest.raises(ValidationError):
        AssistantConversationResponse(
            conversation_id=0,
            response="Hello",
        )


def test_assistant_response_rejects_empty_responses():
    with pytest.raises(ValidationError):
        AssistantConversationResponse(
            conversation_id=1,
            response="   ",
        )
