import pytest

from backend.app.tools.orders import check_refund_eligibility
from backend.app.tools.triage import classify_ticket_category


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        # Existing classification tests
        ("I was charged twice for my order", "billing"),
        ("Please refund my payment", "billing"),
        ("Where is my package?", "shipping"),
        ("My order has not arrived", "shipping"),
        ("The application crashes when I log in", "bug"),
        ("The checkout page displays an error", "bug"),
        ("I would like to know your opening hours", "other"),
        ("I need help with my account", "other"),
        # Software failures take priority over incidental references.
        (
            ("Checkout page is broken. I receive an error whenever "
            "I click the payment button."),
            "bug",
        ),
        (
            "The password reset page keeps failing and does not send the reset link.",
            "bug",
        ),
        (
            ("The tracking page crashes when I check my parcel. "
            "My parcel is still in transit, but the tracking page "
            "crashes whenever I open it. Please investigate the "
            "application error rather than the delivery status."),
            "bug",
        ),
        # Genuine billing and shipping requests must still work.
        (
            ("My delivery has not arrived. The tracking information "
            "says my order is still being processed."),
            "shipping",
        ),
        (
            ("I was charged twice for my purchase. Please investigate "
            "the duplicate payment."),
            "billing",
        ),
        # Generic failure language must not incorrectly become a bug.
        ("I cannot find my package.", "shipping"),
        ("I cannot get a refund.", "billing"),
        ("My payment failed.", "billing"),
        ("The delivery failed to arrive.", "shipping"),
        # Generic failure language with software context is a bug.
        ("The login page keeps failing.", "bug"),
        ("I cannot log in to the application.", "bug"),
        ("The website displays an error.", "bug"),
    ],
)
def test_classify_ticket_category(text, expected):
    assert classify_ticket_category(text) == expected


def test_classify_ticket_category_is_case_insensitive():
    assert classify_ticket_category("MY PAYMENT WAS DEDUCTED TWICE") == "billing"


def test_classify_ticket_category_rejects_empty_text():
    with pytest.raises(ValueError, match="text cannot be empty"):
        classify_ticket_category("")


def test_classify_ticket_category_rejects_whitespace():
    with pytest.raises(ValueError, match="text cannot be empty"):
        classify_ticket_category("   ")


@pytest.mark.parametrize(
    ("order_id", "expected_eligible", "expected_status"),
    [
        ("ORD-1001", False, "shipped"),
        ("ORD-1002", True, "processing"),
        ("ORD-1003", False, "delivered"),
        ("ORD-1004", True, "pending"),
        ("ORD-1005", True, "cancelled"),
    ],
)
def test_check_refund_eligibility(
    order_id,
    expected_eligible,
    expected_status,
):
    result = check_refund_eligibility(order_id)

    assert result["eligible"] is expected_eligible
    assert result["order_id"] == order_id
    assert result["status"] == expected_status


def test_refund_eligibility_for_unknown_order():
    result = check_refund_eligibility("ORD-9999")

    assert result == {
        "found": False,
        "order_id": "ORD-9999",
        "status": None,
        "eligible": False,
        "reason": "Order could not be found.",
    }


def test_refund_eligibility_rejects_empty_order_id():
    with pytest.raises(ValueError, match="order_id cannot be empty"):
        check_refund_eligibility("")


def test_refund_eligibility_rejects_whitespace_order_id():
    with pytest.raises(ValueError, match="order_id cannot be empty"):
        check_refund_eligibility("   ")
