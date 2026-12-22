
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
