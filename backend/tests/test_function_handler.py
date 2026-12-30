
import pytest
from google.genai import types

from backend.app.tools.function_handler import execute_function_call


def test_execute_order_status_function():
    function_call = types.FunctionCall(
        name="lookup_order_status",
        args={"order_id": "ORD-1001"},
        id="call-001",
    )

    response = execute_function_call(function_call)

    assert isinstance(response, types.FunctionResponse)
    assert response.name == "lookup_order_status"
    assert response.id == "call-001"
    assert response.response["output"] == {
        "found": True,
        "order_id": "ORD-1001",
        "status": "shipped",
    }


def test_execute_function_with_unknown_order():
    function_call = types.FunctionCall(
        name="lookup_order_status",
        args={"order_id": "ORD-9999"},
    )

    response = execute_function_call(function_call)

    assert response.response["output"] == {
        "found": False,
        "order_id": "ORD-9999",
        "status": None,
    }


def test_reject_unsupported_function():
    function_call = types.FunctionCall(
        name="delete_customer",
        args={},
    )

    response = execute_function_call(function_call)

    assert "error" in response.response


def test_reject_missing_order_id():
    function_call = types.FunctionCall(
        name="lookup_order_status",
        args={},
    )

    response = execute_function_call(function_call)

    assert "error" in response.response


def test_reject_function_call_without_name():
    function_call = types.FunctionCall(
        args={"order_id": "ORD-1001"},
    )

    with pytest.raises(ValueError):
        execute_function_call(function_call)


def test_reject_order_id_with_invalid_type():
    function_call = types.FunctionCall(
        name="lookup_order_status",
        args={"order_id": 1001},
    )

    response = execute_function_call(function_call)

    assert "error" in response.response


def test_preserve_function_call_id():
    function_call = types.FunctionCall(
        name="lookup_order_status",
        args={"order_id": "ORD-1001"},
        id="call-002",
    )

    response = execute_function_call(function_call)

    assert response.id == "call-002"


def test_execute_ticket_category_function():
    function_call = types.FunctionCall(
        name="classify_ticket_category",
        args={"text": "I was charged twice for my order"},
        id="call-003",
    )

    response = execute_function_call(function_call)

    assert isinstance(response, types.FunctionResponse)
    assert response.name == "classify_ticket_category"
    assert response.id == "call-003"
    assert response.response["output"] == "billing"


def test_execute_refund_eligibility_function():
    function_call = types.FunctionCall(
        name="check_refund_eligibility",
        args={"order_id": "ORD-1002"},
        id="call-004",
    )

    response = execute_function_call(function_call)

    assert isinstance(response, types.FunctionResponse)
    assert response.name == "check_refund_eligibility"
    assert response.id == "call-004"
    assert response.response["output"]["eligible"] is True
    assert response.response["output"]["status"] == "processing"


def test_reject_missing_classifier_text():
    function_call = types.FunctionCall(
        name="classify_ticket_category",
        args={},
    )

    response = execute_function_call(function_call)

    assert "error" in response.response


def test_reject_classifier_text_with_invalid_type():
    function_call = types.FunctionCall(
        name="classify_ticket_category",
        args={"text": 123},
    )

    response = execute_function_call(function_call)

    assert "error" in response.response


def test_reject_missing_refund_order_id():
    function_call = types.FunctionCall(
        name="check_refund_eligibility",
        args={},
    )

    response = execute_function_call(function_call)

    assert "error" in response.response


def test_reject_refund_order_id_with_invalid_type():
    function_call = types.FunctionCall(
        name="check_refund_eligibility",
        args={"order_id": 1002},
    )

    response = execute_function_call(function_call)

    assert "error" in response.response
