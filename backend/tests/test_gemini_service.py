
from unittest.mock import MagicMock

from google.genai import types

from backend.app.services.gemini_service import GeminiService


def test_generate_response_without_function_call():
    client = MagicMock()

    client.models.generate_content.return_value = (
        types.GenerateContentResponse(
            candidates=[
                types.Candidate(
                    content=types.Content(
                        role="model",
                        parts=[
                            types.Part(
                                text="Hello! How can I help you today?"
                            )
                        ],
                    )
                )
            ]
        )
    )

    service = GeminiService(
        client=client,
        model="test-model",
    )

    response = service.generate_response(
        "Hello!"
    )

    assert response == "Hello! How can I help you today?"
    assert client.models.generate_content.call_count == 1


def test_generate_response_with_order_lookup():
    client = MagicMock()

    function_call = types.FunctionCall(
        name="lookup_order_status",
        args={"order_id": "ORD-1001"},
        id="call-001",
    )

    model_content = types.Content(
        role="model",
        parts=[
            types.Part(
                function_call=function_call
            )
        ],
    )

    function_response = types.FunctionResponse(
        name="lookup_order_status",
        id="call-001",
        response={
            "output": {
                "found": True,
                "order_id": "ORD-1001",
                "status": "shipped",
            }
        },
    )

    client.models.generate_content.side_effect = [
        types.GenerateContentResponse(
            candidates=[
                types.Candidate(content=model_content)
            ]
        ),
        types.GenerateContentResponse(
            candidates=[
                types.Candidate(
                    content=types.Content(
                        role="model",
                        parts=[
                            types.Part(
                                text=(
                                    "Your order ORD-1001 has been shipped."
                                )
                            )
                        ],
                    )
                )
            ]
        ),
    ]

    service = GeminiService(
        client=client,
        model="test-model",
    )

    response = service.generate_response(
        "Where is my order ORD-1001?"
    )

    assert response == "Your order ORD-1001 has been shipped."
    assert client.models.generate_content.call_count == 2
    second_call = client.models.generate_content.call_args_list[1]

    sent_contents = second_call.kwargs["contents"]

    assert sent_contents[0].role == "user"
    assert sent_contents[0].parts[0].text == (
        "Where is my order ORD-1001?"
    )
    assert sent_contents[1] == model_content
    assert sent_contents[2].parts[0].function_response == function_response

def test_generate_response_rejects_empty_candidates():
    client = MagicMock()

    client.models.generate_content.return_value = (
        types.GenerateContentResponse(
            candidates=[]
        )
    )

    service = GeminiService(
        client=client,
        model="test-model",
    )

    try:
        service.generate_response("Hello!")
        assert False, "Expected ValueError for empty candidates."
    except ValueError as error:
        assert str(error) == "Gemini returned no response candidates."

def test_generate_response_rejects_missing_candidate_content():
    client = MagicMock()

    client.models.generate_content.return_value = (
        types.GenerateContentResponse(
            candidates=[
                types.Candidate(
                    content=None
                )
            ]
        )
    )

    service = GeminiService(
        client=client,
        model="test-model",
    )

    try:
        service.generate_response("Hello!")
        assert False, "Expected ValueError for missing candidate content."
    except ValueError as error:
        assert str(error) == "Gemini returned no response content."

def test_generate_response_rejects_empty_content_parts():
    client = MagicMock()

    client.models.generate_content.return_value = (
        types.GenerateContentResponse(
            candidates=[
                types.Candidate(
                    content=types.Content(
                        role="model",
                        parts=[],
                    )
                )
            ]
        )
    )

    service = GeminiService(
        client=client,
        model="test-model",
    )

    try:
        service.generate_response("Hello!")
        assert False, "Expected ValueError for empty response parts."
    except ValueError as error:
        assert str(error) == "Gemini returned no response parts."

def test_generate_response_rejects_missing_text():
    client = MagicMock()

    client.models.generate_content.return_value = (
        types.GenerateContentResponse(
            candidates=[
                types.Candidate(
                    content=types.Content(
                        role="model",
                        parts=[
                            types.Part()
                        ],
                    )
                )
            ]
        )
    )

    service = GeminiService(
        client=client,
        model="test-model",
    )

    try:
        service.generate_response("Hello!")
        assert False, "Expected ValueError for missing response text."
    except ValueError as error:
        assert str(error) == "Gemini returned no response text."

def test_generate_response_rejects_empty_final_candidates():
    client = MagicMock()

    function_call = types.FunctionCall(
        name="lookup_order_status",
        args={"order_id": "ORD-1001"},
        id="call-001",
    )

    client.models.generate_content.side_effect = [
        types.GenerateContentResponse(
            candidates=[
                types.Candidate(
                    content=types.Content(
                        role="model",
                        parts=[
                            types.Part(function_call=function_call)
                        ],
                    )
                )
            ]
        ),
        types.GenerateContentResponse(
            candidates=[]
        ),
    ]

    service = GeminiService(
        client=client,
        model="test-model",
    )

    try:
        service.generate_response("Where is my order ORD-1001?")
        assert False, "Expected ValueError for empty final candidates."
    except ValueError as error:
        assert str(error) == "Gemini returned no response candidates."

def test_generate_response_rejects_missing_final_content():
    client = MagicMock()

    function_call = types.FunctionCall(
        name="lookup_order_status",
        args={"order_id": "ORD-1001"},
        id="call-001",
    )

    client.models.generate_content.side_effect = [
        types.GenerateContentResponse(
            candidates=[
                types.Candidate(
                    content=types.Content(
                        role="model",
                        parts=[
                            types.Part(function_call=function_call)
                        ],
                    )
                )
            ]
        ),
        types.GenerateContentResponse(
            candidates=[
                types.Candidate(content=None)
            ]
        ),
    ]

    service = GeminiService(
        client=client,
        model="test-model",
    )

    try:
        service.generate_response("Where is my order ORD-1001?")
        assert False, "Expected ValueError for missing final content."
    except ValueError as error:
        assert str(error) == "Gemini returned no response content."

def test_generate_response_rejects_empty_final_content_parts():
    client = MagicMock()

    function_call = types.FunctionCall(
        name="lookup_order_status",
        args={"order_id": "ORD-1001"},
        id="call-001",
    )

    client.models.generate_content.side_effect = [
        types.GenerateContentResponse(
            candidates=[
                types.Candidate(
                    content=types.Content(
                        role="model",
                        parts=[
                            types.Part(function_call=function_call)
                        ],
                    )
                )
            ]
        ),
        types.GenerateContentResponse(
            candidates=[
                types.Candidate(
                    content=types.Content(
                        role="model",
                        parts=[],
                    )
                )
            ]
        ),
    ]

    service = GeminiService(
        client=client,
        model="test-model",
    )

    try:
        service.generate_response("Where is my order ORD-1001?")
        assert False, "Expected ValueError for empty final content parts."
    except ValueError as error:
        assert str(error) == "Gemini returned no response parts."

def test_generate_response_rejects_missing_final_text():
    client = MagicMock()

    function_call = types.FunctionCall(
        name="lookup_order_status",
        args={"order_id": "ORD-1001"},
        id="call-001",
    )

    client.models.generate_content.side_effect = [
        types.GenerateContentResponse(
            candidates=[
                types.Candidate(
                    content=types.Content(
                        role="model",
                        parts=[
                            types.Part(function_call=function_call)
                        ],
                    )
                )
            ]
        ),
        types.GenerateContentResponse(
            candidates=[
                types.Candidate(
                    content=types.Content(
                        role="model",
                        parts=[
                            types.Part()
                        ],
                    )
                )
            ]
        ),
    ]

    service = GeminiService(
        client=client,
        model="test-model",
    )

    try:
        service.generate_response("Where is my order ORD-1001?")
        assert False, "Expected ValueError for missing final response text."
    except ValueError as error:
        assert str(error) == "Gemini returned no response text."


def test_generate_response_with_sequential_tool_calls():
    client = MagicMock()

    classify_call = types.FunctionCall(
        name="classify_ticket_category",
        args={"text": "Please refund my payment for ORD-1002"},
        id="call-001",
    )

    refund_call = types.FunctionCall(
        name="check_refund_eligibility",
        args={"order_id": "ORD-1002"},
        id="call-002",
    )

    first_model_content = types.Content(
        role="model",
        parts=[types.Part(function_call=classify_call)],
    )

    second_model_content = types.Content(
        role="model",
        parts=[types.Part(function_call=refund_call)],
    )

    client.models.generate_content.side_effect = [
        types.GenerateContentResponse(
            candidates=[
                types.Candidate(content=first_model_content)
            ]
        ),
        types.GenerateContentResponse(
            candidates=[
                types.Candidate(content=second_model_content)
            ]
        ),
        types.GenerateContentResponse(
            candidates=[
                types.Candidate(
                    content=types.Content(
                        role="model",
                        parts=[
                            types.Part(
                                text=(
                                    "Your ticket concerns billing. "
                                    "Order ORD-1002 is eligible for a refund "
                                    "under our demo policy."
                                )
                            )
                        ],
                    )
                )
            ]
        ),
    ]

    service = GeminiService(
        client=client,
        model="test-model",
    )

    response = service.generate_response(
        "Please refund my payment for ORD-1002."
    )

    assert "eligible for a refund" in response
    assert client.models.generate_content.call_count == 3

    second_call_contents = (
        client.models.generate_content.call_args_list[1]
        .kwargs["contents"]
    )

    assert second_call_contents[1] == first_model_content
    assert (
        second_call_contents[2].parts[0].function_response.name
        == "classify_ticket_category"
    )

    third_call_contents = (
        client.models.generate_content.call_args_list[2]
        .kwargs["contents"]
    )

    assert third_call_contents[3] == second_model_content
    assert (
        third_call_contents[4].parts[0].function_response.name
        == "check_refund_eligibility"
    )


def test_generate_response_with_multiple_tool_calls_in_one_round():
    client = MagicMock()

    classify_call = types.FunctionCall(
        name="classify_ticket_category",
        args={"text": "My payment was deducted twice"},
        id="call-001",
    )

    refund_call = types.FunctionCall(
        name="check_refund_eligibility",
        args={"order_id": "ORD-1002"},
        id="call-002",
    )

    model_content = types.Content(
        role="model",
        parts=[
            types.Part(function_call=classify_call),
            types.Part(function_call=refund_call),
        ],
    )

    client.models.generate_content.side_effect = [
        types.GenerateContentResponse(
            candidates=[
                types.Candidate(content=model_content)
            ]
        ),
        types.GenerateContentResponse(
            candidates=[
                types.Candidate(
                    content=types.Content(
                        role="model",
                        parts=[
                            types.Part(
                                text=(
                                    "This is a billing issue. "
                                    "The order qualifies for a refund."
                                )
                            )
                        ],
                    )
                )
            ]
        ),
    ]

    service = GeminiService(
        client=client,
        model="test-model",
    )

    response = service.generate_response(
        "My payment was deducted twice for ORD-1002."
    )

    assert "billing issue" in response
    assert client.models.generate_content.call_count == 2

    second_call_contents = (
        client.models.generate_content.call_args_list[1]
        .kwargs["contents"]
    )

    function_response_parts = second_call_contents[2].parts

    assert len(function_response_parts) == 2
    assert (
        function_response_parts[0].function_response.name
        == "classify_ticket_category"
    )
    assert (
        function_response_parts[1].function_response.name
        == "check_refund_eligibility"
    )


def test_generate_response_stops_after_maximum_tool_call_rounds(caplog):
    client = MagicMock()

    function_call = types.FunctionCall(
        name="classify_ticket_category",
        args={"text": "My payment was deducted twice"},
        id="call-001",
    )

    model_content = types.Content(
        role="model",
        parts=[types.Part(function_call=function_call)],
    )

    client.models.generate_content.return_value = (
        types.GenerateContentResponse(
            candidates=[
                types.Candidate(content=model_content)
            ]
        )
    )

    service = GeminiService(
        client=client,
        model="test-model",
        max_tool_call_rounds=2,
    )

    response = service.generate_response(
        "My payment was deducted twice."
    )

    assert response == (
        "I couldn't complete the request within the allowed "
        "tool-call limit. Please review this ticket manually."
    )

    assert client.models.generate_content.call_count == 3

    assert "Maximum tool-call rounds reached" in caplog.text


def test_triage_ticket_provides_all_tools_and_system_instruction():
    client = MagicMock()

    client.models.generate_content.return_value = (
        types.GenerateContentResponse(
            candidates=[
                types.Candidate(
                    content=types.Content(
                        role="model",
                        parts=[
                            types.Part(
                                text="This is a billing issue."
                            )
                        ],
                    )
                )
            ]
        )
    )

    service = GeminiService(
        client=client,
        model="test-model",
    )

    response = service.triage_ticket(
        "My payment was deducted twice."
    )

    assert response == "This is a billing issue."

    config = client.models.generate_content.call_args.kwargs["config"]

    assert config.system_instruction
    assert config.tools

    declared_functions = (
        config.tools[0].function_declarations
    )

    tool_names = {
        function.name
        for function in declared_functions
    }

    assert tool_names == {
        "lookup_order_status",
        "classify_ticket_category",
        "check_refund_eligibility",
    }


def test_triage_ticket_with_sequential_tool_calls():
    client = MagicMock()

    classify_call = types.FunctionCall(
        name="classify_ticket_category",
        args={
            "text": "Please refund my payment for ORD-1002"
        },
        id="triage-call-001",
    )

    refund_call = types.FunctionCall(
        name="check_refund_eligibility",
        args={"order_id": "ORD-1002"},
        id="triage-call-002",
    )

    first_model_content = types.Content(
        role="model",
        parts=[
            types.Part(function_call=classify_call)
        ],
    )

    second_model_content = types.Content(
        role="model",
        parts=[
            types.Part(function_call=refund_call)
        ],
    )

    client.models.generate_content.side_effect = [
        types.GenerateContentResponse(
            candidates=[
                types.Candidate(content=first_model_content)
            ]
        ),
        types.GenerateContentResponse(
            candidates=[
                types.Candidate(content=second_model_content)
            ]
        ),
        types.GenerateContentResponse(
            candidates=[
                types.Candidate(
                    content=types.Content(
                        role="model",
                        parts=[
                            types.Part(
                                text=(
                                    "Category: billing. "
                                    "ORD-1002 is eligible for a refund "
                                    "under the demo policy."
                                )
                            )
                        ],
                    )
                )
            ]
        ),
    ]

    service = GeminiService(
        client=client,
        model="test-model",
    )

    response = service.triage_ticket(
        "Please refund my payment for ORD-1002."
    )

    assert "Category: billing" in response
    assert "eligible for a refund" in response
    assert client.models.generate_content.call_count == 3

    second_call_contents = (
        client.models.generate_content.call_args_list[1]
        .kwargs["contents"]
    )

    assert second_call_contents[1] == first_model_content
    assert (
        second_call_contents[2].parts[0].function_response.name
        == "classify_ticket_category"
    )

    third_call_contents = (
        client.models.generate_content.call_args_list[2]
        .kwargs["contents"]
    )

    assert third_call_contents[3] == second_model_content
    assert (
        third_call_contents[4].parts[0].function_response.name
        == "check_refund_eligibility"
    )


def test_triage_ticket_with_multiple_tool_calls_in_one_round():
    client = MagicMock()

    classify_call = types.FunctionCall(
        name="classify_ticket_category",
        args={
            "text": "My payment was deducted twice"
        },
        id="triage-call-001",
    )

    refund_call = types.FunctionCall(
        name="check_refund_eligibility",
        args={"order_id": "ORD-1002"},
        id="triage-call-002",
    )

    model_content = types.Content(
        role="model",
        parts=[
            types.Part(function_call=classify_call),
            types.Part(function_call=refund_call),
        ],
    )

    client.models.generate_content.side_effect = [
        types.GenerateContentResponse(
            candidates=[
                types.Candidate(content=model_content)
            ]
        ),
        types.GenerateContentResponse(
            candidates=[
                types.Candidate(
                    content=types.Content(
                        role="model",
                        parts=[
                            types.Part(
                                text=(
                                    "This is a billing issue. "
                                    "The order qualifies for a refund."
                                )
                            )
                        ],
                    )
                )
            ]
        ),
    ]

    service = GeminiService(
        client=client,
        model="test-model",
    )

    response = service.triage_ticket(
        "My payment was deducted twice for ORD-1002."
    )

    assert "billing issue" in response
    assert client.models.generate_content.call_count == 2

    second_call_contents = (
        client.models.generate_content.call_args_list[1]
        .kwargs["contents"]
    )

    function_response_parts = second_call_contents[2].parts

    assert len(function_response_parts) == 2

    assert (
        function_response_parts[0].function_response.name
        == "classify_ticket_category"
    )

    assert (
        function_response_parts[1].function_response.name
        == "check_refund_eligibility"
    )


def test_triage_ticket_stops_after_maximum_tool_call_rounds(caplog):
    client = MagicMock()

    function_call = types.FunctionCall(
        name="classify_ticket_category",
        args={
            "text": "The tracking page crashes whenever I open it, and I cannot see whether my parcel has shipped."
        },
        id="triage-call-001",
    )

    model_content = types.Content(
        role="model",
        parts=[
            types.Part(function_call=function_call)
        ],
    )

    client.models.generate_content.return_value = (
        types.GenerateContentResponse(
            candidates=[
                types.Candidate(content=model_content)
            ]
        )
    )

    service = GeminiService(
        client=client,
        model="test-model",
        max_tool_call_rounds=2,
    )

    response = service.triage_ticket(
        "My parcel is delayed, the tracking page crashes, "
        "and I cannot tell whether the order has shipped. "
        "Please investigate the tracking-page failure."
    )

    assert response == (
        "I couldn't complete the request within the allowed "
        "tool-call limit. Please review this ticket manually."
    )

    assert client.models.generate_content.call_count == 3

    assert "Maximum tool-call rounds reached" in caplog.text
