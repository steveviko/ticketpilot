
from collections.abc import Callable
from typing import Any

from google.genai import types

AssistantTool = Callable[..., Any]


# The schemas are deliberately defined here rather than inferred from
# Gemini-generated arguments. The registry controls which tools are exposed;
# these schemas control which arguments each exposed tool may receive.
TOOL_SCHEMAS: dict[str, dict[str, Any]] = {
    "get_my_tickets": {
        "description": (
            "Retrieve the authenticated customer's own support tickets. "
            "Do not request or provide another customer's information."
        ),
        "properties": {},
        "required": [],
    },
    "get_my_ticket": {
        "description": (
            "Retrieve one support ticket belonging to the authenticated "
            "customer. Provide the ticket ID."
        ),
        "properties": {
            "ticket_id": {
                "type": types.Type.INTEGER,
                "description": "The positive integer ID of the customer's ticket.",
            },
        },
        "required": ["ticket_id"],
    },
    "get_my_ticket_messages": {
        "description": (
            "Retrieve public messages for one of the authenticated customer's "
            "own tickets. Internal agent notes are never available."
        ),
        "properties": {
            "ticket_id": {
                "type": types.Type.INTEGER,
                "description": "The positive integer ID of the customer's ticket.",
            },
        },
        "required": ["ticket_id"],
    },
    "list_tickets": {
        "description": (
            "List support tickets across the system for an authenticated "
            "support agent."
        ),
        "properties": {},
        "required": [],
    },
    "get_ticket": {
        "description": (
            "Retrieve a support ticket for investigation by an authenticated "
            "support agent. Provide the ticket ID."
        ),
        "properties": {
            "ticket_id": {
                "type": types.Type.INTEGER,
                "description": "The positive integer ID of the ticket.",
            },
        },
        "required": ["ticket_id"],
    },
    "get_ticket_messages": {
        "description": (
            "Retrieve all messages, including internal agent notes, for a "
            "ticket. This tool is restricted to authenticated support agents."
        ),
        "properties": {
            "ticket_id": {
                "type": types.Type.INTEGER,
                "description": "The positive integer ID of the ticket.",
            },
        },
        "required": ["ticket_id"],
    },
    "lookup_order_status": {
        "description": (
            "Look up the status of an order using its order ID. "
            "This is the existing agent/demo order lookup tool."
        ),
        "properties": {
            "order_id": {
                "type": types.Type.STRING,
                "description": "The order identifier, such as ORD-1001.",
            },
        },
        "required": ["order_id"],
    },
    "check_refund_eligibility": {
        "description": (
            "Check whether an order qualifies for a refund under the demo "
            "refund policy. This checks eligibility only; it does not process "
            "a refund."
        ),
        "properties": {
            "order_id": {
                "type": types.Type.STRING,
                "description": "The order identifier, such as ORD-1001.",
            },
        },
        "required": ["order_id"],
    },
    "classify_ticket_category": {
        "description": (
            "Classify the primary actionable support issue into billing, "
            "shipping, bug, or other. Provide the ticket text."
        ),
        "properties": {
            "text": {
                "type": types.Type.STRING,
                "description": "The complete ticket subject and body.",
            },
        },
        "required": ["text"],
    },
}


def _build_function_declaration(
    name: str,
) -> types.FunctionDeclaration:
    """Build one Gemini declaration from a known tool schema."""

    schema = TOOL_SCHEMAS[name]

    properties = {
        argument_name: types.Schema(
            type=argument_schema["type"],
            description=argument_schema["description"],
        )
        for argument_name, argument_schema in schema["properties"].items()
    }

    parameters = types.Schema(
        type=types.Type.OBJECT,
        properties=properties,
        required=schema["required"],
    )

    return types.FunctionDeclaration(
        name=name,
        description=schema["description"],
        parameters=parameters,
    )


def build_assistant_gemini_tools(
    registry: dict[str, AssistantTool],
) -> list[types.Tool]:
    """Build Gemini tools using only functions in the supplied registry."""

    if not isinstance(registry, dict):
        raise TypeError("Tool registry must be a dictionary.")

    if not registry:
        return []

    declarations = []

    for name, function in registry.items():
        if not isinstance(name, str) or name not in TOOL_SCHEMAS:
            raise ValueError(f"Unsupported assistant tool: {name}")

        if not callable(function):
            raise TypeError(f"Assistant tool must be callable: {name}")

        declarations.append(_build_function_declaration(name))

    return [
        types.Tool(function_declarations=declarations),
    ]


def _validate_arguments(
    function_name: str,
    arguments: Any,
) -> str | None:
    """Return a validation error or None when arguments are valid."""

    if not isinstance(arguments, dict):
        return "Function arguments must be an object."

    schema = TOOL_SCHEMAS[function_name]
    properties = schema["properties"]
    required = schema["required"]

    for argument_name in required:
        if argument_name not in arguments:
            return f"Missing required argument: {argument_name}"

    for argument_name in arguments:
        if argument_name not in properties:
            return f"Unexpected argument: {argument_name}"

        expected_type = properties[argument_name]["type"]
        value = arguments[argument_name]

        if expected_type == types.Type.INTEGER:
            if not isinstance(value, int) or isinstance(value, bool):
                return f"Argument {argument_name} must be an integer."

            if value <= 0:
                return f"Argument {argument_name} must be positive."

        elif (
            expected_type == types.Type.STRING
            and (not isinstance(value, str) or not value.strip())
        ):
            return f"Argument {argument_name} must be a non-empty string."

    return None


def execute_assistant_function_call(
    function_call: types.FunctionCall,
    registry: dict[str, AssistantTool],
) -> types.FunctionResponse:
    """Execute a Gemini call only when its function exists in the supplied registry."""

    function_name = function_call.name

    if not function_name:
        raise ValueError("Function call must include a function name.")

    if not isinstance(registry, dict):
        raise TypeError("Tool registry must be a dictionary.")

    function = registry.get(function_name)

    if function is None:
        return types.FunctionResponse(
            name=function_name,
            id=function_call.id,
            response={
                "error": f"Unsupported function: {function_name}",
            },
        )

    if function_name not in TOOL_SCHEMAS:
        return types.FunctionResponse(
            name=function_name,
            id=function_call.id,
            response={
                "error": f"Unsupported function: {function_name}",
            },
        )

    if not callable(function):
        return types.FunctionResponse(
            name=function_name,
            id=function_call.id,
            response={
                "error": "Registered assistant tool is not callable.",
            },
        )

    arguments = function_call.args or {}
    validation_error = _validate_arguments(function_name, arguments)

    if validation_error is not None:
        return types.FunctionResponse(
            name=function_name,
            id=function_call.id,
            response={
                "error": validation_error,
            },
        )

    try:
        result = function(**arguments)
    except (TypeError, ValueError) as error:
        return types.FunctionResponse(
            name=function_name,
            id=function_call.id,
            response={
                "error": str(error),
            },
        )

    return types.FunctionResponse(
        name=function_name,
        id=function_call.id,
        response={
            "output": result,
        },
    )
