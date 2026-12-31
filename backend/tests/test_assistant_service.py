
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from google.genai import types

from backend.app.dependencies import AssistantIdentity
from backend.app.models.assistant_message import AssistantMessageSender
from backend.app.services import assistant_service


def _gemini_response(*parts):
    return SimpleNamespace(
        candidates=[
            SimpleNamespace(
                content=SimpleNamespace(parts=list(parts)),
            ),
        ],
    )


def _text_response(text):
    return _gemini_response(types.Part(text=text))


class FakeGeminiClient:
    def __init__(self, responses):
        self.models = self
        self.responses = list(responses)
        self.calls = []

    def generate_content(self, **kwargs):
        self.calls.append(kwargs)

        if not self.responses:
            raise AssertionError("Unexpected Gemini API call.")

        return self.responses.pop(0)


@pytest.fixture
def conversation_mocks(monkeypatch):
    conversation = SimpleNamespace(id=101)
    saved_messages = []

    def create_conversation(db, owner_type, account_id=None):
        return conversation, (
            "public-session-token" if owner_type == "public" else None
        )

    def get_conversation_messages(
        db,
        conversation_id,
        owner_type,
        account_id=None,
        public_session_token=None,
    ):
        return []

    def add_message(
        db,
        conversation_id,
        sender,
        content,
        owner_type,
        account_id=None,
        public_session_token=None,
    ):
        saved_messages.append(
            {
                "conversation_id": conversation_id,
                "sender": sender,
                "content": content,
                "owner_type": owner_type,
                "account_id": account_id,
                "public_session_token": public_session_token,
            }
        )

    monkeypatch.setattr(
        assistant_service,
        "create_conversation",
        create_conversation,
    )
    monkeypatch.setattr(
        assistant_service,
        "get_conversation_messages",
        get_conversation_messages,
    )
    monkeypatch.setattr(
        assistant_service,
        "add_message",
        add_message,
    )

    return saved_messages


def test_public_assistant_creates_conversation_without_tools(
    monkeypatch,
    conversation_mocks,
):
    client = FakeGeminiClient(
        [_text_response("Hello! How can I help?")]
    )
    registry_builder = Mock(return_value={})

    monkeypatch.setattr(
        assistant_service,
        "build_assistant_tool_registry",
        registry_builder,
    )

    service = assistant_service.AssistantService(
        client=client,
        model="test-model",
    )

    result = service.generate_response(
        db=Mock(),
        identity=AssistantIdentity(
            role="public",
            account_id=None,
        ),
        message="Hello",
    )

    assert result.conversation_id == 101
    assert result.response == "Hello! How can I help?"
    assert result.public_session_token == "public-session-token"

    registry_builder.assert_called_once()
    assert client.calls[0]["config"].tools == []

    assert len(conversation_mocks) == 2
    assert conversation_mocks[0]["sender"] == AssistantMessageSender.USER
    assert conversation_mocks[1]["sender"] == AssistantMessageSender.ASSISTANT


def test_customer_assistant_uses_customer_tool_registry(
    monkeypatch,
    conversation_mocks,
):
    client = FakeGeminiClient(
        [_text_response("You have two open tickets.")]
    )
    registry = {"get_my_tickets": list}
    registry_builder = Mock(return_value=registry)

    monkeypatch.setattr(
        assistant_service,
        "build_assistant_tool_registry",
        registry_builder,
    )

    service = assistant_service.AssistantService(
        client=client,
        model="test-model",
    )

    result = service.generate_response(
        db=Mock(),
        identity=AssistantIdentity(
            role="customer",
            account_id=25,
        ),
        message="Show my tickets.",
    )

    assert result.response == "You have two open tickets."
    assert result.public_session_token is None

    registry_builder.assert_called_once()
    assert registry_builder.call_args.args[0].role == "customer"
    assert registry_builder.call_args.args[0].account_id == 25


def test_agent_assistant_executes_function_call_and_continues(
    monkeypatch,
    conversation_mocks,
):
    function_call = types.FunctionCall(
        name="get_ticket",
        args={"ticket_id": 12},
        id="call-1",
    )

    client = FakeGeminiClient(
        [
            _gemini_response(
                types.Part(function_call=function_call)
            ),
            _text_response("Ticket 12 is open."),
        ]
    )

    registry = {
        "get_ticket": Mock(return_value={"found": True}),
    }

    monkeypatch.setattr(
        assistant_service,
        "build_assistant_tool_registry",
        Mock(return_value=registry),
    )

    function_response = types.FunctionResponse(
        name="get_ticket",
        id="call-1",
        response={"output": {"found": True}},
    )

    executor = Mock(return_value=function_response)

    monkeypatch.setattr(
        assistant_service,
        "execute_assistant_function_call",
        executor,
    )

    service = assistant_service.AssistantService(
        client=client,
        model="test-model",
    )

    result = service.generate_response(
        db=Mock(),
        identity=AssistantIdentity(
            role="agent",
            account_id=7,
        ),
        message="Investigate ticket 12.",
    )

    assert result.response == "Ticket 12 is open."
    assert result.conversation_id == 101
    assert result.public_session_token is None

    executor.assert_called_once()
    assert executor.call_args.args[0].name == "get_ticket"
    assert executor.call_args.args[1] is registry

    assert len(client.calls) == 2
    assert len(conversation_mocks) == 2


def test_existing_conversation_history_is_included(
    monkeypatch,
):
    client = FakeGeminiClient(
        [_text_response("Welcome back.")]
    )

    history = [
        SimpleNamespace(
            sender=AssistantMessageSender.USER,
            content="Hello",
        ),
        SimpleNamespace(
            sender=AssistantMessageSender.ASSISTANT,
            content="Hi there!",
        ),
    ]

    monkeypatch.setattr(
        assistant_service,
        "get_conversation_messages",
        Mock(return_value=history),
    )
    monkeypatch.setattr(
        assistant_service,
        "add_message",
        Mock(),
    )
    monkeypatch.setattr(
        assistant_service,
        "build_assistant_tool_registry",
        Mock(return_value={}),
    )

    service = assistant_service.AssistantService(
        client=client,
        model="test-model",
    )

    result = service.generate_response(
        db=Mock(),
        identity=AssistantIdentity(
            role="customer",
            account_id=25,
        ),
        message="Can you help again?",
        conversation_id=101,
    )

    assert result.response == "Welcome back."

    contents = client.calls[0]["contents"]

    assert len(contents) == 3
    assert contents[0].role == "user"
    assert contents[0].parts[0].text == "Hello"
    assert contents[1].role == "model"
    assert contents[1].parts[0].text == "Hi there!"
    assert contents[2].role == "user"
    assert contents[2].parts[0].text == "Can you help again?"


def test_tool_call_limit_stops_additional_execution(
    monkeypatch,
    conversation_mocks,
):
    function_call = types.FunctionCall(
        name="get_ticket",
        args={"ticket_id": 12},
        id="call-1",
    )

    client = FakeGeminiClient(
        [
            _gemini_response(
                types.Part(function_call=function_call)
            ),
            _gemini_response(
                types.Part(function_call=function_call)
            ),
        ]
    )

    registry = {
        "get_ticket": Mock(return_value={"found": True}),
    }

    monkeypatch.setattr(
        assistant_service,
        "build_assistant_tool_registry",
        Mock(return_value=registry),
    )

    executor = Mock(
        return_value=types.FunctionResponse(
            name="get_ticket",
            id="call-1",
            response={"output": {"found": True}},
        )
    )

    monkeypatch.setattr(
        assistant_service,
        "execute_assistant_function_call",
        executor,
    )

    service = assistant_service.AssistantService(
        client=client,
        model="test-model",
        max_tool_call_rounds=1,
    )

    result = service.generate_response(
        db=Mock(),
        identity=AssistantIdentity(
            role="agent",
            account_id=7,
        ),
        message="Investigate ticket 12.",
    )

    assert "tool-call limit" in result.response.lower()
    assert executor.call_count == 1
    assert len(client.calls) == 2
