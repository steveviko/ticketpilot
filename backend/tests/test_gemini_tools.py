
from google.genai import types

from backend.app.tools.gemini_tools import (
    build_order_status_tool,
    build_ticket_triage_tools,
)


def test_build_order_status_tool():
    tool = build_order_status_tool()

    assert isinstance(tool, types.Tool)
    assert len(tool.function_declarations) == 1


def test_order_status_function_declaration():
    tool = build_order_status_tool()

    declaration = tool.function_declarations[0]

    assert declaration.name == "lookup_order_status"
    assert declaration.description is not None
    assert declaration.parameters.type == types.Type.OBJECT


def test_order_id_parameter_schema():
    tool = build_order_status_tool()

    declaration = tool.function_declarations[0]
    parameters = declaration.parameters

    assert "order_id" in parameters.properties
    assert parameters.properties["order_id"].type == types.Type.STRING
    assert "order_id" in parameters.required


def test_build_ticket_triage_tools():
    tool = build_ticket_triage_tools()

    assert isinstance(tool, types.Tool)
    assert len(tool.function_declarations) == 3


def test_ticket_triage_tool_names():
    tool = build_ticket_triage_tools()

    function_names = {
        declaration.name
        for declaration in tool.function_declarations
    }

    assert function_names == {
        "lookup_order_status",
        "classify_ticket_category",
        "check_refund_eligibility",
    }


def test_classify_ticket_category_function_declaration():
    tool = build_ticket_triage_tools()

    declaration = next(
        item
        for item in tool.function_declarations
        if item.name == "classify_ticket_category"
    )

    assert declaration.description is not None
    assert declaration.parameters.type == types.Type.OBJECT
    assert "text" in declaration.parameters.properties
    assert (
        declaration.parameters.properties["text"].type
        == types.Type.STRING
    )
    assert "text" in declaration.parameters.required


def test_check_refund_eligibility_function_declaration():
    tool = build_ticket_triage_tools()

    declaration = next(
        item
        for item in tool.function_declarations
        if item.name == "check_refund_eligibility"
    )

    assert declaration.description is not None
    assert declaration.parameters.type == types.Type.OBJECT
    assert "order_id" in declaration.parameters.properties
    assert (
        declaration.parameters.properties["order_id"].type
        == types.Type.STRING
    )
    assert "order_id" in declaration.parameters.required


def test_triage_order_status_function_declaration():
    tool = build_ticket_triage_tools()

    declaration = next(
        item
        for item in tool.function_declarations
        if item.name == "lookup_order_status"
    )

    assert declaration.parameters.type == types.Type.OBJECT
    assert "order_id" in declaration.parameters.properties
    assert "order_id" in declaration.parameters.required
