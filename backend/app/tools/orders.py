
ORDERS = {
    "ORD-1001": {"status": "shipped"},
    "ORD-1002": {"status": "processing"},
    "ORD-1003": {"status": "delivered"},
    "ORD-1004": {"status": "pending"},
    "ORD-1005": {"status": "cancelled"},
}


def lookup_order_status(order_id: str) -> dict[str, str | bool | None]:
    order = ORDERS.get(order_id)

    if order is None:
        return {
            "found": False,
            "order_id": order_id,
            "status": None,
        }

    return {
        "found": True,
        "order_id": order_id,
        "status": order["status"],
    }


def check_refund_eligibility(order_id: str) -> dict[str, str | bool | None]:
    """Check refund eligibility using the order's current status."""

    if not isinstance(order_id, str) or not order_id.strip():
        raise ValueError("order_id cannot be empty")

    order = ORDERS.get(order_id)

    if order is None:
        return {
            "found": False,
            "order_id": order_id,
            "status": None,
            "eligible": False,
            "reason": "Order could not be found.",
        }

    status = order["status"]

    eligible_statuses = {
        "pending",
        "processing",
        "cancelled",
    }

    eligible = status in eligible_statuses

    if eligible:
        reason = f"Order is {status} and qualifies under the demo refund policy."
    else:
        reason = f"Order is {status} and does not qualify under the demo refund policy."

    return {
        "found": True,
        "order_id": order_id,
        "status": status,
        "eligible": eligible,
        "reason": reason,
    }
