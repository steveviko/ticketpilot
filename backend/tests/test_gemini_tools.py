from google.genai import types

from backend.app.tools.gemini_tools import build_order_status_tool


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