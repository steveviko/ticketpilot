
from backend.app.tools.orders import lookup_order_status


def test_lookup_existing_order():
    result = lookup_order_status("ORD-1001")

    assert result["found"] is True
    assert result["order_id"] == "ORD-1001"
    assert result["status"] == "shipped"


def test_lookup_all_known_orders():
    expected_orders = {
        "ORD-1001": "shipped",
        "ORD-1002": "processing",
        "ORD-1003": "delivered",
        "ORD-1004": "pending",
        "ORD-1005": "cancelled",
    }

    for order_id, expected_status in expected_orders.items():
        result = lookup_order_status(order_id)

        assert result["found"] is True
        assert result["order_id"] == order_id
        assert result["status"] == expected_status

def test_lookup_unknown_order():
    result = lookup_order_status("ORD-9999")

    assert result["found"] is False
    assert result["order_id"] == "ORD-9999"
    assert result["status"] is None