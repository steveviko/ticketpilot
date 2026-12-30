
from unittest.mock import MagicMock

from google.genai import types

from backend.app.services.gemini_service import GeminiService


def make_response(content):
    return types.GenerateContentResponse(
        candidates=[
            types.Candidate(content=content)
        ]
    )


def make_final_response(text):
    return make_response(
        types.Content(
            role="model",
            parts=[types.Part(text=text)],
        )
    )


def make_tool_response(name, arguments, call_id):
    return make_response(
        types.Content(
            role="model",
            parts=[
                types.Part(
                    function_call=types.FunctionCall(
                        name=name,
                        args=arguments,
                        id=call_id,
                    )
                )
            ],
        )
    )


def test_triage_ticket_result_returns_structured_classification_and_reply():
    client = MagicMock()

    client.models.generate_content.side_effect = [
        make_tool_response(
            "classify_ticket_category",
            {"text": "My payment was deducted twice."},
            "call-001",
        ),
        make_final_response(
            "I understand you were charged twice. "
            "Our team will review the payment."
        ),
    ]

    service = GeminiService(
        client=client,
        model="test-model",
    )

    result = service.triage_ticket_result(
        "My payment was deducted twice."
    )

    assert result.category == "billing"
    assert result.tools_called == [
        "classify_ticket_category",
    ]
    assert result.drafted_reply == (
        "I understand you were charged twice. "
        "Our team will review the payment."
    )
    assert result.safety_limit_reached is False


def test_triage_ticket_result_tracks_sequential_tool_calls():
    client = MagicMock()

    client.models.generate_content.side_effect = [
        make_tool_response(
            "classify_ticket_category",
            {"text": "Please refund my payment for ORD-1002."},
            "call-001",
        ),
        make_tool_response(
            "check_refund_eligibility",
            {"order_id": "ORD-1002"},
            "call-002",
        ),
        make_final_response(
            "Your order qualifies under our demo refund policy. "
            "No refund has been processed."
        ),
    ]

    service = GeminiService(
        client=client,
        model="test-model",
    )

    result = service.triage_ticket_result(
        "Please refund my payment for ORD-1002."
    )

    assert result.category == "billing"
    assert result.tools_called == [
        "classify_ticket_category",
        "check_refund_eligibility",
    ]
    assert "No refund has been processed" in result.drafted_reply
    assert result.safety_limit_reached is False
    assert client.models.generate_content.call_count == 3


def test_triage_ticket_result_tracks_multiple_tools_in_one_round():
    client = MagicMock()

    client.models.generate_content.side_effect = [
        make_response(
            types.Content(
                role="model",
                parts=[
                    types.Part(
                        function_call=types.FunctionCall(
                            name="classify_ticket_category",
                            args={
                                "text": "My payment was deducted twice."
                            },
                            id="call-001",
                        )
                    ),
                    types.Part(
                        function_call=types.FunctionCall(
                            name="check_refund_eligibility",
                            args={"order_id": "ORD-1002"},
                            id="call-002",
                        )
                    ),
                ],
            )
        ),
        make_final_response(
            "Your ticket concerns billing. "
            "The order qualifies under our demo refund policy."
        ),
    ]

    service = GeminiService(
        client=client,
        model="test-model",
    )

    result = service.triage_ticket_result(
        "My payment was deducted twice for ORD-1002."
    )

    assert result.category == "billing"
    assert result.tools_called == [
        "classify_ticket_category",
        "check_refund_eligibility",
    ]
    assert result.safety_limit_reached is False
    assert client.models.generate_content.call_count == 2


def test_triage_ticket_result_reports_safety_limit():
    client = MagicMock()

    client.models.generate_content.return_value = (
        make_tool_response(
            "classify_ticket_category",
            {"text": "My payment was deducted twice."},
            "call-001",
        )
    )

    service = GeminiService(
        client=client,
        model="test-model",
        max_tool_call_rounds=2,
    )

    result = service.triage_ticket_result(
        "My payment was deducted twice."
    )

    assert result.safety_limit_reached is True
    assert result.category == "billing"
    assert result.tools_called == [
        "classify_ticket_category",
        "classify_ticket_category",
    ]
    assert result.drafted_reply
    assert client.models.generate_content.call_count == 3


def test_triage_ticket_result_does_not_invent_missing_category():
    client = MagicMock()

    client.models.generate_content.return_value = (
        make_final_response(
            "I need more information before I can classify this ticket."
        )
    )

    service = GeminiService(
        client=client,
        model="test-model",
    )

    result = service.triage_ticket_result(
        "I need help with something."
    )

    assert result.category is None
    assert result.tools_called == []
    assert result.safety_limit_reached is False
