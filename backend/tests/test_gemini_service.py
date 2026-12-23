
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
