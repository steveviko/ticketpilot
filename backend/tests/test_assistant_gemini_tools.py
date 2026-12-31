
from types import SimpleNamespace

import pytest
from google.genai import types

from backend.app.tools.assistant_gemini_tools import (
    build_assistant_gemini_tools,
    execute_assistant_function_call,
)


def _customer_registry():
    return {
        "get_my_tickets": lambda: [{"id": 1}],
        "get_my_ticket": lambda ticket_id: {
            "found": True,
            "ticket_id": ticket_id,
        },
        "get_my_ticket_messages": lambda ticket_id: {
            "found": True,
            "messages": [],
        },
    }


def _agent_registry():
    return {
        "list_tickets": list,
        "get_ticket": lambda ticket_id: {"found": True},
        "get_ticket_messages": lambda ticket_id: {
            "found": True,
            "messages": [],
        },
        "lookup_order_status": lambda order_id: {"status": "shipped"},
        "check_refund_eligibility": lambda order_id: {"eligible": False},
        "classify_ticket_category": lambda text: {"category": "billing"},
    }


def _declarations(registry):
    tools = build_assistant_gemini_tools(registry)
    return [
        declaration
        for tool in tools
        for declaration in tool.function_declarations
    ]


def _declaration_map(registry):
    return {
        declaration.name: declaration
        for declaration in _declarations(registry)
    }


def _call(name, args=None, call_id="call-123"):
    return types.FunctionCall(
        id=call_id,
        name=name,
        args=args or {},
    )


def test_customer_registry_exposes_only_customer_tools():
    declarations = _declaration_map(_customer_registry())

    assert set(declarations) == {
        "get_my_tickets",
        "get_my_ticket",
        "get_my_ticket_messages",
    }


def test_agent_registry_exposes_only_agent_tools():
    declarations = _declaration_map(_agent_registry())

    assert set(declarations) == {
        "list_tickets",
        "get_ticket",
        "get_ticket_messages",
        "lookup_order_status",
        "check_refund_eligibility",
        "classify_ticket_category",
    }


def test_empty_public_registry_produces_no_gemini_tools():
    assert build_assistant_gemini_tools({}) == []


@pytest.mark.parametrize(
    ("registry", "tool_name"),
    [
        (_customer_registry(), "get_my_ticket"),
        (_customer_registry(), "get_my_ticket_messages"),
        (_agent_registry(), "get_ticket"),
        (_agent_registry(), "get_ticket_messages"),
    ],
)
def test_ticket_tools_require_integer_ticket_id(registry, tool_name):
    declaration = _declaration_map(registry)[tool_name]
    parameters = declaration.parameters

    assert parameters.properties["ticket_id"].type == types.Type.INTEGER
    assert "ticket_id" in parameters.required


@pytest.mark.parametrize(
    "tool_name",
    ["lookup_order_status", "check_refund_eligibility"],
)
def test_order_tools_require_string_order_id(tool_name):
    declaration = _declaration_map(_agent_registry())[tool_name]
    parameters = declaration.parameters

    assert parameters.properties["order_id"].type == types.Type.STRING
    assert "order_id" in parameters.required


def test_classification_tool_requires_string_text():
    declaration = _declaration_map(_agent_registry())[
        "classify_ticket_category"
    ]
    parameters = declaration.parameters

    assert parameters.properties["text"].type == types.Type.STRING
    assert "text" in parameters.required


def test_permitted_function_call_executes_and_preserves_call_id():
    registry = _customer_registry()
    call = _call("get_my_ticket", {"ticket_id": 42}, "gemini-call-42")

    result = execute_assistant_function_call(call, registry)

    assert result.name == "get_my_ticket"
    assert result.id == "gemini-call-42"
    assert result.response == {
        "output": {
            "found": True,
            "ticket_id": 42,
        }
    }


def test_unregistered_function_returns_unsupported_error():
    call = _call("lookup_order_status", {"order_id": "ORD-1001"})

    result = execute_assistant_function_call(call, _customer_registry())

    assert result.response == {
        "error": "Unsupported function: lookup_order_status"
    }


def test_missing_function_name_is_rejected():
    call = SimpleNamespace(id="call-1", name=None, args={})

    with pytest.raises(ValueError, match="function name"):
        execute_assistant_function_call(call, _customer_registry())


def test_non_object_arguments_are_rejected():
    call = SimpleNamespace(
        id="call-2",
        name="get_my_ticket",
        args=["not", "an", "object"],
    )

    result = execute_assistant_function_call(call, _customer_registry())

    assert result.response == {
        "error": "Function arguments must be an object."
    }


def test_missing_required_argument_is_rejected():
    call = _call("get_my_ticket", {})

    result = execute_assistant_function_call(call, _customer_registry())

    assert result.response == {
        "error": "Missing required argument: ticket_id"
    }


def test_unexpected_argument_is_rejected():
    call = _call(
        "get_my_ticket",
        {"ticket_id": 42, "customer_id": 999},
    )

    result = execute_assistant_function_call(call, _customer_registry())

    assert result.response == {
        "error": "Unexpected argument: customer_id"
    }


def test_customer_executor_does_not_use_global_agent_registry():
    registry = _customer_registry()
    call = _call(
        "check_refund_eligibility",
        {"order_id": "ORD-1001"},
    )

    result = execute_assistant_function_call(call, registry)

    assert result.response == {
        "error": "Unsupported function: check_refund_eligibility"
    }
