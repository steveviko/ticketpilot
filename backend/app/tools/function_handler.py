
from google.genai import types

from backend.app.tools.orders import (
    check_refund_eligibility,
    lookup_order_status,
)
from backend.app.tools.triage import classify_ticket_category


FUNCTION_REGISTRY = {
    "lookup_order_status": lookup_order_status,
    "classify_ticket_category": classify_ticket_category,
    "check_refund_eligibility": check_refund_eligibility,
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

    if not isinstance(arguments, dict):
        return types.FunctionResponse(
            name=function_name,
            id=function_call.id,
            response={
                "error": "Function arguments must be an object.",
            },
        )

    if function_name in {
        "lookup_order_status",
        "check_refund_eligibility",
    }:
        order_id = arguments.get("order_id")

        if not isinstance(order_id, str) or not order_id.strip():
            return types.FunctionResponse(
                name=function_name,
                id=function_call.id,
                response={
                    "error": "A valid order_id is required.",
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
