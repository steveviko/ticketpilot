
from google.genai import types


def build_order_status_tool() -> types.Tool:
    """Build the original order status lookup tool."""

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


def build_ticket_triage_tools() -> types.Tool:
    """Build all tools available to the multi-tool ticket triage agent."""

    order_status_function = types.FunctionDeclaration(
        name="lookup_order_status",
        description=(
            "Look up the current status of a customer order using its order ID. "
            "Use this when the customer's actual request is to find out "
            "whether an order has shipped, where a package is, or when "
            "a delivery is expected. Do not use this tool merely because "
            "a ticket mentions shipping, tracking, a parcel, or delivery "
            "while reporting an unrelated software defect."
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

    classify_ticket_function = types.FunctionDeclaration(
        name="classify_ticket_category",
        description=(
            "Classify the customer's PRIMARY actionable issue into exactly "
            "one category: billing, shipping, bug, or other. "
            "Provide the complete ticket subject and body as text. "
            "Prioritize software defects when the customer reports that "
            "an application, page, feature, or process crashes, is broken, "
            "fails, displays an error, or does not work. "
            "Do not classify a ticket as billing merely because it mentions "
            "a payment button, or as shipping merely because it mentions "
            "a parcel or tracking page, when the actual problem is a "
            "software defect. Classify as billing when the primary issue "
            "is a charge, payment, invoice, or refund. Classify as shipping "
            "when the primary issue is an order's shipment or delivery. "
            "Use other when none of these categories describes the primary issue."
        ),
        parameters=types.Schema(
            type=types.Type.OBJECT,
            properties={
                "text": types.Schema(
                    type=types.Type.STRING,
                    description=(
                        "The complete support ticket subject and body. "
                        "Include both so the primary customer issue can "
                        "be identified."
                    ),
                )
            },
            required=["text"],
        ),
    )

    refund_eligibility_function = types.FunctionDeclaration(
        name="check_refund_eligibility",
        description=(
            "Check whether an order qualifies for a refund under the demo refund policy. "
            "Use this when the customer's actual request is for a refund "
            "and an order ID is provided. Do not assume refund eligibility "
            "without calling this function. This function checks eligibility "
            "only; it does not process a refund."
        ),
        parameters=types.Schema(
            type=types.Type.OBJECT,
            properties={
                "order_id": types.Schema(
                    type=types.Type.STRING,
                    description="The unique identifier of the order, such as ORD-1002.",
                )
            },
            required=["order_id"],
        ),
    )

    return types.Tool(
        function_declarations=[
            order_status_function,
            classify_ticket_function,
            refund_eligibility_function,
        ]
    )
