from google.genai import types


def build_order_status_tool() -> types.Tool:
    function_declaration = types.FunctionDeclaration(
        name="lookup_order_status",
        description=(
            "Look up the current status of a customer order using its order ID. "
            "Use this function when a customer asks about an order's status."
        ),
        parameters=types.Schema(
            type=types.Type.OBJECT,
            properties={
                "order_id": types.Schema(
                    type=types.Type.STRING,
                    description="The unique identifier of the order, such as ORD-1001.",
                )
            },
            required=["order_id"],
        ),
    )

    return types.Tool(function_declarations=[function_declaration])