from google.genai import types

from backend.app.tools.orders import lookup_order_status

FUNCTION_REGISTRY = {
    "lookup_order_status": lookup_order_status,
}


def execute_function_call(
    function_call: types.FunctionCall,
) -> types.FunctionResponse:
    function_name = function_call.name

    if not function_name:
        raise ValueError("Function call must include a function name.")

    function = FUNCTION_REGISTRY.get(function_name)

    if function is None:
        return types.FunctionResponse(
            name=function_name,
            id=function_call.id,
            response={
                "error": f"Unsupported function: {function_name}",
            },
        )

    arguments = function_call.args or {}

    order_id = arguments.get("order_id")

    if not isinstance(order_id, str) or not order_id.strip():
        return types.FunctionResponse(
            name=function_name,
            id=function_call.id,
            response={
                "error": "A valid order_id is required.",
            },
        )

    result = function(order_id)

    return types.FunctionResponse(
        name=function_name,
        id=function_call.id,
        response={
            "output": result,
        },
    )
